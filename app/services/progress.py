"""SSE progress broadcasting for pipeline stages."""

import asyncio
import logging
from typing import Optional

logger = logging.getLogger(__name__)


class ProgressBroadcaster:
    """Fan-out event broadcaster for project progress updates."""

    def __init__(self):
        self._subscribers: dict[str, list[asyncio.Queue]] = {}

    def subscribe(self, project_id: str) -> asyncio.Queue:
        """Create and return a new queue for receiving events."""
        queue: asyncio.Queue = asyncio.Queue()
        self._subscribers.setdefault(project_id, []).append(queue)
        return queue

    def unsubscribe(self, project_id: str, queue: asyncio.Queue) -> None:
        """Remove a queue from subscribers."""
        subs = self._subscribers.get(project_id, [])
        if queue in subs:
            subs.remove(queue)

    def emit(self, project_id: str, event: dict) -> None:
        """Push event to all subscriber queues for a project."""
        for queue in self._subscribers.get(project_id, []):
            queue.put_nowait(event)


# Module-level singleton
broadcaster = ProgressBroadcaster()
