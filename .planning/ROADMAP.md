# Roadmap: Hindi Animated YouTube Video Generator

## Overview

This roadmap delivers a local AI video generation pipeline in three phases. Phase 1 establishes the end-to-end pipeline from Hindi story input to basic animated video output. Phase 2 adds Hindi audio narration, subtitles, background music, and interactive preview/edit capabilities to make videos YouTube-ready. Phase 3 layers on advanced AI animation, character consistency, RAG-enhanced storytelling, and YouTube publishing tools.

## Phases

**Phase Numbering:**
- Integer phases (1, 2, 3): Planned milestone work
- Decimal phases (2.1, 2.2): Urgent insertions (marked with INSERTED)

Decimal phases appear between their surrounding integers in numeric order.

- [x] **Phase 1: Foundation + Core Pipeline** - End-to-end story-to-video with basic image generation and Ken Burns animation (completed 2026-03-06)
- [x] **Phase 2: Audio, Sync, and Interactive UI** - Hindi TTS narration, audio-video sync, subtitles, scene preview/edit, progress feedback (completed 2026-03-10)
- [x] **Phase 3: Advanced Animation + Polish** - WAN 2.2 motion, character consistency, RAG enrichment, YouTube upload, MCP server (completed 2026-03-12)

## Phase Details

### Phase 1: Foundation + Core Pipeline
**Goal**: User can input a Hindi story and get a basic animated video out the other end -- the complete pipeline works end-to-end
**Depends on**: Nothing (first phase)
**Requirements**: INFR-01, INFR-02, INFR-03, INFR-04, INPT-01, INPT-02, INPT-03, SCEN-01, SCEN-02, SCEN-03, IMAG-01, IMAG-04, ANIM-01, ORCH-01, ORCH-04, VIDO-01, VIDO-02
**Success Criteria** (what must be TRUE):
  1. All local services (FastAPI, n8n, Ollama, ComfyUI) start via Docker Compose and pass health checks
  2. User can enter Hindi story text, audio script, and character preferences in a web form and submit
  3. System decomposes story into structured scenes with descriptions, character positions, and SD prompts via Ollama
  4. System generates images per scene via ComfyUI and applies Ken Burns pan/zoom animation
  5. System compiles animated scenes into a YouTube-compatible MP4 file (H.264, 1080p/720p, 30fps)
**Plans**: 3 plans

Plans:
- [x] 01-01-PLAN.md -- Infrastructure and service setup (Docker Compose, health checks, env config)
- [x] 01-02-PLAN.md -- Web UI input and Ollama scene planning pipeline
- [x] 01-03-PLAN.md -- Image generation, Ken Burns animation, and video compilation

### Phase 2: Audio, Sync, and Interactive UI
**Goal**: Videos have Hindi narration, subtitles, and background music; user can preview scenes, edit prompts, and monitor progress in real time
**Depends on**: Phase 1
**Requirements**: AUDIO-01, AUDIO-02, AUDIO-03, AUDIO-04, INPT-04, INPT-05, INPT-06, SCEN-04, ORCH-02
**Success Criteria** (what must be TRUE):
  1. System generates Hindi narration from story text using local TTS, with per-scene audio segments matching animation duration
  2. Hindi subtitles (Devanagari) are burned into the video, synced with narration timing
  3. Background music plays under narration with automatic volume ducking during speech
  4. User can preview generated scenes, edit scene descriptions/prompts, and re-generate individual scenes before final render
  5. User sees real-time progress feedback (SSE/WebSocket) during the generation pipeline
**Plans**: 2 plans

Plans:
- [x] 02-01-PLAN.md -- Audio pipeline services: Hindi TTS (kokoro-onnx), audio mixer (pydub), subtitles (pysubs2/ASS), music upload
- [x] 02-02-PLAN.md -- Scene preview/edit UI, SSE progress feedback, extended pipeline with audio stages

### Phase 3: Advanced Animation + Polish
**Goal**: Full-quality AI animation with character consistency, RAG-enriched cultural storytelling, and YouTube publishing workflow
**Depends on**: Phase 2
**Requirements**: ANIM-02, ANIM-03, IMAG-02, IMAG-03, VIDO-03, VIDO-04, ORCH-03, RAG-01, RAG-02, RAG-03
**Success Criteria** (what must be TRUE):
  1. User can choose between Ken Burns draft and WAN 2.2 full AI motion animation per scene
  2. Characters look consistent across all scenes in a video via IP-Adapter/ControlNet reference images
  3. RAG-retrieved cultural context (story templates, Hindi cultural references) enriches scene descriptions
  4. System generates a YouTube thumbnail from the best scene with Hindi title overlay and supports direct YouTube upload
  5. n8n MCP server exposes generation workflows as tools accessible by AI agents (Claude Desktop, etc.)
**Plans**: 2 plans

Plans:
- [x] 03-01-PLAN.md -- WAN 2.2 animation, IP-Adapter character consistency, quality toggle in pipeline
- [x] 03-02-PLAN.md -- RAG cultural knowledge base, YouTube publishing, n8n MCP server

## Progress

**Execution Order:**
Phases execute in numeric order: 1 -> 2 -> 3

| Phase | Plans Complete | Status | Completed |
|-------|----------------|--------|-----------|
| 1. Foundation + Core Pipeline | 3/3 | Complete   | 2026-03-06 |
| 2. Audio, Sync, and Interactive UI | 2/2 | Complete   | 2026-03-10 |
| 3. Advanced Animation + Polish | 2/2 | Complete   | 2026-03-12 |
