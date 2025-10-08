from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

from .routing import haversine_m


Coord = Tuple[float, float]


@dataclass
class Volunteer:
    id: str
    location: Coord
    status: str  # 'free' | 'assigned'


class VolunteerService:
    def __init__(self, mongo_store) -> None:
        self.mongo = mongo_store
        self.col = self.mongo.db["volunteers"] if self.mongo and self.mongo.connected else None

    async def ensure_indexes(self):
        if not self.col:
            return
        try:
            await self.col.create_index("status")
        except Exception:
            pass

    async def seed(self, volunteers: List[Volunteer]):
        if not self.col:
            return {"ok": False, "error": "no_db"}
        docs = [
            {
                "_id": v.id,
                "location": list(v.location),
                "status": v.status,
            }
            for v in volunteers
        ]
        try:
            await self.col.delete_many({})
            if docs:
                await self.col.insert_many(docs)
            return {"ok": True, "count": len(docs)}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    async def reset(self):
        if not self.col:
            return {"ok": False, "error": "no_db"}
        try:
            await self.col.update_many({}, {"$set": {"status": "free"}})
            return {"ok": True}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    async def list_available(self) -> List[Dict[str, Any]]:
        if not self.col:
            return []
        try:
            cur = self.col.find({"status": "free"})
            return [
                {
                    "id": doc.get("_id"),
                    "location": doc.get("location"),
                    "status": doc.get("status"),
                }
                for doc in await cur.to_list(length=500)
            ]
        except Exception:
            return []

    async def assign_nearest(self, location: Coord, count: int = 3) -> Dict[str, Any]:
        if not self.col:
            return {"ok": False, "error": "no_db"}
        # fetch free volunteers
        vols = await self.list_available()
        if not vols:
            return {"ok": True, "assigned": []}
        # sort by distance
        def dist(v):
            loc = v.get("location") or [0, 0]
            return haversine_m(location[1], location[0], loc[1], loc[0])

        vols.sort(key=dist)
        chosen = vols[: max(0, count)]
        ids = [v.get("id") for v in chosen if v.get("id")]
        if not ids:
            return {"ok": True, "assigned": []}
        # update statuses
        try:
            await self.col.update_many({"_id": {"$in": ids}}, {"$set": {"status": "assigned"}})
        except Exception:
            pass
        return {"ok": True, "assigned": chosen}

