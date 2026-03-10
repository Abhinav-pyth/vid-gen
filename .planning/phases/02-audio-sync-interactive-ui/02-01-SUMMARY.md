---
phase: 02-audio-sync-interactive-ui
plan: 01
subsystem: audio
tags: [tts, kokoro-onnx, pydub, pysubs2, hindi, audio-mixing, subtitles]

requires:
  - phase: 01-foundation-core-pipeline
    provides: "FastAPI app, config, project routes, pipeline structure"
provides:
  - "Hindi TTS service via kokoro-onnx"
  - "Audio mixing with background music ducking"
  - "ASS subtitle generation with Devanagari styling"
  - "Music upload and bundled track endpoints"
affects: [02-02, 02-03, pipeline-integration]

tech-stack:
  added: [kokoro-onnx, soundfile, pydub, pysubs2, sse-starlette, audioop-lts]
  patterns: [async TTS generation, pydub audio overlay with ducking, pysubs2 ASS styling]

key-files:
  created:
    - app/services/tts.py
    - app/services/audio_mixer.py
    - app/services/subtitles.py
    - tests/test_tts.py
    - tests/test_audio_mixer.py
    - tests/test_subtitles.py
    - tests/test_music_upload.py
    - static/music/.gitkeep
    - static/fonts/.gitkeep
  modified:
    - app/config.py
    - app/routes/projects.py
    - requirements.txt

key-decisions:
  - "audioop-lts added for Python 3.13 compatibility with pydub"
  - "WAV output format preserved throughout pipeline for quality"

patterns-established:
  - "TTS service pattern: async generator yielding audio chunks"
  - "Audio mixer: pydub overlay with volume ducking"

requirements-completed: [AUDIO-01, AUDIO-02, AUDIO-03, AUDIO-04, INPT-06]

duration: 7min
completed: 2026-03-10
---

# Phase 2 Plan 1: Audio Pipeline Services Summary

**Hindi TTS via kokoro-onnx, pydub audio mixing with ducking, and ASS subtitle generation with Devanagari styling**

## Performance

- **Duration:** 7 min
- **Started:** 2026-03-10T06:02:21Z
- **Completed:** 2026-03-10T06:09:23Z
- **Tasks:** 2
- **Files modified:** 12

## Accomplishments
- TTSService wraps kokoro-onnx for Hindi WAV generation with configurable voice/speed
- Audio mixer supports background music ducking and multi-file concatenation
- ASS subtitle generator with proper Devanagari font styling (Noto Sans Devanagari, size 48, bold, outlined)
- Music upload endpoint with extension/size validation, bundled track listing
- 12 passing tests across all services

## Task Commits

Each task was committed atomically:

1. **Task 1: TTS service, audio mixer, and subtitle generator** - `3f2c227` (feat)
2. **Task 2: Music upload endpoint and bundled track support** - `314bae5` (feat)

## Files Created/Modified
- `app/services/tts.py` - Hindi TTS service wrapping kokoro-onnx
- `app/services/audio_mixer.py` - Audio mixing with ducking and concatenation
- `app/services/subtitles.py` - ASS subtitle generation with Devanagari styling
- `app/config.py` - Added TTS/audio settings (model paths, voice, music dir, font)
- `app/routes/projects.py` - Music upload and bundled tracks endpoints
- `requirements.txt` - Added kokoro-onnx, soundfile, pydub, audioop-lts, pysubs2, sse-starlette
- `tests/test_tts.py` - TTS tests with mocked kokoro
- `tests/test_audio_mixer.py` - Mixer tests with pydub fixtures
- `tests/test_subtitles.py` - Subtitle generation and styling tests
- `tests/test_music_upload.py` - Upload validation and tracks listing tests

## Decisions Made
- Added `audioop-lts` for Python 3.13 compatibility (audioop module removed in 3.13, pydub requires it)
- WAV format preserved throughout audio pipeline for quality (no lossy compression until final video)

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] Added audioop-lts dependency for Python 3.13**
- **Found during:** Task 1 (test execution)
- **Issue:** Python 3.13 removed the `audioop` module; pydub fails to import without it
- **Fix:** Installed `audioop-lts` backport package and added to requirements.txt
- **Files modified:** requirements.txt
- **Verification:** pydub imports successfully, all tests pass
- **Committed in:** 3f2c227 (Task 1 commit)

---

**Total deviations:** 1 auto-fixed (1 blocking)
**Impact on plan:** Essential fix for Python 3.13 compatibility. No scope creep.

## Issues Encountered
None beyond the audioop compatibility fix above.

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- All three audio services ready for pipeline integration (Plan 02-02)
- TTS requires kokoro model files at runtime (models/kokoro-v1.0.onnx, models/voices-v1.0.bin)
- Noto Sans Devanagari font needed at static/fonts/ for subtitle burning

---
*Phase: 02-audio-sync-interactive-ui*
*Completed: 2026-03-10*
