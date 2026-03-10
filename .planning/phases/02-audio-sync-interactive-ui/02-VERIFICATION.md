---
phase: 02-audio-sync-interactive-ui
verified: 2026-03-10T07:00:00Z
status: gaps_found
score: 9/10 must-haves verified
gaps:
  - truth: "n8n workflow calls extended pipeline stages via HTTP"
    status: partial
    reason: "HTTP API endpoints exist and are callable by n8n, but no n8n workflow definition or n8n-specific webhook handler exists. ORCH-02 requires n8n to orchestrate the stages."
    artifacts:
      - path: "n8n workflow definition"
        issue: "No n8n workflow JSON/YAML exists in the repo"
    missing:
      - "n8n workflow definition that calls pipeline stages"
      - "Or explicit documentation that n8n orchestration is deferred to a later phase"
---

# Phase 2: Audio Sync & Interactive UI Verification Report

**Phase Goal:** Videos have Hindi narration, subtitles, and background music; user can preview scenes, edit prompts, and monitor progress in real time
**Verified:** 2026-03-10T07:00:00Z
**Status:** gaps_found
**Re-verification:** No -- initial verification

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | TTS service generates Hindi WAV audio from text input | VERIFIED | `app/services/tts.py` (43 lines), TTSService class with Kokoro integration, generate_scene_audio method |
| 2 | Per-scene audio segments are produced with measurable duration | VERIFIED | Pipeline calls generate_scene_audio per scene, returns float duration |
| 3 | Background music is mixed with narration and ducked during speech | VERIFIED | `app/services/audio_mixer.py` (56 lines), mix_with_ducking with AudioSegment overlay |
| 4 | ASS subtitles are generated with correct Devanagari text and timing | VERIFIED | `app/services/subtitles.py` (60 lines), pysubs2.SSAFile creation with Devanagari styling |
| 5 | User can upload background music or select bundled tracks | VERIFIED | POST /projects/{id}/music and GET /music/tracks endpoints in projects.py |
| 6 | User can preview generated scenes and edit descriptions/prompts | VERIFIED | `app/templates/preview.html` (210 lines), fetch calls to /scenes endpoints |
| 7 | User can re-generate individual scenes without re-running entire pipeline | VERIFIED | POST /projects/{id}/scenes/{idx}/regenerate endpoint, regenerate_scene in pipeline.py |
| 8 | User sees real-time progress via SSE during pipeline execution | VERIFIED | `app/services/progress.py` ProgressBroadcaster, `app/routes/progress.py` SSE endpoint, EventSource in status.html |
| 9 | Pipeline includes TTS, audio mixing, and subtitle burning stages | VERIFIED | pipeline.py references generate_scene_audio (1x), mix_with_ducking (2x), burn_subtitles (2x), broadcaster.emit (8x) |
| 10 | n8n workflow calls extended pipeline stages via HTTP | PARTIAL | HTTP API exists and is callable, but no n8n workflow definition in repo |

