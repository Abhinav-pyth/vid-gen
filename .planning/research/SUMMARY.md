# Research Summary

**Project:** Hindi Animated YouTube Video Generator
**Synthesized:** 2026-03-06

## Executive Summary

Building a local AI-powered pipeline to turn Hindi stories into animated YouTube videos. The pipeline chains: FastAPI web app → Ollama (scene planning) → ComfyUI/Stable Diffusion (image gen) → WAN 2.2 (animation) → Hindi TTS → FFmpeg (video compilation). n8n orchestrates the complex multi-step workflows, with an MCP server enabling AI agent access.

## Key Stack Decisions

| Component | Recommendation | Rationale |
|-----------|---------------|-----------|
| **Web framework** | FastAPI + Jinja2/HTMX | Async-first, SSE for progress streaming, Python ML ecosystem |
| **LLM** | Ollama + Qwen 3 32B | Best Hindi multilingual support, structured JSON output, fits 24GB VRAM |
| **Image gen** | ComfyUI + Dreamshaper 8 | Best animation-ready character art on SD 1.5 |
| **Animation** | WAN 2.2 (5B GGUF) | Replaces AnimateDiff — cinematic quality, 8GB VRAM, image-to-video |
| **Hindi TTS** | Coqui XTTS-v2 (community fork) or Kokoro TTS | Local, Hindi support, voice cloning capable. Kokoro is newer/lighter |
| **Video compilation** | FFmpeg + MoviePy 2 | Industry standard, handles concat + encoding + subtitles |
| **Orchestration** | n8n (self-hosted Docker) | MCP server support, visual workflow debugging, webhook-based async |
| **RAG** | PageIndex (vectorless) with SQLite FTS5 fallback | Lightweight, no vector DB infra needed |

## Critical Risks

1. **GPU VRAM contention** — Ollama, ComfyUI, TTS sharing one GPU. Must run sequentially, not concurrently.
2. **Character inconsistency** — SD generates different-looking characters per scene. Needs IP-Adapter/ControlNet or LoRA.
3. **Hindi TTS quality** — No local solution is perfect. Need early validation and fallback chain.
4. **PageIndex + Ollama compatibility** — Unverified. SQLite FTS5 as fallback.
5. **n8n workflow timeouts** — Long-running AI tasks need async/webhook patterns, not blocking HTTP.

## Architecture Summary

```
User → FastAPI (orchestrator) → n8n (complex workflows) → [Ollama, ComfyUI, TTS, FFmpeg]
                                                        → MCP Server (AI agent access)
```

- FastAPI owns pipeline state machine and simple sequential steps
- n8n handles complex multi-step loops (scene planning → image gen cycle)
- File-based inter-service communication (shared filesystem, pass file paths)
- Services run in Docker containers, orchestrated via Docker Compose

## Feature Priorities

### Table Stakes (must have)
- Hindi story text input with Devanagari support
- LLM scene breakdown (Ollama)
- AI image generation per scene (ComfyUI)
- Hindi TTS narration
- Audio-video sync
- MP4 export (H.264 + AAC)
- Scene preview with re-generation
- Progress feedback (WebSocket/SSE)
- Ken Burns animation (pan/zoom minimum)
- Background music layer
- Subtitle/caption generation (Hindi)

### Differentiators (competitive advantage)
- Character consistency (IP-Adapter/LoRA)
- Full AnimateDiff/WAN 2.2 motion
- n8n visual workflow customization
- Fully local / zero-cloud
- Voice cloning
- Hindi-aware cultural prompting
- YouTube direct upload
- Thumbnail generation
- RAG story enhancement
- Batch generation

## Suggested Phase Structure (Coarse, 3-5 phases)

1. **Foundation + Core Pipeline** — FastAPI app, n8n setup, Ollama scene planning, basic image gen, Ken Burns animation, FFmpeg compilation. End-to-end "story in, video out" with basic quality.
2. **Audio + Quality** — Hindi TTS integration, audio-video sync, subtitles, background music, scene preview/edit UI, progress feedback. Video becomes "YouTube-ready."
3. **Advanced Animation + Polish** — WAN 2.2 animation, character consistency (IP-Adapter), MCP server, RAG integration, thumbnail gen, YouTube upload. Full feature set.

## Research Flags

- **Validate early (Phase 1):** PageIndex + Ollama compatibility, GPU VRAM management strategy
- **Validate mid (Phase 2):** Hindi TTS quality with actual story narration, audio-video sync pipeline
- **Needs phase research:** Character consistency techniques (Phase 3), MCP server integration patterns (Phase 3)

---
*Synthesized: 2026-03-06*
*Sources: STACK.md, FEATURES.md, ARCHITECTURE.md, PITFALLS.md*
