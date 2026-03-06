# Technology Stack

**Project:** Hindi Animated YouTube Video Generator
**Researched:** 2026-03-06

## Recommended Stack

### Core Framework

| Technology | Version | Purpose | Why |
|------------|---------|---------|-----|
| Python | 3.10+ | Primary language | Best ML/AI ecosystem; required by all major components (ComfyUI, Ollama SDK, TTS models). 3.10 is the floor due to FastAPI 0.135+ requirement. |
| FastAPI | 0.135.x | Web backend + API layer | Built-in SSE support (new in 0.135.0) for streaming generation progress; async-first architecture handles long-running AI tasks without blocking; 287M monthly downloads, rock-solid. |
| Uvicorn | latest | ASGI server | Standard FastAPI deployment server; async support critical for concurrent AI pipeline tasks. |
| Jinja2 | latest | HTML templating | Project constraint (HTML/Jinja frontend); lightweight, server-rendered UI avoids frontend framework complexity for a pipeline-focused app. |

**Confidence:** HIGH -- FastAPI version verified via PyPI (Mar 2026). Python 3.10 requirement verified.

### LLM / Scene Planning

| Technology | Version | Purpose | Why |
|------------|---------|---------|-----|
| Ollama | 0.17.x | Local LLM serving | Latest is 0.17.6 (Mar 4, 2026). Releases every ~2 days. Dead-simple model management (`ollama pull`, `ollama run`). REST API at localhost:11434. Tool calling and web search support built-in. |
| Qwen 3 (32B) | latest | Scene planning + script breakdown | Best multilingual model for Hindi content planning. 128K context window supports feeding entire story outlines. Strong structured output for JSON scene descriptions. |
| Llama 3.3 (8B) | latest | Fallback / lighter tasks | 108M+ downloads, excellent for quick iterations and testing on lower VRAM. Use for prompt generation and metadata tasks. |
| ollama (Python SDK) | latest | Python integration | Official SDK; supports chat, generate, tool calling natively. Prefer over raw httpx for Ollama-specific features. |

**Rationale for Qwen 3 over alternatives:**
- DeepSeek-R1: Better at reasoning but slower; overkill for scene descriptions.
- Mistral 7B: Too small for reliable Hindi content and structured JSON output.
- Llama 3.3 70B: Excellent but requires 32GB+ VRAM; 8B variant is the pragmatic choice for secondary tasks.
- Qwen 3 32B hits the sweet spot: strong multilingual (Hindi), structured output, fits in 24GB VRAM.

**Confidence:** HIGH -- Ollama version verified via GitHub releases. Model recommendations from multiple sources.

### Image Generation + Animation

| Technology | Version | Purpose | Why |
|------------|---------|---------|-----|
| ComfyUI | 0.16.x | Image/animation pipeline engine | 100K+ GitHub stars. Node-based workflow = programmable via API. Supports AnimateDiff, WAN 2.2, and all SD models. WebSocket API for progress tracking. |
| WAN 2.2 (5B) | latest | Primary video generation | **USE THIS, NOT AnimateDiff.** Native video generation model with cinematic quality, scene coherence, MoE architecture. Runs on 8GB VRAM with GGUF quantization. Apache 2.0 license. |
| AnimateDiff Evolved | latest | Secondary/fallback animation | SD 1.5 based only (no SDXL). Good for simple short loops. Use as fallback when WAN 2.2 is too slow or for quick previews. |
| Dreamshaper 8 | SD 1.5 | Character image generation | Best SD 1.5 checkpoint for animation-ready character art. Use for initial character designs before WAN 2.2 video. |

**Critical decision: WAN 2.2 over AnimateDiff as primary.**
AnimateDiff is limited to SD 1.5 quality, produces short loops (16 frames default), and lacks scene coherence for YouTube-length content. WAN 2.2 produces cinematic-quality video with proper motion, supports text-to-video and image-to-video, and has native ComfyUI support. The 5B GGUF variant runs on 8GB VRAM.

**Workflow:** Ollama generates scene descriptions -> ComfyUI generates character images (Dreamshaper 8) -> WAN 2.2 animates images to video -> FFmpeg compiles final output.

