# Architecture Patterns

**Domain:** Local AI-powered Hindi animated YouTube video generator
**Researched:** 2026-03-06

## Recommended Architecture

### High-Level System Diagram

```
                         +------------------+
                         |   User Browser   |
                         | (Jinja2/HTMX UI) |
                         +--------+---------+
                                  |
                                  | HTTP / SSE (progress)
                                  v
                         +------------------+
                         |   FastAPI App    |
                         |  (Orchestrator)  |
                         +--------+---------+
                                  |
                    +-------------+-------------+
                    |                           |
                    v                           v
          +-----------------+         +------------------+
          |   n8n Engine    |         |   MCP Server     |
          | (Workflow Exec) |<------->| (n8n-mcp-server) |
          +--------+--------+         +------------------+
                   |                         ^
          +--------+--------+--------+       |
          |        |        |        |       |
          v        v        v        v       |
      +------+ +------+ +-----+ +------+    |
      |Ollama| |Comfy | | TTS | |FFmpeg|    |
      | LLM  | | UI   | |Hindi| |Video |    |
      +------+ +------+ +-----+ +------+    |
                                             |
                                    AI Agents (Claude, etc.)
                                    can trigger via MCP
```

### Dual Access Model

The system has two entry points:

1. **Web UI (primary)** -- User interacts through browser, FastAPI serves pages and coordinates the pipeline.
2. **MCP Server (secondary)** -- AI agents (Claude Desktop, etc.) can trigger video generation workflows through the n8n MCP server, enabling conversational video creation.

FastAPI is the central coordinator. It does NOT delegate all orchestration to n8n. Instead, FastAPI owns the pipeline state machine and calls n8n workflows for specific multi-step sub-tasks where n8n's visual workflow builder adds value (e.g., the scene-planning-to-image-generation loop). Simple sequential steps (like calling FFmpeg) are handled directly by FastAPI.

## Component Boundaries

| Component | Responsibility | Port/Protocol | Communicates With |
|-----------|---------------|---------------|-------------------|
| **FastAPI App** | Web UI, pipeline state, job management, file management | `:8000` HTTP | n8n, Ollama, ComfyUI, TTS, FFmpeg |
| **n8n** | Complex multi-step workflow orchestration (scene loop) | `:5678` HTTP/Webhook | Ollama, ComfyUI (via community node) |
| **n8n MCP Server** | Exposes n8n workflows as MCP tools for AI agents | stdio/HTTP | n8n API |
| **Ollama** | Scene planning, script breakdown, prompt generation | `:11434` HTTP REST | Called by FastAPI or n8n |
| **ComfyUI** | Image generation, AnimateDiff animation | `:8188` HTTP + WebSocket | Called by FastAPI or n8n (via n8n-nodes-comfyui) |
| **TTS Engine** | Hindi text-to-speech audio generation | Local process or `:5002` HTTP | Called by FastAPI |
| **FFmpeg** | Video compilation, audio sync, final encoding | CLI subprocess | Called by FastAPI |
| **RAG/Page-Index DB** | Character design storage, prompt templates, project memory | Embedded | Called by FastAPI |

### Boundary Rules

- **Ollama** is stateless -- send prompt, get structured JSON back. No persistent connection needed.
- **ComfyUI** is stateful during generation -- connect via WebSocket for progress, poll `/history/{id}` for results.
- **TTS** is a fire-and-forget call -- send Hindi text, receive WAV/MP3 file.
- **FFmpeg** is a subprocess -- no server, called via `subprocess.run()` or `ffmpeg-python`.
- **n8n** workflows are triggered via webhook endpoints and return results via callback or polling.

## Data Flow: Story Input to Final MP4

### Phase 1: Input and Scene Planning

```
User submits:
  - Hindi story text
  - Audio script (narration text)
  - Character design preferences (style, colors, descriptions)
        |
        v
FastAPI receives input, creates Job record (SQLite)
        |
        v
FastAPI calls Ollama (POST /api/generate)
  - Prompt: "Break this story into scenes with visual descriptions"
  - Input: story text + character preferences
  - Output: Structured JSON with scenes array
        |
        v
[{scene_id: 1, visual_prompt: "...", narration: "...", duration_sec: 5}, ...]
```

**Key decision:** Ollama should output structured JSON. Use a system prompt that enforces JSON schema. Model recommendation: Llama 3 8B or Mistral 7B -- both handle structured output well at reasonable speed.

### Phase 2: Asset Generation (per scene) -- n8n Orchestrated

