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

# Load workflow template once at module level
_WORKFLOW_PATH = Path(__file__).parent.parent.parent / "comfyui_workflows" / "txt2img.json"
_workflow_template: Optional[dict] = None


def _load_workflow() -> dict:
    """Load and cache the txt2img workflow template."""
    global _workflow_template
    if _workflow_template is None:
        with open(_WORKFLOW_PATH, "r") as f:
            _workflow_template = json.load(f)
    return _workflow_template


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
