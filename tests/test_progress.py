"""Tests for SSE progress broadcaster and streaming endpoint."""

import asyncio
import json

import pytest
from httpx import ASGITransport, AsyncClient

from app.services.progress import ProgressBroadcaster, broadcaster


@pytest.mark.anyio
async def test_broadcaster_subscribe_returns_queue():
    b = ProgressBroadcaster()
    q = b.subscribe("proj1")
    assert isinstance(q, asyncio.Queue)
    b.unsubscribe("proj1", q)


@pytest.mark.anyio
async def test_broadcaster_emit_delivers_to_subscribers():
    b = ProgressBroadcaster()
    q1 = b.subscribe("proj1")
    q2 = b.subscribe("proj1")
    q_other = b.subscribe("proj2")

    b.emit("proj1", {"stage": "planning", "progress": 0})

    assert not q1.empty()
    assert not q2.empty()
    assert q_other.empty()

    event = await q1.get()
    assert event["stage"] == "planning"

    b.unsubscribe("proj1", q1)
    b.unsubscribe("proj1", q2)
    b.unsubscribe("proj2", q_other)


@pytest.mark.anyio
async def test_broadcaster_unsubscribe_removes_queue():
    b = ProgressBroadcaster()
    q = b.subscribe("proj1")
    b.unsubscribe("proj1", q)
    b.emit("proj1", {"stage": "done"})
    assert q.empty()


@pytest.mark.anyio
async def test_broadcaster_singleton_exists():
    assert isinstance(broadcaster, ProgressBroadcaster)


@pytest.mark.anyio
async def test_sse_endpoint_returns_event_stream():
    """SSE endpoint should return text/event-stream content type."""
    from app.main import app

    project_id = "sse-test-1"

    async def emit_after_delay():
        await asyncio.sleep(0.1)
        broadcaster.emit(project_id, {"stage": "completed", "status": "completed", "progress": 100})

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        task = asyncio.create_task(emit_after_delay())
        resp = await client.get(f"/api/projects/{project_id}/progress", timeout=5.0)
        await task
        assert resp.status_code == 200
        assert "text/event-stream" in resp.headers.get("content-type", "")


@pytest.mark.anyio
async def test_sse_stream_terminates_on_completed():
    """SSE stream should end when completed event is received."""
    from app.main import app

    project_id = "sse-test-2"

    # Pre-enqueue events -- but these go to queues that don't exist yet.
    # We need to subscribe first, then emit. Use a background task approach.
    async def emit_after_delay():
        await asyncio.sleep(0.1)
        broadcaster.emit(project_id, {"stage": "planning", "status": "planning", "progress": 10})
        broadcaster.emit(project_id, {"stage": "completed", "status": "completed", "progress": 100})

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        task = asyncio.create_task(emit_after_delay())
        resp = await client.get(f"/api/projects/{project_id}/progress", timeout=5.0)
        await task
        assert resp.status_code == 200
        lines = [l for l in resp.text.strip().split("\n") if l.startswith("data:")]
        assert len(lines) >= 1
        last = json.loads(lines[-1].replace("data: ", ""))
        assert last["status"] == "completed"
