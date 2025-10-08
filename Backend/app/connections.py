from __future__ import annotations

import asyncio
import json
import os
from typing import Any, Awaitable, Callable, Optional


class RedisBus:
    def __init__(self, client=None) -> None:
        self._client = client

    @property
    def connected(self) -> bool:
        return self._client is not None

    async def publish(self, channel: str, message: dict) -> None:
        if not self.connected:
            return
        try:
            await self._client.publish(channel, json.dumps(message))
        except Exception:
            pass

    async def subscribe_and_forward(self, channels: list[str], forward: Callable[[dict], Awaitable[None]]):
        if not self.connected:
            return
        try:
            pubsub = self._client.pubsub()
            await pubsub.subscribe(*channels)
            while True:
                try:
                    msg = await pubsub.get_message(ignore_subscribe_messages=True, timeout=1.0)
                    if msg and msg.get("type") == "message":
                        data = msg.get("data")
                        try:
                            payload = json.loads(data)
                            await forward(payload)
                        except Exception:
                            pass
                except Exception:
                    await asyncio.sleep(1)
        except Exception:
            return


async def init_redis_bus() -> RedisBus:
    url = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    try:
        from redis import asyncio as aioredis
        client = aioredis.from_url(url, encoding="utf-8", decode_responses=True)
        await client.ping()
        return RedisBus(client)
    except Exception:
        return RedisBus(None)


class MongoStore:
    def __init__(self, client=None, db=None) -> None:
        self._client = client
        self._db = db

    @property
    def connected(self) -> bool:
        return self._db is not None

    @property
    def db(self):
        return self._db


async def init_mongo_store() -> MongoStore:
    url = os.getenv("MONGO_URL", "mongodb://localhost:27017")
    db_name = os.getenv("MONGO_DB", "dhara")
    try:
        from motor.motor_asyncio import AsyncIOMotorClient
        client = AsyncIOMotorClient(url)
        # ping
        await client.server_info()
        db = client[db_name]
        return MongoStore(client, db)
    except Exception:
        return MongoStore(None, None)

