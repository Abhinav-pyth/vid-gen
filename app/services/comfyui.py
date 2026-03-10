"""ComfyUI integration service for image generation."""

import asyncio
import copy
import json
import logging
import os
from pathlib import Path
from typing import Any, Optional

import httpx

from app.config import settings

logger = logging.getLogger(__name__)

# Load workflow templates once at module level
_WORKFLOWS_DIR = Path(__file__).parent.parent.parent / "comfyui_workflows"
_WORKFLOW_PATH = _WORKFLOWS_DIR / "txt2img.json"
_WAN22_WORKFLOW_PATH = _WORKFLOWS_DIR / "wan22_i2v.json"
_IP_ADAPTER_WORKFLOW_PATH = _WORKFLOWS_DIR / "ip_adapter_ref.json"
_CHAR_SHEET_WORKFLOW_PATH = _WORKFLOWS_DIR / "char_sheet.json"

_workflow_template: Optional[dict] = None
_wan22_template: Optional[dict] = None
_ip_adapter_template: Optional[dict] = None
_char_sheet_template: Optional[dict] = None


def _load_workflow() -> dict:
    """Load and cache the txt2img workflow template."""
    global _workflow_template
    if _workflow_template is None:
        with open(_WORKFLOW_PATH, "r") as f:
            _workflow_template = json.load(f)
    return _workflow_template


def _load_wan22_workflow() -> dict:
    """Load and cache the WAN 2.2 i2v workflow template."""
    global _wan22_template
    if _wan22_template is None:
        with open(_WAN22_WORKFLOW_PATH, "r") as f:
            _wan22_template = json.load(f)
    return _wan22_template


def _load_ip_adapter_workflow() -> dict:
    """Load and cache the IP-Adapter workflow template."""
    global _ip_adapter_template
    if _ip_adapter_template is None:
        with open(_IP_ADAPTER_WORKFLOW_PATH, "r") as f:
            _ip_adapter_template = json.load(f)
    return _ip_adapter_template


def _load_char_sheet_workflow() -> dict:
    """Load and cache the character sheet workflow template."""
    global _char_sheet_template
    if _char_sheet_template is None:
        with open(_CHAR_SHEET_WORKFLOW_PATH, "r") as f:
            _char_sheet_template = json.load(f)
    return _char_sheet_template


def build_workflow(
    prompt: str,
    negative_prompt: str = "ugly, blurry, low quality, deformed, nsfw",
    seed: int = 42,
    width: int = 1344,
    height: int = 768,
) -> dict:
    """Build a parameterized ComfyUI workflow from the template."""
    template = _load_workflow()
    workflow = copy.deepcopy(template)

    # Set positive prompt
    workflow["6"]["inputs"]["text"] = prompt
    # Set negative prompt
    workflow["7"]["inputs"]["text"] = negative_prompt
    # Set seed
    workflow["3"]["inputs"]["seed"] = seed
    # Set resolution
    workflow["5"]["inputs"]["width"] = width
    workflow["5"]["inputs"]["height"] = height

    return workflow


def build_wan22_workflow(
    image_path: str,
    prompt: str,
    num_frames: int = 81,
    seed: int = 42,
) -> dict:
    """Build a WAN 2.2 image-to-video workflow from template."""
    template = _load_wan22_workflow()
    workflow = copy.deepcopy(template)

    # Set image input (node 1: LoadImage)
    workflow["1"]["inputs"]["image"] = image_path
    # Set prompt (node 4: CLIPTextEncode)
    workflow["4"]["inputs"]["text"] = prompt
    # Set frame count (node 6: WanImageToVideo)
    workflow["6"]["inputs"]["num_frames"] = num_frames
    # Set seed (node 7: KSampler)
    workflow["7"]["inputs"]["seed"] = seed

    return workflow


def build_ip_adapter_workflow(
    prompt: str,
    reference_image_path: str,
    weight: float = 0.6,
    seed: int = 42,
) -> dict:
    """Build an IP-Adapter workflow for character-consistent image generation."""
    template = _load_ip_adapter_workflow()
    workflow = copy.deepcopy(template)

    # Set reference image (node 2: LoadImage)
    workflow["2"]["inputs"]["image"] = reference_image_path
    # Set IP-Adapter weight (node 4: IPAdapterFaceID)
    workflow["4"]["inputs"]["weight"] = weight
    # Set prompt (node 5: CLIPTextEncode)
    workflow["5"]["inputs"]["text"] = prompt
    # Set seed (node 8: KSampler)
    workflow["8"]["inputs"]["seed"] = seed

    return workflow


def build_char_sheet_workflow(
    character_description: str,
    seed: int = 42,
) -> dict:
    """Build a character reference sheet workflow."""
    template = _load_char_sheet_workflow()
    workflow = copy.deepcopy(template)

    # Set prompt with character description (node 6: CLIPTextEncode)
    prompt_text = (
        f"{character_description}, character reference sheet, multiple angles, "
        "front view, side view, 3/4 view, consistent design, white background"
    )
    workflow["6"]["inputs"]["text"] = prompt_text
    # Set seed (node 3: KSampler)
    workflow["3"]["inputs"]["seed"] = seed

    return workflow


