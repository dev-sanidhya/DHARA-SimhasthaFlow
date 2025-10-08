from __future__ import annotations

import asyncio
import json
from datetime import datetime, timezone
from typing import Dict

from fastapi import WebSocket


def _ts() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace('+00:00', 'Z')


class ConnectionManager:
    def __init__(self) -> None:
        self.active: Dict[str, WebSocket] = {}
        self.subscriptions: Dict[str, set[str]] = {}

    async def connect(self, websocket: WebSocket, client_id: str, subs: list[str] | None = None):
        await websocket.accept()
        self.active[client_id] = websocket
        self.subscriptions[client_id] = set(subs or ["all"])

    async def disconnect(self, client_id: str):
        self.active.pop(client_id, None)
        self.subscriptions.pop(client_id, None)

    async def broadcast(self, message: dict, message_type: str = "all") -> int:
        if not self.active:
            return 0
        # add metadata without mutating caller
        payload = dict(message)
        payload.setdefault("timestamp", _ts())
        sent = 0
        dead = []
        for cid, ws in self.active.items():
            subs = self.subscriptions.get(cid, {"all"})
            if message_type not in subs and "all" not in subs:
                continue
            try:
                await ws.send_text(json.dumps(payload))
                sent += 1
            except Exception:
                dead.append(cid)
        for cid in dead:
            await self.disconnect(cid)
        return sent