**Required ComfyUI extensions:**
- `ComfyUI-AnimateDiff-Evolved` (Kosinkadink) -- 3,400+ stars, last updated Mar 2025
- `ComfyUI-VideoHelperSuite` -- video output handling
- `ComfyUI-Advanced-ControlNet` -- pose/composition control
- `controlnet-auxiliary-preprocessors` -- edge detection, pose estimation

**Required model files for WAN 2.2:**
- WAN 2.2 5B GGUF -> `ComfyUI/models/unet/`
- Lightx2v LoRA -> `ComfyUI/models/lora/`
- AutoVAE KL-f8 -> `ComfyUI/models/vae/`
- UMT5 Text Encoder -> `ComfyUI/models/text_encoders/`

**Confidence:** HIGH -- ComfyUI version verified (0.16.0, Mar 2026). WAN 2.2 setup confirmed across multiple 2025-2026 guides.

### Hindi Text-to-Speech

| Technology | Version | Purpose | Why |
|------------|---------|---------|-----|
| Coqui TTS (XTTS-v2) | latest (community fork) | **Primary TTS** -- high quality Hindi with voice cloning | Best quality Hindi TTS that runs locally. Supports voice cloning from 6-second reference audio. Install via `pip install -U coqui-tts` (community fork, original company shut down). **Requires fine-tuned Hindi checkpoint** -- base model is poor for Hindi. |
| IndicF5 (AI4Bharat) | latest | **Experimental/upgrade path** -- near-human Hindi quality | 1,417 hours training data, 11 Indian languages. MIT license. Near-human quality but slow inference (15-20s per sentence), immature tooling, and known Windows issues. Evaluate as upgrade path. |
| edge-tts | 7.0.2 | **Fallback** -- highest quality but requires internet | Uses Microsoft Azure Neural voices (hi-IN-SwaraNeural, hi-IN-MadhurNeural). Best prosody and naturalness. BUT requires internet connection -- violates "local only" constraint. Use only for quality benchmarking or if user opts in to cloud. |
| Piper TTS | latest | **Lightweight fallback** -- CPU-only, limited Hindi | Only 1 Hindi voice (hi_IN-rohan-medium). Robotic quality. Use only if GPU unavailable or for draft previews. |

**TTS Strategy (layered approach):**
1. **Default:** Coqui XTTS-v2 with Hindi fine-tuned checkpoint from HuggingFace (`Abhinay45/XTTS-Hindi-finetuned`)
2. **Upgrade path:** IndicF5 when inference speed improves and Windows issues resolve
3. **Quality benchmark:** edge-tts (requires internet, not for production, but useful for A/B comparison)
4. **CPU fallback:** Piper for quick draft previews

