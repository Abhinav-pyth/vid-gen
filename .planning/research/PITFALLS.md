# Pitfalls

**Domain:** Local AI-powered Hindi animated YouTube video generation
**Researched:** 2026-03-06
**Confidence:** MEDIUM-HIGH (synthesized from stack, features, and architecture research findings)

## Critical Pitfalls

### 1. GPU VRAM Contention Between Services
**Risk:** HIGH
**Phase:** 1 (Foundation)

Ollama, ComfyUI/Stable Diffusion, and TTS all need GPU. Running them concurrently causes OOM crashes.

- **Warning signs:** Random CUDA out-of-memory errors, services crashing mid-generation
- **Prevention:** Sequential GPU usage — n8n workflows must unload one model before loading the next. Ollama can be configured to release VRAM after inference. ComfyUI should be the primary GPU consumer.
- **Mitigation:** Use `OLLAMA_NUM_PARALLEL=1` and `OLLAMA_MAX_LOADED_MODELS=1`. Sequence pipeline stages so only one GPU-heavy service runs at a time.

### 2. Character Inconsistency Across Scenes
**Risk:** HIGH
**Phase:** 2 (Image/Animation Generation)

Stable Diffusion generates different-looking characters each time, even with the same prompt. A story needs the SAME character across 10-20 scenes.

- **Warning signs:** Characters change appearance between scenes — different hair, face, clothing
- **Prevention:** Use IP-Adapter + ControlNet for reference-based generation. Generate a reference character sheet first, then use it as conditioning for all subsequent scenes.
- **Mitigation:** LoRA training on a consistent character (more complex but more reliable). For MVP, accept some inconsistency and use strong prompting with seed locking.

### 3. Hindi TTS Quality Variance
**Risk:** MEDIUM-HIGH
**Phase:** 3 (Audio Generation)

No local Hindi TTS is perfect. Coqui XTTS-v2 (company shut down Dec 2024, community fork) has mixed quality. Kokoro TTS is newer but Hindi model quality unverified for long narration.

- **Warning signs:** Robotic-sounding narration, incorrect Hindi pronunciation, unnatural pauses
- **Prevention:** Test TTS early with sample Hindi scripts. Have a fallback chain: Coqui XTTS-v2 → Kokoro → edge-tts (requires internet, violates local-only but works as emergency fallback).
- **Mitigation:** Allow users to upload their own pre-recorded audio as an alternative to TTS.

### 4. Audio-Video Sync Drift
**Risk:** MEDIUM
**Phase:** 4 (Video Compilation)

TTS audio length doesn't match scene/animation duration. Scenes may be too short or too long for the narration.

- **Warning signs:** Narration continues over wrong scene, awkward silences between scenes
- **Prevention:** Scene-aware audio splitting — break narration into per-scene segments, then match each scene's animation duration to its audio segment length.
- **Mitigation:** FFmpeg `-shortest` flag as safety net. Add slight crossfades to mask minor sync issues.

### 5. n8n Workflow Timeouts on Long Generations
**Risk:** MEDIUM
**Phase:** 3-4 (Orchestration)

ComfyUI image generation can take 30-120 seconds per image. AnimateDiff/WAN 2.2 video generation takes minutes. n8n HTTP Request nodes have default timeouts.

- **Warning signs:** Workflows fail on the image/video generation step with timeout errors
- **Prevention:** Use n8n's webhook-based async pattern — trigger ComfyUI, then poll for completion via WebSocket, don't block on a single HTTP request. Set extended timeouts (300s+) on relevant nodes.
- **Mitigation:** The `n8n-nodes-comfyui` community node handles WebSocket polling natively.

### 6. PageIndex + Ollama Compatibility Unknown
**Risk:** MEDIUM
**Phase:** 1 (Foundation)

PageIndex (vectorless RAG) defaults to OpenAI API. Whether it works with Ollama's OpenAI-compatible endpoint is unverified.

- **Warning signs:** RAG queries fail or return garbage when using Ollama backend
- **Prevention:** Validate this integration in Phase 1 before building the rest of the pipeline on top of it. Have SQLite FTS5 as a fallback RAG approach.
- **Mitigation:** If PageIndex doesn't work with Ollama, use a simple BM25/FTS5 search over story content instead.

### 7. Template/Scene Prompt Quality
**Risk:** MEDIUM
**Phase:** 2 (Scene Planning)

Ollama scene breakdown produces vague or inconsistent image generation prompts. Bad prompts = bad images = bad video.

- **Warning signs:** Generated images don't match the story, scenes look random or disconnected
- **Prevention:** Use structured output from Ollama (JSON mode) with explicit fields: scene description, character positions, emotion, background, camera angle. Use prompt templates that force specificity.
- **Mitigation:** Allow users to edit scene prompts before generation. Show scene plan for approval.

### 8. Local Deployment Complexity
**Risk:** MEDIUM
**Phase:** 1 (Foundation)

Requires installing: Python, Node.js (n8n), Ollama, ComfyUI, FFmpeg, TTS models, SD models. Each has its own dependencies.

- **Warning signs:** Users can't get the app running, conflicting Python packages, missing system dependencies
- **Prevention:** Docker Compose for all services. Single `docker-compose up` to start everything. Pre-download model weights into a shared volume.
- **Mitigation:** Provide a health-check endpoint that validates all services are running and reports which are missing.

## Non-Critical but Important

### 9. Video Quality vs Generation Time Tradeoff
Generating high-quality 1080p animations takes 5-10x longer than 480p. Users will be frustrated by long waits.

- **Prevention:** Default to 720p. Offer quality presets (draft/standard/high). Show estimated generation time before starting.

### 10. YouTube Upload API Complexity
YouTube Data API v3 requires OAuth2, quotas, and review process for new apps.

- **Prevention:** For v1, focus on export (downloadable MP4). YouTube upload can be manual. Add API upload as a later feature.

### 11. Hindi Font Rendering for Subtitles
Devanagari script has complex ligatures. Basic text rendering (PIL/Pillow) often breaks Hindi characters.

- **Prevention:** Use a proper Hindi font (Noto Sans Devanagari). Test with complex conjunct characters early. Use FFmpeg's `drawtext` filter with proper font config.

---
*Researched: 2026-03-06*
*Sources: Synthesized from Stack, Features, and Architecture research findings*
