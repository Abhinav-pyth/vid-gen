---
phase: 2
slug: audio-sync-interactive-ui
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-03-10
---

# Phase 2 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 7.x + pytest-asyncio |
| **Config file** | none — Wave 0 installs |
| **Quick run command** | `pytest tests/ -x -q` |
| **Full suite command** | `pytest tests/ -v` |
| **Estimated runtime** | ~15 seconds |

---

## Sampling Rate

- **After every task commit:** Run `pytest tests/ -x -q`
- **After every plan wave:** Run `pytest tests/ -v`
- **Before `/gsd:verify-work`:** Full suite must be green
- **Max feedback latency:** 15 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|-----------|-------------------|-------------|--------|
| 02-01-01 | 01 | 1 | AUDIO-01 | unit | `pytest tests/test_tts.py -x` | ❌ W0 | ⬜ pending |
| 02-01-02 | 01 | 1 | AUDIO-02 | integration | `pytest tests/test_audio_sync.py -x` | ❌ W0 | ⬜ pending |
| 02-01-03 | 01 | 1 | AUDIO-03 | unit | `pytest tests/test_audio_mixer.py -x` | ❌ W0 | ⬜ pending |
| 02-01-04 | 01 | 1 | AUDIO-04 | unit | `pytest tests/test_subtitles.py -x` | ❌ W0 | ⬜ pending |
| 02-01-05 | 01 | 1 | INPT-06 | unit | `pytest tests/test_music_upload.py -x` | ❌ W0 | ⬜ pending |
| 02-01-06 | 01 | 1 | ORCH-02 | integration | `pytest tests/test_pipeline_v2.py -x` | ❌ W0 | ⬜ pending |
| 02-02-01 | 02 | 2 | INPT-04 | integration | `pytest tests/test_scene_edit.py -x` | ❌ W0 | ⬜ pending |
| 02-02-02 | 02 | 2 | SCEN-04 | unit | `pytest tests/test_scene_edit.py -x` | ❌ W0 | ⬜ pending |
| 02-02-03 | 02 | 2 | INPT-05 | integration | `pytest tests/test_progress.py -x` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/test_tts.py` — stubs for AUDIO-01 (mock kokoro-onnx, verify WAV output)
- [ ] `tests/test_audio_sync.py` — stubs for AUDIO-02 (duration matching)
- [ ] `tests/test_audio_mixer.py` — stubs for AUDIO-03 (ducking logic)
- [ ] `tests/test_subtitles.py` — stubs for AUDIO-04 (ASS file generation)
- [ ] `tests/test_music_upload.py` — stubs for INPT-06 (upload and selection)
- [ ] `tests/test_scene_edit.py` — stubs for INPT-04, SCEN-04 (edit and regenerate)
- [ ] `tests/test_progress.py` — stubs for INPT-05 (SSE event streaming)
- [ ] `tests/test_pipeline_v2.py` — stubs for ORCH-02 (extended pipeline)

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Devanagari subtitle visual correctness | AUDIO-04 | Requires visual inspection of rendered video | Play output video, verify Hindi text renders correctly without broken ligatures |
| Hindi TTS audio quality | AUDIO-01 | Subjective quality assessment | Listen to generated narration for naturalness and pronunciation |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 15s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