**Score:** 9/10 truths verified

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `app/services/tts.py` | Hindi TTS via kokoro-onnx | VERIFIED | 43 lines, TTSService class, Kokoro( pattern found |
| `app/services/audio_mixer.py` | Audio mixing with ducking | VERIFIED | 56 lines, mix_with_ducking + concatenate_audio, AudioSegment used |
| `app/services/subtitles.py` | ASS subtitle generation | VERIFIED | 60 lines, SubtitleSegment + create_subtitles + burn_subtitles, pysubs2.SSAFile used |
| `app/services/progress.py` | SSE progress broadcasting | VERIFIED | 35 lines, ProgressBroadcaster class with emit/subscribe |
| `app/routes/progress.py` | SSE streaming endpoint | VERIFIED | 50 lines, router exported |
| `app/templates/preview.html` | Scene preview and edit UI | VERIFIED | 210 lines, fetch calls to /scenes endpoints |
| `app/templates/status.html` | Real-time status page | VERIFIED | 219 lines, EventSource SSE connection |
| `app/services/pipeline.py` | Extended pipeline with audio stages | VERIFIED | 221 lines, run_pipeline + regenerate_scene exported |
| `static/music/.gitkeep` | Music directory | VERIFIED | Exists |
| `static/fonts/.gitkeep` | Fonts directory | VERIFIED | Exists |

### Key Link Verification

| From | To | Via | Status | Details |
|------|----|-----|--------|---------|
| tts.py | kokoro-onnx | Kokoro class | WIRED | 1 match for Kokoro( |
| subtitles.py | pysubs2 | SSAFile | WIRED | 2 matches for SSAFile |
| audio_mixer.py | pydub | AudioSegment | WIRED | 5 matches for AudioSegment |
| pipeline.py | tts.py | generate_scene_audio | WIRED | 1 match |
| pipeline.py | audio_mixer.py | mix_with_ducking | WIRED | 2 matches |
| pipeline.py | subtitles.py | burn_subtitles | WIRED | 2 matches |
| pipeline.py | progress.py | broadcaster.emit | WIRED | 8 matches |
| preview.html | /scenes API | fetch calls | WIRED | 3 matches for fetch.*scenes |
| status.html | /progress SSE | EventSource | WIRED | 1 match |

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|-----------|-------------|--------|----------|
| AUDIO-01 | 02-01 | Hindi narration via local TTS | SATISFIED | TTSService with kokoro-onnx in tts.py |
| AUDIO-02 | 02-01 | Per-scene audio with duration matching | SATISFIED | Pipeline generates per-scene WAV, audio drives animation duration |
| AUDIO-03 | 02-01 | Background music mixed with ducking | SATISFIED | mix_with_ducking in audio_mixer.py |
| AUDIO-04 | 02-01 | Hindi subtitles burned into video | SATISFIED | create_subtitles + burn_subtitles in subtitles.py, wired in pipeline |
| INPT-04 | 02-02 | Preview and regenerate individual scenes | SATISFIED | Preview UI + PATCH/POST scene endpoints + regenerate_scene |
| INPT-05 | 02-02 | Real-time progress feedback via SSE | SATISFIED | ProgressBroadcaster + SSE endpoint + EventSource in status.html |
| INPT-06 | 02-01, 02-02 | Upload or select background music | SATISFIED | POST /music upload + GET /music/tracks endpoints |
| SCEN-04 | 02-02 | Edit scene descriptions and prompts | SATISFIED | PATCH /scenes/{idx} endpoint + preview.html edit forms |
| ORCH-02 | 02-02 | n8n workflows handle full pipeline | PARTIAL | HTTP API callable by n8n, but no n8n workflow definition exists |

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| None found | - | - | - | - |

No TODO/FIXME/placeholder stubs detected in any phase 2 files. HTML placeholder attributes are legitimate form UX.

### Human Verification Required

### 1. TTS Audio Quality
**Test:** Run pipeline with Hindi story text, listen to generated audio
**Expected:** Intelligible Hindi speech with natural prosody
**Why human:** Audio quality is subjective, cannot verify programmatically

### 2. Preview UI Functionality
**Test:** Open preview page in browser, edit a scene description, click regenerate
**Expected:** Scene card updates with new image after regeneration
**Why human:** Visual layout, form interaction, and image rendering need browser testing

### 3. SSE Progress in Browser
**Test:** Start pipeline, open status page, watch progress updates
**Expected:** Stage names and progress percentages update in real time without page refresh
**Why human:** Real-time streaming behavior requires live browser observation

### Gaps Summary

One partial gap found: ORCH-02 requires n8n to orchestrate the pipeline stages, but no n8n workflow definition exists in the repository. The HTTP API endpoints are all present and callable by n8n, so the backend support is complete. The missing piece is the n8n workflow configuration itself. This may be intentionally deferred (n8n workflows are configuration, not code), but the requirement as stated is not fully satisfied.

All other 9 truths are fully verified with substantive implementations and complete wiring.

---

_Verified: 2026-03-10T07:00:00Z_
_Verifier: Claude (gsd-verifier)_
