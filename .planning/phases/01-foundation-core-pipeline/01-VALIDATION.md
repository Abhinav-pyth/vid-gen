---
phase: 1
slug: foundation-core-pipeline
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-03-06
---

# Phase 1 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 7.x |
| **Config file** | none — Wave 0 installs |
| **Quick run command** | `pytest tests/ -x -q --timeout=30` |
| **Full suite command** | `pytest tests/ -v --timeout=120` |
| **Estimated runtime** | ~30 seconds |

---

## Sampling Rate

- **After every task commit:** Run `pytest tests/ -x -q --timeout=30`
- **After every plan wave:** Run `pytest tests/ -v --timeout=120`
- **Before `/gsd:verify-work`:** Full suite must be green
- **Max feedback latency:** 30 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|-----------|-------------------|-------------|--------|
| 1-01-01 | 01 | 1 | INFR-01..04 | integration | `pytest tests/test_health.py` | ❌ W0 | ⬜ pending |
| 1-02-01 | 02 | 1 | INPT-01..03 | integration | `pytest tests/test_input.py` | ❌ W0 | ⬜ pending |
| 1-02-02 | 02 | 1 | SCEN-01..03 | integration | `pytest tests/test_scene_planning.py` | ❌ W0 | ⬜ pending |
| 1-03-01 | 03 | 2 | IMAG-01, IMAG-04 | integration | `pytest tests/test_image_gen.py` | ❌ W0 | ⬜ pending |
| 1-03-02 | 03 | 2 | ANIM-01 | integration | `pytest tests/test_animation.py` | ❌ W0 | ⬜ pending |
| 1-03-03 | 03 | 2 | VIDO-01, VIDO-02 | integration | `pytest tests/test_video.py` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/conftest.py` — shared fixtures (mock services, sample Hindi text)
- [ ] `tests/test_health.py` — service health check stubs
- [ ] `tests/test_input.py` — input form submission stubs
- [ ] `tests/test_scene_planning.py` — Ollama scene planning stubs
- [ ] `tests/test_image_gen.py` — ComfyUI image generation stubs
- [ ] `tests/test_animation.py` — Ken Burns animation stubs
- [ ] `tests/test_video.py` — FFmpeg video compilation stubs
- [ ] `pip install pytest pytest-asyncio httpx` — test framework

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Hindi Devanagari renders correctly in web form | INPT-01 | Visual/Unicode rendering | Enter Hindi text in form, verify no mojibake |
| Generated images match story context | IMAG-04 | Subjective visual quality | Review generated images for cultural accuracy |
| Ken Burns animation looks smooth | ANIM-01 | Subjective visual quality | Play animation clips, verify no stuttering |
| Final MP4 plays in YouTube player | VIDO-02 | Platform compatibility | Upload test video to YouTube Studio as unlisted |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 30s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
