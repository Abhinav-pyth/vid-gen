---
phase: 02-audio-sync-interactive-ui
plan: 02
subsystem: pipeline, ui
tags: [sse, tts, audio-mixing, subtitles, fastapi, jinja2, eventsource]

requires:
  - phase: 02-audio-sync-interactive-ui/01
    provides: "TTS, audio mixer, subtitle services"
  - phase: 01-foundation-pipeline
    provides: "Pipeline, ComfyUI, animation, video compilation"
provides:
  - "Extended 6-stage pipeline with audio narration and subtitle burning"
  - "SSE progress broadcasting for real-time pipeline feedback"
  - "Scene preview/edit/regenerate UI and API endpoints"
affects: [03-advanced-features]

tech-stack:
  added: []
  patterns: [sse-broadcaster-singleton, audio-driven-animation-duration]

key-files:
  created:
    - app/services/progress.py
    - app/routes/progress.py
    - app/templates/preview.html
    - tests/test_progress.py
    - tests/test_scene_edit.py
    - tests/test_pipeline_v2.py
  modified:
    - app/services/pipeline.py
    - app/models.py
    - app/routes/projects.py
    - app/templates/status.html
    - app/main.py

key-decisions:
  - "Audio duration drives animation duration (narration before animation stage)"
  - "SSE broadcaster uses asyncio.Queue fan-out pattern with singleton"
  - "Minimum 3s animation duration even for short audio clips"

patterns-established:
  - "ProgressBroadcaster: singleton fan-out via asyncio.Queue per subscriber"
  - "Pipeline stages emit progress events at each transition"

requirements-completed: [INPT-04, INPT-05, INPT-06, SCEN-04, ORCH-02]

duration: 11min
completed: 2026-03-10
---

# Phase 2 Plan 2: Interactive Pipeline & SSE Progress Summary

**Extended pipeline with TTS narration, audio mixing, subtitle burning, SSE real-time progress, and scene preview/edit UI**

## Performance

- **Duration:** 11 min
- **Started:** 2026-03-10T06:12:07Z
- **Completed:** 2026-03-10T06:23:19Z
- **Tasks:** 3
- **Files modified:** 11

## Accomplishments
- 6-stage pipeline: planning -> generating -> narrating -> animating -> mixing -> compiling
- SSE progress broadcaster with real-time streaming to browser via EventSource
- Scene preview page with inline editing, regeneration, and music selection
- Audio duration drives animation duration for lip-sync alignment

## Task Commits

Each task was committed atomically:

1. **Task 1: SSE progress broadcaster and scene edit endpoints** - `531fd66` (feat)
2. **Task 2: Extended pipeline with audio stages** - `290c984` (feat)
3. **Task 3: Preview and status UI pages with app wiring** - `33c58c3` (feat)

## Files Created/Modified
- `app/services/progress.py` - ProgressBroadcaster singleton with subscribe/emit/unsubscribe
- `app/routes/progress.py` - SSE streaming endpoint for pipeline progress
- `app/templates/preview.html` - Scene preview cards with edit/regenerate/music UI
- `app/templates/status.html` - Updated with SSE EventSource and polling fallback
- `app/services/pipeline.py` - Extended with narration, mixing, subtitle stages
- `app/models.py` - Added NARRATING and MIXING to JobStatus enum
- `app/routes/projects.py` - Added GET/PATCH/POST scene endpoints
- `app/main.py` - Mounted progress router, workspace static files, preview route
- `tests/test_progress.py` - Broadcaster unit tests and SSE endpoint tests
- `tests/test_scene_edit.py` - Scene CRUD endpoint tests
- `tests/test_pipeline_v2.py` - Extended pipeline stage order and audio-driven duration tests

## Decisions Made
- Audio duration drives animation: narration stage runs before animation so TTS duration determines Ken Burns animation length
- SSE broadcaster uses asyncio.Queue fan-out with module-level singleton for simplicity
- Minimum 3s animation duration to prevent degenerate short clips

## Deviations from Plan
None - plan executed exactly as written.

## Issues Encountered
- SSE tests required background task to emit events after subscription (pre-emitted events had no subscribers)
- Scene edit tests needed monkeypatch of settings.database_path to use temp DB

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- Full audio-visual pipeline operational with all 6 stages
- Interactive UI allows scene editing and regeneration
- Ready for Phase 3 advanced features (RAG, n8n orchestration)

---
*Phase: 02-audio-sync-interactive-ui*
*Completed: 2026-03-10*
