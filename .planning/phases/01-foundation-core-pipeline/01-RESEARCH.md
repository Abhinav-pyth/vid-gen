# Phase 1: Foundation + Core Pipeline — Research

**Phase:** 1
**Researched:** 2026-03-06
**Source:** Synthesized from project-level research (STACK.md, ARCHITECTURE.md, PITFALLS.md)

## Phase Scope

Deliver end-to-end: Hindi story input → scene planning → image generation → Ken Burns animation → MP4 output.

**Requirements:** INFR-01..04, INPT-01..03, SCEN-01..03, IMAG-01, IMAG-04, ANIM-01, ORCH-01, ORCH-04, VIDO-01, VIDO-02

## Technical Decisions

### Infrastructure (Plan 01-01)

**Docker Compose stack:**
- FastAPI app (Python 3.10+, FastAPI 0.135.x, Uvicorn, Jinja2) on `:8000`
- n8n (2.10.x) on `:5678` with PostgreSQL 15+ backend
- Ollama (0.17.x) on `:11434` — pre-pull Qwen 3 32B (or 8B fallback)
- ComfyUI (0.16.x) on `:8188` — with Dreamshaper 8 model + AnimateDiff extensions

**Health checks:**
- Ollama: `GET /api/tags` → 200
- ComfyUI: `GET /system_stats` → 200
- n8n: `GET /healthz` → 200
- FastAPI aggregates all checks at `/api/health`

**Environment config (.env):**
```
OLLAMA_HOST=http://localhost:11434
COMFYUI_HOST=http://localhost:8188
N8N_HOST=http://localhost:5678
OLLAMA_MODEL=qwen3:32b
SD_MODEL=dreamshaper_8.safetensors
OUTPUT_DIR=./workspace
```

**GPU VRAM management (ORCH-04):**
- `OLLAMA_NUM_PARALLEL=1`, `OLLAMA_MAX_LOADED_MODELS=1`
- Pipeline stages run sequentially — Ollama completes before ComfyUI starts
- n8n workflow enforces this order

**File structure (workspace pattern from ARCHITECTURE.md):**
```
workspace/
  projects/{project_id}/
    input/story.txt, characters.json
    scenes/scene_001/prompt.txt, base_image.png, animation.mp4
    output/final_video.mp4
```

### Web UI + Scene Planning (Plan 01-02)

**FastAPI + Jinja2 web form (INPT-01..03):**
- Textarea for Hindi story (Devanagari unicode support)
- Textarea for audio script
- Character preferences form (style dropdown, description text, color preferences)
- Submit triggers background job

**Job tracking (SQLite):**
```python
class JobStatus(str, Enum):
    PENDING = "pending"
    SCENE_PLANNING = "scene_planning"
    GENERATING_IMAGES = "generating_images"
    GENERATING_ANIMATION = "generating_animation"
    COMPILING_VIDEO = "compiling_video"
    COMPLETE = "complete"
    FAILED = "failed"
```

**Ollama scene planning (SCEN-01..03):**
- Use `POST /api/generate` with `"format": "json"` and `"stream": false`
- System prompt enforces JSON schema: `{scenes: [{id, description, characters, emotion, background, camera_angle, sd_prompt, narration}]}`
- Model: Qwen 3 (via Ollama) — best Hindi multilingual support
- IMAG-04 (cultural context): System prompt includes Hindi cultural vocabulary mapping → visual descriptors for SD

### Image Gen + Animation + Video (Plan 01-03)

**ComfyUI integration (IMAG-01):**
- Design txt2img workflow in ComfyUI visual editor → export as API JSON
- Parameterize: prompt, negative_prompt, seed, resolution
- Submit via `POST /prompt`, track via WebSocket `/ws?clientId={uuid}`
- Retrieve images via `GET /view?filename=...`
- Store workflows as JSON templates in `comfyui_workflows/` directory

**Ken Burns animation (ANIM-01):**
- FFmpeg `zoompan` filter: `zoompan=z='min(zoom+0.001,1.5)':d=150:s=1920x1080`
- Alternating pan/zoom patterns per scene for variety
- Each scene image → 5-10 second animated clip at 30fps

**Video compilation (VIDO-01, VIDO-02):**
- FFmpeg concat demuxer: create list file → concatenate all scene clips
- Encode to YouTube spec: H.264 video, AAC audio, 1080p/720p, 30fps
- `ffmpeg -f concat -i list.txt -c:v libx264 -preset medium -crf 18 -c:a aac -b:a 192k -r 30 output.mp4`

**n8n basic workflow (ORCH-01):**
- Single workflow: triggered by webhook from FastAPI
- Steps: receive job params → loop through scenes → call Ollama → call ComfyUI → return results
- n8n-nodes-comfyui community node for ComfyUI WebSocket handling

## Validation Architecture

### Test Strategy
- **Service health:** Automated health check on startup validates all 4 services
- **Scene planning:** Test with sample Hindi story → verify JSON output has correct schema
- **Image generation:** Verify ComfyUI generates images from parameterized workflow
- **Video output:** Verify final MP4 plays in browser, meets YouTube spec (ffprobe validation)
- **End-to-end:** Submit story → get MP4 (manual smoke test)

### Key Risks
1. **ComfyUI API complexity** — WebSocket integration is the hardest part. Mitigation: start with polling `/history/{id}` instead of WebSocket.
2. **Ollama JSON output reliability** — Hindi content may cause JSON parsing issues. Mitigation: retry with temperature 0 if JSON parse fails.
3. **GPU VRAM on Windows** — Docker GPU passthrough on Windows requires WSL2 + NVIDIA Container Toolkit. Mitigation: document requirements, test early.

## Sources
- Project research: `.planning/research/STACK.md`, `ARCHITECTURE.md`, `PITFALLS.md`
