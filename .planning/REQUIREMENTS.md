# Requirements: Hindi Animated YouTube Video Generator

**Defined:** 2026-03-06
**Core Value:** Turn a Hindi story into a complete animated YouTube video using only local AI

## v1 Requirements

### Input & UI

- [x] **INPT-01**: User can input Hindi story text (Devanagari) via a web form textarea
- [x] **INPT-02**: User can provide audio script text separately from story text
- [x] **INPT-03**: User can specify character design preferences (style, attributes, appearance)
- [x] **INPT-04**: User can preview generated scenes and re-generate individual scenes before final render
- [x] **INPT-05**: User can see real-time progress feedback during the generation pipeline (SSE/WebSocket)
- [x] **INPT-06**: User can upload background music or select from bundled royalty-free tracks

### Scene Planning

- [x] **SCEN-01**: System uses Ollama (Qwen 3) to auto-decompose Hindi story into visual scenes
- [x] **SCEN-02**: Each scene has structured output: description, character positions, emotion, background, camera angle
- [x] **SCEN-03**: System generates Stable Diffusion prompts from scene descriptions
- [x] **SCEN-04**: User can edit scene descriptions and prompts before image generation

### Image Generation

- [x] **IMAG-01**: System generates character/scene images via ComfyUI + Stable Diffusion per scene
- [x] **IMAG-02**: Character consistency maintained across scenes using IP-Adapter/ControlNet reference images
- [x] **IMAG-03**: System generates a character reference sheet from user's character description
- [x] **IMAG-04**: Generated images match Hindi cultural context (clothing, settings, festivals)

### Animation

- [x] **ANIM-01**: System applies Ken Burns animation (pan/zoom) to generated images as baseline
- [x] **ANIM-02**: System generates full AI motion animation via WAN 2.2 image-to-video in ComfyUI
- [x] **ANIM-03**: User can choose animation quality level (Ken Burns draft vs WAN 2.2 full)

### Audio

- [x] **AUDIO-01**: System generates Hindi narration from story text using local TTS (Coqui XTTS-v2/Kokoro)
- [x] **AUDIO-02**: Audio is split per-scene and scene animation duration matches audio segment length
- [x] **AUDIO-03**: Background music is mixed with narration, with volume ducking during speech
- [x] **AUDIO-04**: Hindi subtitles (Devanagari) are burned into video, synced with TTS timestamps

### Video Output

- [x] **VIDO-01**: System compiles scenes into a single MP4 video (H.264 video, AAC audio) via FFmpeg
- [x] **VIDO-02**: Output video is YouTube-compatible (1080p/720p, 30fps minimum)
- [x] **VIDO-03**: System supports direct YouTube upload via YouTube Data API v3
- [x] **VIDO-04**: System generates YouTube thumbnail from best scene with Hindi title overlay

### Orchestration

- [x] **ORCH-01**: Local n8n instance orchestrates the multi-step generation pipeline
- [x] **ORCH-02**: n8n workflows handle: scene planning → image gen → animation → audio → video compilation
- [x] **ORCH-03**: n8n MCP server exposes workflows as tools for AI agents (Claude Desktop, etc.)
- [x] **ORCH-04**: GPU VRAM is managed sequentially — only one GPU-heavy service runs at a time

### RAG & Data

- [x] **RAG-01**: Page-index vectorless database stores story templates and cultural references
- [x] **RAG-02**: RAG-retrieved context enhances Ollama scene descriptions with cultural detail
- [x] **RAG-03**: Knowledge base grows over time as users create more content

### Infrastructure

- [x] **INFR-01**: All AI services run locally — no cloud API dependencies
- [x] **INFR-02**: Docker Compose setup for all services (FastAPI, n8n, Ollama, ComfyUI)
- [x] **INFR-03**: Health-check endpoint validates all services are running
- [x] **INFR-04**: Environment config via .env file (model paths, ports, settings)

## v2 Requirements

### Voice & Audio
- **VOICE-01**: Voice cloning from user-provided Hindi audio sample for consistent narrator
- **VOICE-02**: Multiple narrator voice selection

### Workflow
- **WORK-01**: Batch video generation from story collection (multiple episodes in one run)
- **WORK-02**: Bilingual metadata generation (Hindi + Roman Hindi) for YouTube SEO

### Quality
- **QUAL-01**: LoRA training pipeline for custom character consistency
- **QUAL-02**: Multiple animation style presets (realistic, cartoon, anime)

## Out of Scope

| Feature | Reason |
|---------|--------|
| Cloud AI APIs | Core value is local-only — no subscriptions, full privacy |
| Multi-language support | Hindi-only focus ensures quality; architecture is extensible |
| Real-time video editing/timeline | Completely different product (DaVinci/Premiere territory) |
| Mobile app | Web-first; responsive design covers mobile browsers |
| OpenAI/Gemini providers | Local Ollama only; no cloud LLM dependency |
| Authentication system | Single-user local app; no auth needed |
| Custom model training UI | Users can train LoRA externally; app consumes models |

## Traceability

| Requirement | Phase | Status |
|-------------|-------|--------|
| INPT-01 | Phase 1 | Complete |
| INPT-02 | Phase 1 | Complete |
| INPT-03 | Phase 1 | Complete |
| INPT-04 | Phase 2 | Complete |
| INPT-05 | Phase 2 | Complete |
| INPT-06 | Phase 2 | Complete |
| SCEN-01 | Phase 1 | Complete |
| SCEN-02 | Phase 1 | Complete |
| SCEN-03 | Phase 1 | Complete |
| SCEN-04 | Phase 2 | Complete |
| IMAG-01 | Phase 1 | Complete |
| IMAG-02 | Phase 3 | Complete |
| IMAG-03 | Phase 3 | Complete |
| IMAG-04 | Phase 1 | Complete |
| ANIM-01 | Phase 1 | Complete |
| ANIM-02 | Phase 3 | Complete |
| ANIM-03 | Phase 3 | Complete |
| AUDIO-01 | Phase 2 | Complete |
| AUDIO-02 | Phase 2 | Complete |
| AUDIO-03 | Phase 2 | Complete |
| AUDIO-04 | Phase 2 | Complete |
| VIDO-01 | Phase 1 | Complete |
| VIDO-02 | Phase 1 | Complete |
| VIDO-03 | Phase 3 | Complete |
| VIDO-04 | Phase 3 | Complete |
| ORCH-01 | Phase 1 | Complete |
| ORCH-02 | Phase 2 | Complete |
| ORCH-03 | Phase 3 | Complete |
| ORCH-04 | Phase 1 | Complete |
| RAG-01 | Phase 3 | Complete |
| RAG-02 | Phase 3 | Complete |
| RAG-03 | Phase 3 | Complete |
| INFR-01 | Phase 1 | Complete |
| INFR-02 | Phase 1 | Complete |
| INFR-03 | Phase 1 | Complete |
| INFR-04 | Phase 1 | Complete |

**Coverage:**
- v1 requirements: 35 total
- Mapped to phases: 35
- Unmapped: 0 ✓

---
*Requirements defined: 2026-03-06*
*Last updated: 2026-03-06 after initial definition*
