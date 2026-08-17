"""
progress.py

In-memory pub/sub for streaming analysis progress over WebSocket.
Each analysis_id has a message history buffer (so a client connecting
slightly late still gets prior messages) and a set of live subscribers.
"""

import asyncio
from typing import Any, Dict, List

from fastapi import WebSocket


class ProgressManager:
    def __init__(self) -> None:
        self._history: Dict[str, List[Dict[str, Any]]] = {}
        self._subscribers: Dict[str, List[WebSocket]] = {}
        self._lock = asyncio.Lock()

    async def push(self, analysis_id: str, stage: str, message: str, extra: Dict[str, Any] = None) -> None:
        payload = {"stage": stage, "message": message}
        if extra:
            payload.update(extra)
        async with self._lock:
            self._history.setdefault(analysis_id, []).append(payload)
            subscribers = list(self._subscribers.get(analysis_id, []))
        for ws in subscribers:
            try:
                await ws.send_json(payload)
            except Exception:
                pass

    async def connect(self, analysis_id: str, ws: WebSocket) -> None:
        await ws.accept()
        async with self._lock:
            self._subscribers.setdefault(analysis_id, []).append(ws)
            backlog = list(self._history.get(analysis_id, []))
        for payload in backlog:
            await ws.send_json(payload)

    async def disconnect(self, analysis_id: str, ws: WebSocket) -> None:
        async with self._lock:
            subs = self._subscribers.get(analysis_id, [])
            if ws in subs:
                subs.remove(ws)

    def clear(self, analysis_id: str) -> None:
        self._history.pop(analysis_id, None)
        self._subscribers.pop(analysis_id, None)


manager = ProgressManager()
