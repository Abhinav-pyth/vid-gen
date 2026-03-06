# Hindi Animated YouTube Video Generator

## What This Is

A local web application that generates animated YouTube videos from Hindi stories. Users provide a story, audio script, and character design preferences — the app uses local AI (Ollama for scene planning, Stable Diffusion for animation, local TTS for Hindi narration) and n8n workflows to produce a complete animated video ready for YouTube upload.

## Core Value

Turn a Hindi story into a complete animated YouTube video using only local AI — no cloud APIs, no subscriptions, everything runs on the user's machine.

## Requirements

### Validated

(None yet — ship to validate)

### Active

- [ ] Web UI for story input (Hindi text), audio script, and character design preferences
- [ ] Local n8n MCP server for workflow automation
- [ ] RAG with page-index vectorless database for efficient data retrieval
- [ ] Ollama integration for scene planning and script breakdown
- [ ] Stable Diffusion (ComfyUI) for character image and animation generation
- [ ] AnimateDiff/Deforum for animated video sequences from generated images
- [ ] Local Hindi text-to-speech (Coqui TTS / Piper / edge-tts)
- [ ] n8n workflows to orchestrate: input → scene planning → character gen → animation → audio → video compilation
- [ ] Audio-video synchronization pipeline
- [ ] Final video output in YouTube-compatible format (MP4, H.264)
- [ ] Preview and edit functionality before final render
- [ ] Visual progress feedback during generation
- [ ] YouTube upload capability (direct or export)

### Out of Scope

- Cloud AI APIs (everything runs locally) — cost and privacy
- Multi-language support beyond Hindi — focus on one language done well
- Real-time video editing — too complex, use preview + re-generate
- Mobile app — web-first

## Context

- This is a fully local AI pipeline — Ollama for LLM, Stable Diffusion for images, local TTS for Hindi audio
- n8n serves as the workflow orchestration layer via MCP server
- The target user creates Hindi animated content for YouTube channels
- Video generation is a multi-step pipeline: story → scenes → images → animation → audio → video
- Hindi TTS quality varies — Coqui TTS and edge-tts both support Hindi with reasonable quality
- ComfyUI is the preferred Stable Diffusion interface for building complex image/animation pipelines

## Constraints

- **Local only**: All AI models run locally — no cloud API dependencies
- **Tech stack**: Python + FastAPI backend, HTML/Jinja frontend
- **Hardware**: Requires GPU for Stable Diffusion (NVIDIA recommended)
- **n8n**: Local self-hosted instance for workflow automation
- **Video format**: YouTube-compatible MP4 (H.264 video, AAC audio)

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| Python + FastAPI | Backend needs to orchestrate multiple local AI services; Python has best ML ecosystem | — Pending |
| Stable Diffusion via ComfyUI | Most flexible local image/animation pipeline; supports AnimateDiff | — Pending |
| Local TTS (Coqui/Piper/edge-tts) | No cloud dependency; Hindi support available | — Pending |
| n8n as workflow engine | Visual workflow builder; MCP server capability; handles complex orchestration | — Pending |
| Page-index vectorless DB | Lightweight RAG without heavy vector DB infrastructure | — Pending |

---
*Last updated: 2026-03-06 after initialization*
