"""Character reference sheet generation and IP-Adapter consistency service."""

import logging
import os
from typing import Optional

from app.services.comfyui import (
    build_char_sheet_workflow,
    build_ip_adapter_workflow,
    queue_prompt,
    poll_completion,
    extract_image_filename,
    download_image,
)

logger = logging.getLogger(__name__)


async def generate_character_sheet(
    character_description: str,
    output_path: str,
    seed: int = 42,
) -> str:
    """Generate a character reference sheet image via ComfyUI.

    Returns the local path to the saved reference sheet image.
    """
    import httpx

    workflow = build_char_sheet_workflow(
        character_description=character_description,
        seed=seed,
    )

    async with httpx.AsyncClient(timeout=120.0) as client:
        prompt_id = await queue_prompt(workflow, client=client)
        history = await poll_completion(prompt_id, client=client)

        filename = extract_image_filename(history)
        if not filename:
            raise RuntimeError(f"No image output for character sheet prompt {prompt_id}")

        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        await download_image(filename, output_path, client=client)

    logger.info("Character sheet saved to %s", output_path)
    return output_path


async def generate_consistent_image(
    prompt: str,
    reference_image_path: str,
    output_path: str,
    weight: float = 0.6,
    seed: int = 42,
) -> str:
    """Generate an image with IP-Adapter character consistency.

    Returns the local path to the saved image.
    """
    import httpx

    workflow = build_ip_adapter_workflow(
        prompt=prompt,
        reference_image_path=reference_image_path,
        weight=weight,
        seed=seed,
    )

    async with httpx.AsyncClient(timeout=120.0) as client:
        prompt_id = await queue_prompt(workflow, client=client)
        history = await poll_completion(prompt_id, client=client)

        filename = extract_image_filename(history)
        if not filename:
            raise RuntimeError(f"No image output for IP-Adapter prompt {prompt_id}")

        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        await download_image(filename, output_path, client=client)

    logger.info("Consistent image saved to %s", output_path)
    return output_path