**Fine-tuned Hindi checkpoint:** [Abhinay45/XTTS-Hindi-finetuned](https://huggingface.co/Abhinay45/XTTS-Hindi-finetuned) -- trained on Mozilla CommonVoice 18 + IndicTTS Hindi Dataset. Voice cloning with 6-second reference audio.

**Confidence:** MEDIUM -- Coqui community fork is actively used but company is dead. Hindi fine-tuned checkpoint exists but quality varies. IndicF5 has known issues on Windows. Recommend testing all three early.

### Video Compilation

| Technology | Version | Purpose | Why |
|------------|---------|---------|-----|
| FFmpeg | 6.x+ | Primary video compilation | Direct CLI for concatenation, audio-video mux, H.264/AAC encoding. Use `-c copy` for lossless speed when possible. Handles YouTube-compatible MP4 output natively. Hardware-accelerated encoding via NVENC on NVIDIA GPUs. |
| ffmpeg-python | latest | Pythonic FFmpeg wrapper | Cleaner API than subprocess for building complex filter chains. Falls back to FFmpeg CLI under the hood. |
| MoviePy | 2.x | Text overlays + effects | MoviePy 2 (2025 rewrite) has cleaner API. Use specifically for: subtitle/text overlays, transitions between scenes, watermarks. Do NOT use for bulk concatenation (too slow, high RAM). |

**Hybrid approach (recommended):**
- **MoviePy 2** for creative assembly: text overlays, scene transitions, intro/outro effects
- **FFmpeg** for final encoding: H.264 video + AAC audio muxing, YouTube format compliance
- Never use MoviePy for the full pipeline -- it decodes every frame to RAM

**YouTube output spec:**
```
Format: MP4 (H.264 video, AAC audio)
Resolution: 1920x1080 or 1280x720
Frame rate: 24-30 fps
Audio: 44100 Hz stereo, 192kbps AAC
```

**Confidence:** HIGH -- FFmpeg and MoviePy 2 are well-documented, stable technologies.

### Workflow Orchestration

| Technology | Version | Purpose | Why |
|------------|---------|---------|-----|
| n8n | 2.10.x (stable) | Workflow automation + MCP server | Visual workflow builder. Built-in MCP Server Trigger node (v1.88.0+). Self-hosted via Docker. Handles the multi-step pipeline: input -> scene planning -> image gen -> animation -> audio -> compilation. |
| Docker | 20.10+ | n8n hosting | Required for self-hosted n8n. Compose setup with PostgreSQL backend. |
| PostgreSQL | 15+ | n8n backend database | Required by n8n for workflow state, execution history. |

**n8n MCP Integration:**
- n8n exposes workflows as MCP-compatible tools via `MCP Server Trigger` node
- FastAPI backend acts as MCP client, calling n8n workflows programmatically
- SSE (Server-Sent Events) for real-time progress streaming back to the web UI
- Each pipeline stage (scene plan, image gen, animate, TTS, compile) = separate n8n workflow

**Confidence:** HIGH -- n8n 2.10.x verified. MCP Server Trigger node confirmed available since v1.88.0.

### RAG System

| Technology | Version | Purpose | Why |
|------------|---------|---------|-----|
| PageIndex | latest | Vectorless RAG for story/character knowledge | 20.6K GitHub stars, MIT license. Uses hierarchical document tree + LLM reasoning instead of vector embeddings. 98.7% accuracy on benchmarks vs 50% for vector RAG. No vector DB infrastructure needed. |

**PageIndex integration considerations:**
- PageIndex requires an LLM for its reasoning-based retrieval. Default uses OpenAI API.
- **LOCAL COMPATIBILITY RISK:** Must verify PageIndex works with Ollama as LLM backend. The codebase is Python/MIT, so it should be modifiable, but this is not confirmed out of the box.
- If PageIndex cannot use Ollama: fork and modify to use Ollama's OpenAI-compatible API endpoint (`http://localhost:11434/v1/`), or use a simpler approach (SQLite + full-text search with FTS5).
- PageIndex also has an MCP server (`pageindex-mcp`) for integration with MCP-compatible agents.

**Fallback RAG approach (if PageIndex + Ollama fails):**
- SQLite with FTS5 full-text search for story/character retrieval
- Simple but effective for the document types in this project (stories, character bibles, scene descriptions)

**Use cases for RAG in this project:**
- Character consistency: retrieve character descriptions across scenes
- Story bible: maintain world-building details for accurate scene generation
- Previous generation recall: reference earlier scenes for visual consistency prompts

**Confidence:** LOW -- PageIndex local LLM support is unconfirmed. The project is new (Feb 2026 launch). Needs hands-on validation in Phase 1.

### Supporting Libraries

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| httpx | latest | Async HTTP client | All async calls between FastAPI and Ollama/ComfyUI |
| websocket-client | latest | ComfyUI WebSocket API | Real-time progress tracking from ComfyUI generation |
| Pydantic | 2.x | Data validation | Request/response models for all API endpoints |
| python-multipart | latest | File upload handling | Story text upload, reference audio upload |
| aiofiles | latest | Async file I/O | Reading/writing generated images and video files |
| Pillow | latest | Image processing | Thumbnail generation, image format conversion |
| soundfile | latest | Audio I/O | Reading/writing TTS audio output |
| numpy | latest | Array operations | Audio/image data manipulation |

## Alternatives Considered

| Category | Recommended | Alternative | Why Not |
|----------|-------------|-------------|---------|
| Animation | WAN 2.2 via ComfyUI | AnimateDiff only | AnimateDiff limited to SD 1.5, short loops, poor scene coherence. WAN 2.2 is the 2025-2026 standard for AI video. |
| Animation | WAN 2.2 via ComfyUI | Deforum | Deforum produces camera-motion-only animations, not true character animation. Outdated approach. |
| TTS | Coqui XTTS-v2 (fine-tuned) | Piper TTS | Piper Hindi voice is robotic, only 1 voice available. No voice cloning. |
| TTS | Coqui XTTS-v2 (fine-tuned) | edge-tts | Requires internet -- violates local-only constraint. |
| TTS | Coqui XTTS-v2 (fine-tuned) | IndicF5 | Near-human quality but slow (15-20s/sentence), Windows issues, immature tooling. Upgrade path, not day-1. |
| LLM | Qwen 3 32B | GPT-4/Claude API | Cloud-only, violates local constraint. |
| LLM | Qwen 3 32B | Llama 3.3 70B | Requires 32GB+ VRAM; 32B is the practical sweet spot. |
| RAG | PageIndex | ChromaDB/FAISS | Vector DBs require embedding models + chunking. PageIndex is simpler and more accurate for structured documents. |
| RAG | PageIndex | SQLite FTS5 | FTS5 is simpler but less intelligent retrieval. Keep as fallback. |
| Video | FFmpeg + MoviePy 2 | MoviePy only | MoviePy alone is too slow for full pipeline (decodes all frames to RAM). |
| Backend | FastAPI | Flask | Flask lacks native async support; critical for long-running AI tasks. |
| Orchestration | n8n (self-hosted) | Temporal/Airflow | Overkill for this use case. n8n has visual builder + MCP support. |

## Hardware Requirements

### Minimum (8GB VRAM -- GTX 1080 / RTX 3060)

| Component | Feasibility | Notes |
|-----------|-------------|-------|
| WAN 2.2 5B GGUF | Works | 480p output, slower generation |
| AnimateDiff SD 1.5 | Works | 512x512 max, 16 frames |
| Coqui XTTS-v2 | Works | GPU needed for real-time |
| Ollama Qwen 3 8B | Works | Smaller model, still good |
| ComfyUI | Works | One task at a time |

### Recommended (12-24GB VRAM -- RTX 3080/4090)

| Component | Feasibility | Notes |
|-----------|-------------|-------|
| WAN 2.2 5B | Excellent | 720p output, reasonable speed |
| WAN 2.2 14B FP8 | Possible (24GB) | Slow but highest quality |
| Coqui XTTS-v2 | Excellent | Real-time Hindi TTS |
| Ollama Qwen 3 32B | Works (24GB) | Full capability |
| Concurrent tasks | Possible | GPU sharing between Ollama and ComfyUI needs management |

### GPU Sharing Warning
Ollama and ComfyUI will compete for VRAM. The pipeline must be sequential (not concurrent) unless you have 48GB+ VRAM. Design the n8n workflow to release GPU between stages.

## Installation

```bash
# Core Python dependencies
pip install fastapi==0.135.1 uvicorn[standard] jinja2 python-multipart
pip install httpx websocket-client aiofiles pydantic

# Ollama SDK
pip install ollama

# TTS (Coqui XTTS-v2 community fork)
pip install -U coqui-tts
# Also install: torch, torchaudio (CUDA version matching your GPU)

# Video compilation
pip install moviepy==2.0.0 ffmpeg-python
# Also install FFmpeg system-wide (not pip)

# Image processing
pip install Pillow numpy soundfile

# PageIndex (clone from GitHub)
git clone https://github.com/VectifyAI/PageIndex.git
cd PageIndex && pip install -r requirements.txt

# Ollama (system install, not pip)
# Windows: Download from https://ollama.com/download
# Then: ollama pull qwen3:32b && ollama pull llama3.1:8b

# ComfyUI (clone from GitHub)
git clone https://github.com/Comfy-Org/ComfyUI.git
cd ComfyUI && pip install -r requirements.txt
# Then install custom nodes via ComfyUI Manager

# n8n (Docker)
docker pull n8nio/n8n:latest
# Use docker-compose with PostgreSQL (see ARCHITECTURE.md)
```

## Architecture Integration Map

```
User (Browser)
    |
    v
FastAPI (0.135.x) -- Web UI + API
    |
    +---> Ollama (localhost:11434) -- Scene planning, prompt generation
    |         Model: Qwen 3 32B
    |
    +---> n8n (Docker, MCP Server) -- Workflow orchestration
    |         |
    |         +---> ComfyUI (localhost:8188) -- Image + Video generation
    |         |         WAN 2.2 5B + Dreamshaper 8
    |         |
    |         +---> Coqui TTS -- Hindi narration
    |         |         XTTS-v2 + Hindi fine-tuned checkpoint
    |         |
    |         +---> FFmpeg + MoviePy -- Video compilation
    |
    +---> PageIndex -- RAG for story/character consistency
              Uses Ollama as LLM backend (needs verification)
```

## Sources

- [ComfyUI releases](https://newreleases.io/project/github/Comfy-Org/ComfyUI/release/v0.15.0) -- v0.16.0 confirmed Mar 2026
- [ComfyUI-AnimateDiff-Evolved](https://comfy.icu/extension/Kosinkadink__ComfyUI-AnimateDiff-Evolved) -- 3,400+ stars
- [WAN 2.2 ComfyUI Guide](https://apatero.com/blog/wan-2-2-comfyui-complete-guide-ai-video-generation-2025) -- complete setup guide
- [WAN 2.2 vs AnimateDiff](https://civitai.com/articles/19005/build-an-sdxl-img2vid-workflow-with-animatediffand-why-wan-22-is-the-answer) -- why WAN 2.2 replaces AnimateDiff
- [WAN 2.2 8GB VRAM guide](https://vocal.media/futurism/how-to-run-wan-2-2-in-comfy-ui-full-ai-video-workflow-works-on-8-gb-vram-ga4co0i3s) -- low VRAM setup
- [Ollama v0.17.6 release](https://github.com/ollama/ollama/releases/tag/v0.17.6) -- Mar 4, 2026
- [FastAPI on PyPI](https://pypi.org/project/fastapi/) -- v0.135.1 confirmed
- [Coqui TTS GitHub](https://github.com/coqui-ai/TTS) -- 44K+ stars, community maintained
- [XTTS Hindi fine-tuned](https://huggingface.co/Abhinay45/XTTS-Hindi-finetuned) -- pre-trained Hindi checkpoint
- [IndicF5 by AI4Bharat](https://github.com/AI4Bharat/IndicF5) -- near-human Hindi TTS
- [Piper Hindi voices](https://huggingface.co/rhasspy/piper-voices/discussions/18) -- limited Hindi support
- [edge-tts on PyPI](https://pypi.org/project/edge-tts/7.0.2/) -- v7.0.2, requires internet
- [Open-source TTS comparison](https://cosmo-edge.com/best-open-source-tts-models-comparison/) -- 25+ models evaluated
- [PageIndex GitHub](https://github.com/VectifyAI/PageIndex) -- 20.6K stars, MIT license
- [PageIndex accuracy](https://byteiota.com/vectorless-rag-pageindex-accuracy/) -- 98.7% on FinanceBench
- [n8n MCP setup](https://itnext.io/how-to-start-your-own-mcp-server-with-n8n-c8413dffd9a6) -- MCP Server Trigger node guide
- [n8n v2.10.x release](https://docs.n8n.io/release-notes/) -- stable version confirmed
- [n8n Docker setup](https://n8nera.tech/blog/how-to-install-self-host-n8n-guide/) -- 2026 self-hosting guide
- [ComfyUI API Python guide](https://www.comfyuiasapi.com/blog/convert-comfyui-workflow-to-api-in-python) -- WebSocket API integration
- [FFmpeg Python guide](https://medium.com/python-in-plain-english/mastering-ffmpeg-the-complete-guide-to-video-processing-in-python-ca9d76dec413) -- Feb 2026
- [MoviePy 2 overview](https://bastakiss.com/blog/python-5/exploring-moviepy-2-a-modern-approach-to-video-editing-in-python-618) -- 2025 rewrite
- [Ollama creative writing models](https://www.arsturn.com/blog/a-guide-to-the-best-ollama-models-for-creative-writing-and-rp) -- model comparison
- [Ollama complete guide 2025](https://practicalwebtools.com/blog/ollama-models-complete-guide-2025) -- all models explained
- [FastAPI + Ollama best practices](https://medium.com/@anjanikumar_47235/ai-ollama-with-fastapi-703cd5d26152) -- Feb 2026