```
For each scene in scenes_array:
  |
  +---> n8n workflow triggered via webhook
  |       |
  |       +---> Step 1: Ollama enhances visual_prompt
  |       |     (adds style consistency tokens, negative prompts)
  |       |
  |       +---> Step 2: ComfyUI generates base image
  |       |     (via n8n-nodes-comfyui community node)
  |       |     Workflow: txt2img with character LoRA/IPAdapter
  |       |
  |       +---> Step 3: ComfyUI generates animation
  |       |     (AnimateDiff or img2vid workflow)
  |       |     Input: base image from Step 2
  |       |     Output: short video clip (2-5 sec)
  |       |
  |       +---> Step 4: Return assets to FastAPI
  |             (image path, video clip path)
  |
  +---> FastAPI calls TTS engine (parallel with above, or after)
          Input: scene narration text (Hindi)
          Output: audio WAV file per scene
```

**Why n8n here:** The scene generation loop has conditional logic (retry on bad generation, style consistency checks) and benefits from n8n's visual debugging. The n8n-nodes-comfyui community node handles ComfyUI's WebSocket complexity.

**Why NOT n8n for everything:** FFmpeg compilation and TTS are simple subprocess calls. Adding n8n overhead for `ffmpeg -i input.mp4 ...` adds latency and complexity with no benefit.

### Phase 3: Audio-Video Synchronization

```
FastAPI receives all scene assets:
  - scene_1_video.mp4, scene_1_audio.wav
  - scene_2_video.mp4, scene_2_audio.wav
  - ...
        |
        v
Sync logic (Python):
  1. Get audio duration per scene (ffprobe)
  2. Adjust video clip duration to match audio
     - If video shorter: loop/extend last frame
     - If video longer: trim to audio length
  3. Merge audio+video per scene (ffmpeg)
        |
        v
Per-scene synced clips ready
```

### Phase 4: Final Compilation

```
Synced scene clips + background music (optional)
        |
        v
FFmpeg concat demuxer:
  1. Create concat list file
  2. Concatenate all scene clips
  3. Add background music track (mixed lower)
  4. Add Hindi subtitles (from narration text)
  5. Encode to YouTube spec:
     - H.264 video, AAC audio
     - 1080p, 30fps
     - MP4 container
        |
        v
final_video.mp4 ready for preview
        |
        v
User previews in browser (HTML5 video player)
  - Can request re-generation of specific scenes
  - Can adjust timing/narration
        |
        v
Export / YouTube upload
```

## Where the MCP Server Fits

The MCP server is an **alternative entry point**, not part of the core pipeline.

```
Claude Desktop / AI Agent
        |
        | MCP Protocol (stdio or HTTP)
        v
n8n-mcp-server (@leonardsellem/n8n-mcp-server)
        |
        | n8n REST API
        v
n8n workflows (same ones the Web UI triggers)
        |
        v
[Same pipeline: Ollama -> ComfyUI -> TTS -> FFmpeg]
```

**Use case:** A content creator says to Claude: "Generate a Hindi animated video about a fox and grapes story, cartoon style, 3 minutes." Claude invokes the n8n workflow via MCP, which runs the full pipeline. The MCP server exposes these tools:

- `generate_video` -- trigger the full pipeline
- `list_projects` -- see existing projects
- `regenerate_scene` -- redo a specific scene
- `get_status` -- check pipeline progress

## Patterns to Follow

### Pattern 1: Job Queue with Status Tracking

**What:** Every video generation request creates a Job record in SQLite. The pipeline updates job status at each phase. The UI polls or uses SSE for progress.

**When:** Always -- video generation takes 10-60+ minutes.

**Example:**
```python
class JobStatus(str, Enum):
    PENDING = "pending"
    SCENE_PLANNING = "scene_planning"
    GENERATING_IMAGES = "generating_images"
    GENERATING_ANIMATION = "generating_animation"
    GENERATING_AUDIO = "generating_audio"
    COMPILING_VIDEO = "compiling_video"
    PREVIEW_READY = "preview_ready"
    COMPLETE = "complete"
    FAILED = "failed"

class Job(BaseModel):
    id: str
    status: JobStatus
    current_scene: int
    total_scenes: int
    error: Optional[str]
    output_path: Optional[str]
```

### Pattern 2: ComfyUI Workflow-as-JSON

**What:** Store ComfyUI workflows as JSON files in the project. Modify parameters programmatically before submitting via API. Never build workflows in code -- design them in ComfyUI's visual editor, export as API format, and parameterize.

**When:** Every ComfyUI interaction.

