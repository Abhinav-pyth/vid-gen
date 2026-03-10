---
phase: 3
slug: advanced-animation-polish
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-03-10
---

# Phase 3 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9.x + pytest-asyncio |
| **Config file** | none — uses defaults |
| **Quick run command** | `pytest tests/ -x --timeout=30` |
| **Full suite command** | `pytest tests/ -v` |
| **Estimated runtime** | ~20 seconds |

---

## Sampling Rate

- **After every task commit:** Run `pytest tests/ -x --timeout=30`
- **After every plan wave:** Run `pytest tests/ -v`
- **Before `/gsd:verify-work`:** Full suite must be green
- **Max feedback latency:** 20 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|-----------|-------------------|-------------|--------|
| 03-01-T1 | 01 | 1 | ANIM-02, ANIM-03 | unit | `pytest tests/test_wan22.py -x` | W0 | pending |
| 03-01-T2 | 01 | 1 | IMAG-02, IMAG-03 | unit | `pytest tests/test_character.py -x` | W0 | pending |
| 03-02-T1 | 02 | 2 | RAG-01, RAG-02, RAG-03 | unit | `pytest tests/test_rag.py -x` | W0 | pending |
| 03-02-T2 | 02 | 2 | VIDO-03, VIDO-04 | unit | `pytest tests/test_youtube.py -x` | W0 | pending |
| 03-02-T3 | 02 | 2 | ORCH-03 | smoke | Manual — verify n8n MCP Trigger | n/a | pending |

*Status: pending / green / red / flaky*

---

## Wave 0 Requirements

- [ ] `tests/test_wan22.py` — stubs for ANIM-02, ANIM-03 (WAN 2.2 workflow, quality toggle)
- [ ] `tests/test_character.py` — stubs for IMAG-02, IMAG-03 (IP-Adapter, character sheet)
- [ ] `tests/test_rag.py` — stubs for RAG-01, RAG-02, RAG-03 (FTS5 CRUD, context injection, knowledge growth)
- [ ] `tests/test_youtube.py` — stubs for VIDO-03, VIDO-04 (upload, thumbnail)
- [ ] `tests/test_pipeline_v3.py` — stubs for ANIM-03 (pipeline quality branching)

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| WAN 2.2 video quality | ANIM-02 | Requires visual inspection of AI-generated motion | Play output clip, verify smooth motion without artifacts |
| Character visual consistency | IMAG-02 | Subjective visual comparison | Compare character across 3+ scenes, verify face/outfit similarity |
| n8n MCP Trigger node | ORCH-03 | Requires running n8n instance | Open n8n UI, verify MCP Server Trigger node is configured |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 20s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
