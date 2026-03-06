---
phase: 01-foundation-core-pipeline
plan: 02
subsystem: ui, api, ai
tags: [fastapi, jinja2, ollama, sqlite, hindi, devanagari, scene-planning]

# Dependency graph
requires: []
provides:
  - Web input form for Hindi story, audio script, and character preferences
  - SQLite-backed project/job data model with CRUD operations
  - Ollama scene planning service with JSON schema enforcement and retry logic
  - Background pipeline wiring (form -> scene planning -> workspace storage)
  - Status page with polling for project progress
affects: [01-03, 02-01, 02-02]

# Tech tracking
tech-stack:
  added: [sqlite3, ollama-api, jinja2-templates]
  patterns: [background-task-pipeline, json-schema-enforcement, retry-with-temperature-decay]

key-files:
  created:
    - app/templates/index.html
    - app/templates/status.html
    - app/models.py
    - app/routes/projects.py
    - app/services/scene_planner.py
    - tests/test_input.py
    - tests/test_scene_planning.py
  modified:
    - app/main.py
    - app/config.py

key-decisions:
  - "SQLite for project storage (lightweight, no extra container needed)"
  - "Ollama format:json with retry (temperature 0.7 first, then 0 on retry)"
  - "Background scene planning via asyncio.create_task (non-blocking API response)"
  - "Style injection post-processing ensures SD prompts always include art style"

patterns-established:
  - "Background pipeline: create job -> return ID -> async task updates status"
  - "Ollama JSON enforcement: format:json + system prompt schema + validation + retry"
  - "Hindi text handling: UTF-8 throughout, Noto Sans Devanagari font"

requirements-completed: [INPT-01, INPT-02, INPT-03, SCEN-01, SCEN-02, SCEN-03, IMAG-04]

# Metrics
duration: 14min
completed: 2026-03-06
---

# Phase 1 Plan 02: Web UI Input and Ollama Scene Planning Summary

**Hindi story input form with Devanagari support, SQLite project model, and Ollama scene decomposition with JSON validation and retry logic**

## Performance

- **Duration:** 14 min
- **Started:** 2026-03-06T13:52:39Z
- **Completed:** 2026-03-06T14:07:13Z
- **Tasks:** 4
- **Files modified:** 9
- **Tests:** 33 passing (20 input/model + 13 scene planning)

## Accomplishments
- Web form with Hindi Devanagari textarea, audio script input, character style preferences (cartoon/realistic/anime)
- SQLite-backed project model with full CRUD, JSON scene storage, Hindi text round-trip integrity
- Ollama scene planner with structured JSON output (8 fields per scene), Hindi cultural context, retry with temperature decay
- End-to-end pipeline: form submit -> background scene planning -> workspace storage -> status page polling

## Task Commits

Each task was committed atomically:

1. **Task 1: Create web input form with Hindi support** - `cbfe818` (feat)
2. **Task 2: Create project/job data model** - `5a8bf7b` (feat)
3. **Task 3: Implement Ollama scene planning service** - `b40390d` (feat)
4. **Task 4: Wire form submission to scene planning pipeline** - `bd09b53` (feat)

## Files Created/Modified
- `app/templates/index.html` - Main input form with Hindi support and Noto Sans Devanagari font
- `app/templates/status.html` - Project status page with polling and scene card display
- `app/models.py` - SQLite-backed project model with status enum, JSON scenes, CRUD operations
- `app/routes/projects.py` - Project API routes with background scene planning pipeline
- `app/services/scene_planner.py` - Ollama scene decomposition with JSON validation and retry
- `app/main.py` - Added project routes and status page route
- `app/config.py` - Added ollama_model, ollama_timeout, database_path settings
- `tests/test_input.py` - 20 tests covering form, model, API, status page
- `tests/test_scene_planning.py` - 13 tests covering prompt building, style injection, mocked Ollama

## Decisions Made
- Used SQLite (not PostgreSQL) for project storage -- lightweight, no container dependency, sufficient for single-user local app
- Ollama called with format:"json" and stream:false for structured scene output
- Retry logic uses temperature 0.7 on first attempt, 0.0 on retries for deterministic recovery
- Style injection as post-processing step ensures SD prompts always contain art style regardless of LLM output
- Status page polls every 2 seconds (simple approach before SSE/WebSocket in Phase 2)

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] Created app directory structure and __init__.py files**
- **Found during:** Task 1 (web form creation)
- **Issue:** Plan 01 (infrastructure) not yet executed, so app/ directory structure didn't exist
- **Fix:** Created necessary directories (app/templates, app/routes, app/services, tests) and init files
- **Files modified:** app/__init__.py, app/routes/__init__.py, app/services/__init__.py, tests/__init__.py
- **Verification:** All imports resolve correctly
- **Committed in:** cbfe818 (Task 1 commit)

**2. [Rule 1 - Bug] Fixed httpx.Response mock in tests requiring request object**
- **Found during:** Task 3 (scene planning tests)
- **Issue:** httpx.Response.raise_for_status() requires a request object attached to the response
- **Fix:** Created _mock_response helper that attaches a fake request to all test responses
- **Files modified:** tests/test_scene_planning.py
- **Verification:** All 13 scene planning tests pass
- **Committed in:** b40390d (Task 3 commit)

---

**Total deviations:** 2 auto-fixed (1 blocking, 1 bug)
**Impact on plan:** Both fixes necessary for execution. No scope creep.

## Issues Encountered
None beyond the auto-fixed deviations above.

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- Scene planning output (JSON with sd_prompt per scene) is ready for Plan 01-03 image generation
- Project model supports status tracking through remaining pipeline stages (generating, animating, compiling)
- Workspace directory structure (workspace/{id}/scenes/) established for downstream file storage

---
*Phase: 01-foundation-core-pipeline*
*Completed: 2026-03-06*
