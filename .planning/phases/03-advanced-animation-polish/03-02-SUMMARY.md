---
phase: 03-advanced-animation-polish
plan: 02
subsystem: rag-youtube-mcp
tags: [rag, fts5, youtube, thumbnail, mcp, n8n, knowledge-base]
dependency_graph:
  requires: [03-01]
  provides: [rag-service, youtube-service, mcp-config]
  affects: [scene_planner, pipeline, routes, models]
tech_stack:
  added: [sqlite-fts5, pillow-thumbnail, google-api-client-stub]
  patterns: [rag-context-injection, fts5-or-queries, resumable-upload, lazy-import]
key_files:
  created:
    - app/services/rag.py
    - app/services/youtube.py
    - tests/test_rag.py
    - tests/test_youtube.py
    - n8n_workflows/mcp_server_config.md
  modified:
    - app/services/scene_planner.py
    - app/services/pipeline.py
    - app/routes/projects.py
    - app/models.py
    - app/config.py
decisions:
  - SQLite FTS5 for knowledge base (vectorless, no external dependencies)
  - OR-based FTS5 queries for better recall on short story text
  - Lazy import for Google API client (optional dependency)
  - YouTube upload off by default (requires OAuth setup)
  - MediaFileUpload stub class for environments without google-api-python-client
metrics:
  duration: 360s
  completed: "2026-03-12T11:59:58Z"
  tasks_completed: 2
  tasks_total: 2
  tests_passed: 11
  tests_total: 11
  files_created: 5
  files_modified: 5
---

# Phase 3 Plan 2: RAG Knowledge Base, YouTube Publishing, and n8n MCP Summary

SQLite FTS5 cultural knowledge base with BM25 ranking, integrated into scene planner for context-enriched Ollama prompts. YouTube thumbnail generation (1280x720 JPEG with dark overlay and Hindi title) and upload service with OAuth 2.0 resumable protocol. n8n MCP Server Trigger configuration documented for AI agent tool access.

## Task Results

### Task 1: RAG knowledge base service with FTS5 and pipeline integration
**Commit:** `17650ed`
**Status:** Complete

- Created `app/services/rag.py` with `init_rag_db`, `search_cultural_context`, `add_knowledge`, `store_generated_scene`
- FTS5 virtual table `cultural_knowledge(category, title, content, tags)` with BM25 ranking
- Integrated RAG context injection into `scene_planner.py` `plan_scenes()` -- extracts keywords with OR logic for partial FTS5 matching
- Pipeline initializes RAG DB at start (idempotent) and stores all generated scenes after compilation
- Config settings: `rag_db_path`, `rag_enabled` (default True)
- 6 tests: CRUD, empty results, ranking, scene storage, context injection, knowledge growth cycle

### Task 2: YouTube upload, thumbnail generation, and n8n MCP configuration
**Commit:** `ba80deb`
**Status:** Complete

- Created `app/services/youtube.py` with `generate_thumbnail`, `get_youtube_service`, `upload_video`, `set_thumbnail`
- Thumbnail: opens image, resizes 1280x720, applies RGBA dark overlay (0,0,0,128), draws centered title with NotoSansDevanagari or fallback font
- Upload: resumable MediaFileUpload protocol, returns video ID
- Lazy imports for Google API client (graceful when not installed)
- Pipeline optionally uploads to YouTube after compilation when `youtube_upload=True` and `youtube_enabled=True`
- `ProjectCreate` model accepts `youtube_upload: Optional[bool]`
- n8n MCP Server Trigger config documented: `generate_video` and `get_project_status` tools
- 5 tests: thumbnail creation/dimensions, text overlay verification, upload API mock, set_thumbnail mock, video ID return

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] FTS5 query matching failed for multi-word Hindi text**
- **Found during:** Task 1, test_context_injection
- **Issue:** FTS5 default AND logic meant "Diwali ki kahani" returned no results because "ki" and "kahani" had no matches
- **Fix:** Changed key_terms extraction to split words (len > 2) and join with OR for partial matching
- **Files modified:** app/services/scene_planner.py
- **Commit:** 17650ed

**2. [Rule 2 - Missing Critical] Google API lazy import for portability**
- **Found during:** Task 2, youtube.py creation
- **Issue:** google-api-python-client is an optional dependency not required for core pipeline operation
- **Fix:** Added lazy import with GOOGLE_API_AVAILABLE flag and MediaFileUpload stub class
- **Files modified:** app/services/youtube.py
- **Commit:** ba80deb

## Verification Results

```
tests/test_rag.py::test_fts5_crud PASSED
tests/test_rag.py::test_search_empty_results PASSED
tests/test_rag.py::test_search_ranking PASSED
tests/test_rag.py::test_store_generated_scene PASSED
tests/test_rag.py::test_context_injection PASSED
tests/test_rag.py::test_knowledge_growth PASSED
tests/test_youtube.py::test_generate_thumbnail_creates_jpeg PASSED
tests/test_youtube.py::test_thumbnail_has_text PASSED
tests/test_youtube.py::test_upload_video_calls_api PASSED
tests/test_youtube.py::test_set_thumbnail_calls_api PASSED
tests/test_youtube.py::test_upload_returns_video_id PASSED
11 passed in 4.95s
```

## Key Integration Points

| From | To | Via | Pattern |
|------|-----|-----|---------|
| scene_planner.py | rag.py | RAG context injection before Ollama call | search_cultural_context with OR queries |
| pipeline.py | rag.py | Store generated scenes after compilation | store_generated_scene for knowledge growth |
| pipeline.py | youtube.py | Optional YouTube upload after video done | generate_thumbnail + upload_video + set_thumbnail |
| routes/projects.py | pipeline.py | youtube_upload flag pass-through | ProjectCreate.youtube_upload -> run_pipeline |

## Self-Check: PASSED

- [x] app/services/rag.py - FOUND
- [x] app/services/youtube.py - FOUND
- [x] tests/test_rag.py - FOUND
- [x] tests/test_youtube.py - FOUND
- [x] n8n_workflows/mcp_server_config.md - FOUND
- [x] Commit 17650ed - FOUND
- [x] Commit ba80deb - FOUND
- [x] All 11 tests pass
