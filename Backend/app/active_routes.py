from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass
from typing import Dict, List, Tuple

from .models import RouteCalculateRequest, RouteResponse


Coord = Tuple[float, float]


@dataclass
class ActiveRoute:
    route_id: str
    start: Coord
    end: Coord
    type: str
    last: RouteResponse
    updated_at: float


class ActiveRouteManager:
    def __init__(self, calculate_fn, broadcaster) -> None:
        self._routes: Dict[str, ActiveRoute] = {}
        self._calculate = calculate_fn
        self._broadcast = broadcaster  # async fn(message: dict)
        self._task: asyncio.Task | None = None

    def add_or_update(self, resp: RouteResponse, start: Coord, end: Coord):
        is_new = resp.route_id not in self._routes
        self._routes[resp.route_id] = ActiveRoute(
            route_id=resp.route_id,
            start=start,
            end=end,
            type=resp.type,
            last=resp,
            updated_at=time.time(),
        )
        if is_new:
            # fire a creation update for frontend visibility
            try:
                # broadcaster is async; schedule without awaiting here
                asyncio.create_task(self._broadcast({
                    "type": "route_update",
                    "route_id": resp.route_id,
                    "data": resp.model_dump(),
                    "change_reason": "created",
                }))
            except Exception:
                pass

    def list_ids(self) -> List[str]:
        return list(self._routes.keys())

    async def start_loop(self):
        if self._task is None:
            self._task = asyncio.create_task(self._loop())

    async def _loop(self):
        while True:
            try:
                for rid, ar in list(self._routes.items()):
                    req = RouteCalculateRequest(start=ar.start, end=ar.end, type=ar.type)
                    new = self._calculate(req)
                    if new:
                        # compare significant changes: zone alerts or waypoint drift
                        changed = False
                        if (ar.last.zone_alerts or []) != (new.zone_alerts or []):
                            changed = True
                        else:
                            old_pts = ar.last.waypoints
                            new_pts = new.waypoints
                            if old_pts and new_pts:
                                # simple compare start/end changes in meters
                                from .routing import haversine_m as hv
                                d_start = hv(old_pts[0][1], old_pts[0][0], new_pts[0][1], new_pts[0][0])
                                d_end = hv(old_pts[-1][1], old_pts[-1][0], new_pts[-1][1], new_pts[-1][0])
                                if max(d_start, d_end) > 30.0:  # >30m drift
                                    changed = True
                        ar.last = new
                        ar.updated_at = time.time()
                        if changed:
                            await self._broadcast({
                                "type": "route_update",
                                "route_id": rid,
                                "data": new.model_dump(),
                                "change_reason": "recalc",
                            })
                await asyncio.sleep(10)
            except Exception:
                await asyncio.sleep(10)