**Example:**
```python
import json

def load_and_parameterize_workflow(
    workflow_path: str,
    prompt: str,
    negative_prompt: str,
    seed: int,
    input_image_path: str = None
) -> dict:
    with open(workflow_path) as f:
        workflow = json.load(f)

    # Modify by node ID (from API export)
    workflow["6"]["inputs"]["text"] = prompt
    workflow["7"]["inputs"]["text"] = negative_prompt
    workflow["3"]["inputs"]["seed"] = seed

    if input_image_path:
        workflow["10"]["inputs"]["image"] = input_image_path

    return workflow
```

### Pattern 3: Service Health Checks

**What:** Before starting a pipeline job, verify all services are running. Fail fast with clear error messages.

**When:** On every job start and on application boot.

**Example:**
```python
async def check_services() -> dict:
    checks = {}

    # Ollama
    try:
        r = await httpx.get("http://localhost:11434/api/tags")
        checks["ollama"] = r.status_code == 200
    except:
        checks["ollama"] = False

    # ComfyUI
    try:
        r = await httpx.get("http://localhost:8188/system_stats")
        checks["comfyui"] = r.status_code == 200
    except:
        checks["comfyui"] = False

    # n8n
    try:
        r = await httpx.get("http://localhost:5678/healthz")
        checks["n8n"] = r.status_code == 200
    except:
        checks["n8n"] = False

    return checks
```

### Pattern 4: File-Based Inter-Service Communication

**What:** Services communicate via shared filesystem, not by passing binary data through HTTP. ComfyUI saves images to its output directory, FastAPI reads from there. TTS writes WAV files, FFmpeg reads them.

**When:** For all binary assets (images, audio, video clips).

**Why:** Avoids base64 encoding overhead, memory issues with large files, and timeout problems.

```
workspace/
  projects/
    {project_id}/
      input/
        story.txt
        characters.json
      scenes/
        scene_001/
          prompt.txt
          base_image.png
          animation.mp4
          narration.wav
          synced_clip.mp4
        scene_002/
          ...
      output/
        final_video.mp4
        subtitles.srt
```

## Anti-Patterns to Avoid

### Anti-Pattern 1: n8n for Everything

**What:** Routing every operation through n8n, including simple subprocess calls and direct API requests.

**Why bad:** n8n adds latency (webhook round-trip), complexity (workflow maintenance), and fragility (another service dependency) for operations that are one-line Python calls. Calling `subprocess.run(["ffmpeg", ...])` directly is simpler and more reliable than triggering an n8n workflow that calls FFmpeg.

**Instead:** Use n8n only for the complex scene generation loop where visual debugging, retry logic, and multi-service coordination justify the overhead.

### Anti-Pattern 2: Passing Binary Data Through n8n

**What:** Sending images/videos as base64 through n8n workflow nodes.

**Why bad:** n8n nodes have payload size limits, base64 inflates data by 33%, and debugging becomes impossible when workflow data is megabytes of encoded binary.

**Instead:** Pass file paths. All services share a filesystem. ComfyUI writes to `output/`, FastAPI reads from `output/`.

### Anti-Pattern 3: Synchronous Pipeline Execution

**What:** Blocking the FastAPI request thread while waiting for ComfyUI to generate images (which takes minutes).

**Why bad:** Browser timeout, blocked workers, no progress feedback.

**Instead:** Background task queue. FastAPI returns job ID immediately. Client polls or subscribes via SSE for status updates.

### Anti-Pattern 4: Hardcoded ComfyUI Workflows in Python

**What:** Building ComfyUI workflow JSON programmatically in Python code.

**Why bad:** Impossible to test visually, impossible to debug, breaks when ComfyUI updates node interfaces.

**Instead:** Design workflows in ComfyUI's visual editor, export as API JSON, store as template files, parameterize only the variables (prompt, seed, input image).

## Scalability Considerations

| Concern | Single User (Target) | Multiple Users | Production |
|---------|---------------------|----------------|------------|
| **GPU contention** | One job at a time, sequential scenes | Job queue with priority | Multiple GPUs, load balancing |
| **Storage** | ~1-5 GB per project, local disk | Managed cleanup, archival | Object storage |
| **Generation time** | 10-60 min per video, acceptable | Queue with ETA estimates | Parallel scene generation |
| **Memory** | 8-16 GB VRAM for SD + AnimateDiff | Model loading optimization | Dedicated GPU per service |

This project targets single-user local deployment. The architecture should NOT over-engineer for multi-user. Keep it simple: one job at a time, sequential processing, local filesystem.

## Suggested Build Order (Dependencies)

Build order follows the data flow -- each layer depends on the one before it.