def extract_video_filename(history: dict) -> Optional[str]:
    """Extract the output video filename from ComfyUI history result."""
    outputs = history.get("outputs", {})
    for node_id, node_output in outputs.items():
        gifs = node_output.get("gifs", [])
        if gifs:
            return gifs[0].get("filename")
        videos = node_output.get("videos", [])
        if videos:
            return videos[0].get("filename")
    return None


async def generate_wan22_video(
    image_path: str,
    prompt: str,
    output_path: str,
    num_frames: int = 81,
    seed: int = 42,
) -> str:
    """Generate a video using WAN 2.2 image-to-video: build workflow, queue, poll, download.

    Returns the local path to the saved video.
    """
    workflow = build_wan22_workflow(
        image_path=image_path,
        prompt=prompt,
        num_frames=num_frames,
        seed=seed,
    )

    async with httpx.AsyncClient(timeout=600.0) as client:
        prompt_id = await queue_prompt(workflow, client=client)
        history = await poll_completion(prompt_id, timeout=600.0, client=client)

        filename = extract_video_filename(history)
        if not filename:
            raise RuntimeError(f"No video output found for prompt {prompt_id}")

        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        await download_image(filename, output_path, client=client)

    return output_path


async def queue_prompt(workflow: dict, client: Optional[httpx.AsyncClient] = None) -> str:
    """Queue a workflow on ComfyUI and return the prompt_id."""
    url = f"{settings.comfyui_url}/prompt"
    payload = {"prompt": workflow}

    should_close = client is None
    if client is None:
        client = httpx.AsyncClient(timeout=30.0)

    try:
        resp = await client.post(url, json=payload)
        resp.raise_for_status()
        data = resp.json()
        prompt_id = data["prompt_id"]
        logger.info("Queued ComfyUI prompt: %s", prompt_id)
        return prompt_id
    finally:
        if should_close:
            await client.aclose()


async def poll_completion(
    prompt_id: str,
    timeout: float = 300.0,
    poll_interval: float = 2.0,
    client: Optional[httpx.AsyncClient] = None,
) -> dict:
    """Poll ComfyUI history until the prompt completes or timeout."""
    url = f"{settings.comfyui_url}/history/{prompt_id}"
    should_close = client is None
    if client is None:
        client = httpx.AsyncClient(timeout=30.0)

    elapsed = 0.0
    try:
        while elapsed < timeout:
            resp = await client.get(url)
            resp.raise_for_status()
            data = resp.json()

            if prompt_id in data:
                history = data[prompt_id]
                status = history.get("status", {})
                if status.get("completed", False) or "outputs" in history:
                    logger.info("ComfyUI prompt %s completed", prompt_id)
                    return history
                if status.get("status_str") == "error":
                    raise RuntimeError(f"ComfyUI prompt {prompt_id} failed: {status}")

            await asyncio.sleep(poll_interval)
            elapsed += poll_interval

        raise TimeoutError(f"ComfyUI prompt {prompt_id} timed out after {timeout}s")
    finally:
        if should_close:
            await client.aclose()


def extract_image_filename(history: dict) -> Optional[str]:
    """Extract the output image filename from ComfyUI history result."""
    outputs = history.get("outputs", {})
    for node_id, node_output in outputs.items():
        images = node_output.get("images", [])
        if images:
            return images[0].get("filename")
    return None


async def download_image(
    filename: str,
    save_path: str,
    client: Optional[httpx.AsyncClient] = None,
) -> str:
    """Download a generated image from ComfyUI and save to disk."""
    url = f"{settings.comfyui_url}/view"
    params = {"filename": filename}

    should_close = client is None
    if client is None:
        client = httpx.AsyncClient(timeout=30.0)

    try:
        resp = await client.get(url, params=params)
        resp.raise_for_status()

        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        with open(save_path, "wb") as f:
            f.write(resp.content)

        logger.info("Saved image to %s", save_path)
        return save_path
    finally:
        if should_close:
            await client.aclose()


async def generate_scene_image(
    project_id: str,
    scene_index: int,
    sd_prompt: str,
    negative_prompt: str = "ugly, blurry, low quality, deformed, nsfw",
    seed: Optional[int] = None,
    width: int = 1344,
    height: int = 768,
) -> str:
    """Generate an image for a scene: build workflow, queue, poll, download.

    Returns the local path to the saved image.
    """
    if seed is None:
        seed = scene_index * 1000 + 42

    workflow = build_workflow(
        prompt=sd_prompt,
        negative_prompt=negative_prompt,
        seed=seed,
        width=width,
        height=height,
    )

    async with httpx.AsyncClient(timeout=60.0) as client:
        prompt_id = await queue_prompt(workflow, client=client)
        history = await poll_completion(prompt_id, client=client)

        filename = extract_image_filename(history)
        if not filename:
            raise RuntimeError(f"No image output found for prompt {prompt_id}")

        scene_dir = os.path.join(
            settings.workspace_dir, project_id, "scenes", f"scene_{scene_index}"
        )
        save_path = os.path.join(scene_dir, "base_image.png")

        await download_image(filename, save_path, client=client)

    return save_path
