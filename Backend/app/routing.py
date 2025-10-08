from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from .models import Facility, RouteCalculateRequest, RouteResponse


Coord = Tuple[float, float]  # [lon, lat]


def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance in meters."""
    from math import radians, sin, cos, asin, sqrt

    R = 6371000.0
    dlat = radians(lat2 - lat1)
    dlon = radians(lon2 - lon1)
    a = sin(dlat / 2) ** 2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlon / 2) ** 2
    c = 2 * asin(sqrt(a))
    return R * c


def line_interpolate(start: Coord, end: Coord, segments: int = 20) -> List[Coord]:
    """Interpolate straight line segments between two lon/lat points."""
    x1, y1 = start
    x2, y2 = end
    if segments < 2:
        return [start, end]
    pts: List[Coord] = []
    for i in range(segments + 1):
        t = i / segments
        x = x1 + (x2 - x1) * t
        y = y1 + (y2 - y1) * t
        pts.append((x, y))
    return pts


def path_length_m(path: List[Coord]) -> float:
    total = 0.0
    for i in range(len(path) - 1):
        a = path[i]
        b = path[i + 1]
        total += haversine_m(a[1], a[0], b[1], b[0])
    return total


def nearest_distance_to_path_m(point: Coord, path: List[Coord]) -> float:
    # naive: min of point-to-vertex distances
    px, py = point
    best = float("inf")
    for vx, vy in path:
        d = haversine_m(py, px, vy, vx)
        if d < best:
            best = d
    return best


@dataclass
class FacilityDef:
    id: str
    type: str
    location: Coord
    accessible: bool = True


SAMPLE_FACILITIES: List[FacilityDef] = [
    FacilityDef("w1", "water", (75.7851, 23.1772), True),
    FacilityDef("w2", "water", (75.7863, 23.1790), True),
    FacilityDef("m1", "medical", (75.7840, 23.1770), True),
    FacilityDef("m2", "medical", (75.7880, 23.1820), True),
]


class SimpleRouter:
    """
    Phase 2 MVP router:
    - Returns a straight-line interpolated path between start and end
    - Computes distance and ETA (walk vs emergency vehicle speeds)
    - Finds nearby sample facilities along the route
    - Simple in-memory TTL cache (60s)
    """

    def __init__(self, zone_manager=None) -> None:
        self._cache: Dict[str, Tuple[float, RouteResponse]] = {}
        self.zone_manager = zone_manager

    def _cache_key(self, start: Coord, end: Coord, rtype: str) -> str:
        return f"{rtype}:{start[0]:.6f},{start[1]:.6f}->{end[0]:.6f},{end[1]:.6f}"

    def _cache_get(self, key: str) -> Optional[RouteResponse]:
        now = time.time()
        if key in self._cache:
            ts, val = self._cache[key]
            if now - ts < 60.0:
                return val
            else:
                self._cache.pop(key, None)
        return None

    def _cache_set(self, key: str, resp: RouteResponse) -> None:
        self._cache[key] = (time.time(), resp)

    def _eta_minutes(self, meters: float, rtype: str) -> float:
        if rtype == "emergency":
            speed_mps = 25_000 / 3600  # 25 km/h
        elif rtype in ("vip",):
            speed_mps = 18_000 / 3600  # 18 km/h
        else:
            speed_mps = 4_500 / 3600   # walking 4.5 km/h
        return round(meters / speed_mps / 60.0, 1)

    def _nearby_facilities(self, path: List[Coord], radius_m: float = 200.0) -> List[Facility]:
        out: List[Facility] = []
        for f in SAMPLE_FACILITIES:
            d = nearest_distance_to_path_m(f.location, path)
            if d <= radius_m:
                out.append(Facility(type=f.type, location=f.location, distance_from_route=round(d, 1)))
        return out

    def calculate(self, req: RouteCalculateRequest) -> RouteResponse:
        start: Coord = tuple(req.start)  # type: ignore
        end: Coord = tuple(req.end)      # type: ignore
        rtype = req.type

        key = self._cache_key(start, end, rtype)
        cached = self._cache_get(key)
        if cached:
            return cached

        # straight line with 30 segments for smoother display
        waypoints = line_interpolate(start, end, segments=30)
        dist = path_length_m(waypoints)
        eta = self._eta_minutes(dist, rtype)

        facilities = self._nearby_facilities(waypoints)
        zone_alerts: List[str] = []
        if self.zone_manager is not None:
            # waypoints are List[Tuple[lon,lat]]; convert to list of lists for ZoneManager helper
            zone_alerts = self.zone_manager.get_zone_alerts_for_path([[x, y] for (x, y) in waypoints])

        route_id = f"{rtype}_{int(time.time())}"
        resp = RouteResponse(
            route_id=route_id,
            type=rtype,
            waypoints=waypoints,
            distance_m=round(dist, 1),
            estimated_time_min=eta,
            difficulty_level=("easy" if rtype in ("accessible", "vip") else "moderate"),
            facilities=facilities,
            zone_alerts=zone_alerts,
        )

        self._cache_set(key, resp)
        return resp