```
Phase 1: Foundation
  FastAPI skeleton + SQLite job tracking + project file structure
  Health check endpoints for all services
  (Depends on: nothing)

Phase 2: Scene Planning
  Ollama integration (direct HTTP, no n8n yet)
  Story -> structured scene JSON
  (Depends on: Phase 1 + Ollama running)

Phase 3: Image Generation
  ComfyUI API integration (WebSocket client in Python)
  Load workflow JSON, parameterize, submit, retrieve results
  (Depends on: Phase 2 for scene prompts + ComfyUI running)

Phase 4: Animation
  AnimateDiff/img2vid ComfyUI workflows
  Image -> short video clip per scene
  (Depends on: Phase 3 for base images)

Phase 5: Hindi Audio
  TTS integration (XTTS-v2 or Piper)
  Scene narration text -> WAV files
  (Depends on: Phase 2 for narration text, parallel with Phases 3-4)

Phase 6: Video Compilation
  FFmpeg pipeline: sync audio+video, concatenate scenes, encode
  (Depends on: Phases 4 + 5 for all scene assets)

Phase 7: n8n Orchestration
  Move scene generation loop into n8n workflow
  n8n-nodes-comfyui + Ollama integration
  (Depends on: Phases 2-4 working individually first)

Phase 8: MCP Server
  n8n-mcp-server setup
  Expose workflows as MCP tools
  (Depends on: Phase 7 for working n8n workflows)

Phase 9: RAG + Polish
  Page-index vectorless DB for character/prompt memory
  Preview/edit UI, YouTube upload
  (Depends on: core pipeline working end-to-end)
```

**Critical insight:** Build and test each service integration independently BEFORE connecting them through n8n. This way, when n8n orchestration breaks, you know the individual services work and the problem is in the workflow wiring.

## Technology-Specific Architecture Notes

### ComfyUI Communication

ComfyUI exposes a REST + WebSocket API at port 8188:

- `POST /prompt` -- Queue a workflow (returns prompt_id)
- `GET /history/{prompt_id}` -- Get results after completion
- `WS /ws?clientId={uuid}` -- Real-time progress (% complete, current node)
- `GET /view?filename=...` -- Retrieve generated images

The WebSocket connection is important for progress reporting. FastAPI should maintain a WebSocket client to ComfyUI and forward progress events to the browser via SSE.

### Ollama Communication

Simple REST API at port 11434:

- `POST /api/generate` -- Text generation (streaming or non-streaming)
- `POST /api/chat` -- Chat-style generation
- `GET /api/tags` -- List available models

For scene planning, use `/api/generate` with `"stream": false` and `"format": "json"` to get structured output directly.

### TTS Architecture Decision

Based on research, the recommended TTS approach for Hindi:

- **Primary:** XTTS-v2 (Coqui fork) -- best local Hindi quality, supports voice cloning
- **Fallback:** Piper -- faster, lower quality, no GPU needed
- **Optional cloud fallback:** edge-tts -- best quality but requires internet (violates local-only constraint)

XTTS-v2 runs as an HTTP server on port 5002 or can be called as a Python library directly. For this pipeline, call it as a library (avoids another service to manage).

## Sources

- [n8n + ComfyUI community node](https://github.com/mason276752/n8n-nodes-comfyui) -- n8n-nodes-comfyui integration
- [n8n ComfyUI media generation template](https://n8n.io/workflows/4468-generate-ai-media-with-comfyui-images-video-3d-and-audio-bridge/) -- Official n8n workflow template
- [ComfyUI API endpoints guide](https://learncodecamp.net/comfyui-api-endpoints-complete-guide/) -- Complete API reference
- [FastAPI + ComfyUI WebSocket integration](https://medium.com/@arsalkhan963/building-a-fastapi-application-for-comfyui-workflows-771bb610ac47)
- [Production-ready ComfyUI API](https://www.viewcomfy.com/blog/building-a-production-ready-comfyui-api)
- [ComfyUI video generation patterns](https://comfyui.dev/blog/video-generation-in-comfyui/)
- [AnimateDiff + IPAdapter style consistency](https://apatero.com/blog/animatediff-ipadapter-combo-comfyui-complete-guide-2025)
- [Python webapp for ComfyUI + FFmpeg video pipeline](https://civitai.com/articles/24637/simple-python-webapp-to-generate-full-videos-with-comfyui-ffmpeg)
- [n8n Ollama integration](https://www.hostinger.com/tutorials/n8n-ollama-integration)
- [n8n MCP server (leonardsellem)](https://playbooks.com/mcp/leonardsellem/n8n-mcp-server)
- [n8n MCP nodes guide](https://www.leanware.co/insights/n8n-nodes-mcp-guide)
- [Hindi TTS comparison](https://cosmo-edge.com/best-open-source-tts-models-comparison/)
- [FFmpeg Python guide](https://medium.com/python-in-plain-english/mastering-ffmpeg-the-complete-guide-to-video-processing-in-python-ca9d76dec413)
