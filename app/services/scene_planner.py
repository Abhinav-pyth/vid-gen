"""Scene planning service using Ollama LLM."""

import json
import logging
from typing import Any, Optional

import httpx

from app.config import settings
from app.services.rag import init_rag_db, search_cultural_context

logger = logging.getLogger(__name__)

SCENE_SYSTEM_PROMPT = """You are a Hindi animated video scene planner. Given a Hindi story, decompose it into visual scenes for animation.

You MUST respond with valid JSON only. No markdown, no explanation, just the JSON object.

The JSON schema is:
{
  "scenes": [
    {
      "id": <integer, scene number starting from 1>,
      "description": "<detailed visual description of what happens in this scene>",
      "characters": "<list of characters present and their actions>",
      "emotion": "<dominant emotion: joy, sadness, excitement, fear, wonder, peace, anger, love>",
      "background": "<detailed background/setting description>",
      "camera_angle": "<camera perspective: wide shot, medium shot, close-up, bird's eye, low angle, over shoulder>",
      "sd_prompt": "<Stable Diffusion image generation prompt, English, detailed, include art style>",
      "narration": "<narration text for this scene, in Hindi>"
    }
  ]
}

Important guidelines:
- Create 3-8 scenes depending on story length
- Each sd_prompt should be detailed and include the art style
- Include Hindi cultural context in descriptions (festivals like Diwali/Holi, traditional clothing like saree/lehenga/dhoti/kurta, settings like villages/mandirs/havelis, food, music instruments)
- sd_prompt must be in English for Stable Diffusion compatibility
- narration should be in Hindi (Devanagari script)
- Vary camera angles across scenes for visual interest
- Each scene should advance the story meaningfully"""


def _build_user_prompt(
    story_text: str,
    audio_script: Optional[str] = None,
    character_prefs: Optional[dict] = None,
) -> str:
    """Build the user prompt from story input and preferences."""
    prompt_parts = [f"Hindi Story:\n{story_text}"]

    if audio_script:
        prompt_parts.append(f"\nAudio Script:\n{audio_script}")

    if character_prefs:
        style = character_prefs.get("style", "cartoon")
        prompt_parts.append(f"\nArt Style: {style}")

        desc = character_prefs.get("description")
        if desc:
            prompt_parts.append(f"Character Description: {desc}")

        colors = []
        if character_prefs.get("primary_color"):
            colors.append(f"primary: {character_prefs['primary_color']}")
        if character_prefs.get("secondary_color"):
            colors.append(f"secondary: {character_prefs['secondary_color']}")
        if colors:
            prompt_parts.append(f"Color Palette: {', '.join(colors)}")

    prompt_parts.append(
        "\nDecompose this story into visual scenes. "
        "Include the art style in each sd_prompt. "
        "Respond with JSON only."
    )

    return "\n".join(prompt_parts)


def _inject_style_into_prompts(scenes: list[dict], character_prefs: Optional[dict]) -> list[dict]:
    """Ensure art style and color preferences are in each sd_prompt."""
    if not character_prefs:
        return scenes

    style = character_prefs.get("style", "cartoon")
    style_suffix_map = {
        "cartoon": "cartoon style, vibrant colors, clean lines",
        "realistic": "photorealistic, detailed, cinematic lighting",
        "anime": "anime style, cel shading, expressive eyes",
    }
    style_suffix = style_suffix_map.get(style, style)

    for scene in scenes:
        prompt = scene.get("sd_prompt", "")
        if style not in prompt.lower():
            scene["sd_prompt"] = f"{prompt}, {style_suffix}"

        # Add color context if specified
        colors = []
        if character_prefs.get("primary_color"):
            colors.append(character_prefs["primary_color"])
        if character_prefs.get("secondary_color"):
            colors.append(character_prefs["secondary_color"])
        if colors and not any(c.lower() in prompt.lower() for c in colors):
            scene["sd_prompt"] += f", {' and '.join(colors)} color scheme"

    return scenes


async def plan_scenes(
    story_text: str,
    audio_script: Optional[str] = None,
    character_prefs: Optional[dict] = None,
    ollama_url: Optional[str] = None,
    model: Optional[str] = None,
) -> list[dict[str, Any]]:
    """Call Ollama to decompose a story into structured scenes.

    Args:
        story_text: The Hindi story text.
        audio_script: Optional narration script.
        character_prefs: Optional character preferences dict.
        ollama_url: Override Ollama URL (for testing).
        model: Override model name (for testing).

    Returns:
        List of scene dictionaries.

    Raises:
        ValueError: If Ollama fails to return valid JSON after retries.
        httpx.HTTPError: If Ollama is unreachable.
    """
    base_url = ollama_url or settings.ollama_url
    model_name = model or settings.ollama_model

    user_prompt = _build_user_prompt(story_text, audio_script, character_prefs)

    # RAG context injection: enrich prompt with cultural knowledge
    if settings.rag_enabled:
        try:
            init_rag_db(settings.rag_db_path)
            # Extract meaningful words and join with OR for FTS5 partial matching
            words = [w for w in story_text[:200].split() if len(w) > 2]
            key_terms = " OR ".join(words) if words else story_text[:200]
            rag_results = search_cultural_context(settings.rag_db_path, key_terms, limit=5)
            if rag_results:
                context_lines = []
                for r in rag_results:
                    context_lines.append(f"- {r['title']}: {r['content']}")
                rag_block = "\n\nCultural context for reference:\n" + "\n".join(context_lines)
                user_prompt = rag_block + "\n\n" + user_prompt
                logger.info("Injected %d RAG context entries into prompt", len(rag_results))
        except Exception as e:
            logger.warning("RAG context injection failed (non-fatal): %s", e)

    max_attempts = 3
    last_error = None

    for attempt in range(max_attempts):
        temperature = 0.7 if attempt == 0 else 0.0

        payload = {
            "model": model_name,
            "prompt": user_prompt,
            "system": SCENE_SYSTEM_PROMPT,
            "format": "json",
            "stream": False,
            "options": {
                "temperature": temperature,
            },
        }

        logger.info(
            "Ollama scene planning attempt %d/%d (temp=%.1f)",
            attempt + 1, max_attempts, temperature,
        )

        async with httpx.AsyncClient(timeout=httpx.Timeout(settings.ollama_timeout, read=settings.ollama_timeout)) as client:
            response = await client.post(
                f"{base_url}/api/generate",
                json=payload,
            )
            response.raise_for_status()

        result = response.json()
        raw_text = result.get("response", "")

        try:
            parsed = json.loads(raw_text)
            scenes = parsed.get("scenes", [])

            if not scenes:
                raise ValueError("No scenes in response")

            # Validate required fields
            required_fields = {
                "id", "description", "characters", "emotion",
                "background", "camera_angle", "sd_prompt", "narration",
            }
            for scene in scenes:
                missing = required_fields - set(scene.keys())
                if missing:
                    raise ValueError(f"Scene missing fields: {missing}")

            # Inject style preferences
            scenes = _inject_style_into_prompts(scenes, character_prefs)

            logger.info("Scene planning complete: %d scenes", len(scenes))
            return scenes

        except (json.JSONDecodeError, ValueError, KeyError) as e:
            last_error = e
            logger.warning(
                "Attempt %d failed: %s. Raw response: %s",
                attempt + 1, str(e), raw_text[:200],
            )
            continue

    raise ValueError(
        f"Failed to get valid scene JSON after {max_attempts} attempts. "
        f"Last error: {last_error}"
    )
