"""SSE streaming endpoint for project progress."""

import asyncio
import json
import logging

from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from app.services.progress import broadcaster

logger = logging.getLogger(__name__)

router = APIRouter()


async def _event_generator(project_id: str):
    """Yield SSE-formatted events from broadcaster queue."""
    queue = broadcaster.subscribe(project_id)
    try:
        while True:
            try:
                event = await asyncio.wait_for(queue.get(), timeout=30.0)
            except asyncio.TimeoutError:
                # Send keepalive comment
                yield ": keepalive\n\n"
                continue

            yield f"data: {json.dumps(event)}\n\n"

            status = event.get("status", "")
            if status in ("completed", "failed"):
                break
    except asyncio.CancelledError:
        pass
    finally:
        broadcaster.unsubscribe(project_id, queue)


@router.get("/projects/{project_id}/progress")
async def stream_progress(project_id: str):
    """Stream SSE progress events for a project."""
    return StreamingResponse(
        _event_generator(project_id),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        },
    )
