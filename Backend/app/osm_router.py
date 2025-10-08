from __future__ import annotations

import os
import time
from typing import List, Optional, Tuple

from .models import RouteCalculateRequest, RouteResponse, Facility

Coord = Tuple[float, float]  # [lon, lat]


class OSMRouter:
    """
    Optional OSM-backed routing using osmnx/networkx.
    - Lazily loads Ujjain graph on first use (or from .graphml cache)
    - Calculates shortest path by length
    - Falls back to straight-line if graph not ready or errors occur
    """

    def __init__(self, facilities: Optional[List[Facility]] = None) -> None:
        self._available = False
        self._ox = None
        self._nx = None
        self._graph = None
        self._graph_cached = False
        self.facilities = facilities or []

        try:
            import osmnx as ox  # type: ignore
            import networkx as nx  # type: ignore
            self._ox = ox
            self._nx = nx
            self._available = True
        except Exception:
            self._available = False

    @property
    def available(self) -> bool:
        return bool(self._available)

    def _ensure_graph(self) -> bool:
        if not self.available:
            return False
        if self._graph is not None:
            return True
        ox = self._ox
        try:
            cache_path = os.path.join(os.getcwd(), "Backend", "data", "ujjain_network.graphml")
            if os.path.exists(cache_path):
                self._graph = ox.load_graphml(cache_path)
                self._graph_cached = True
                return True
            # lazy fetch (may take time); keep bounds modest if desired
            self._graph = ox.graph_from_place("Ujjain, Madhya Pradesh, India", network_type="walk")
            # Save cache
            os.makedirs(os.path.dirname(cache_path), exist_ok=True)
            ox.save_graphml(self._graph, cache_path)
            self._graph_cached = True
            return True
        except Exception:
            self._graph = None
            return False

    def _route_waypoints(self, start: Coord, end: Coord, rtype: str = "pilgrim") -> Optional[List[Coord]]:
        if not self._ensure_graph():
            return None
        ox = self._ox
        nx = self._nx
        G = self._graph
        try:
            start_node = ox.nearest_nodes(G, start[0], start[1])
            end_node = ox.nearest_nodes(G, end[0], end[1])
            # Build temporary weights based on route type
            for u, v, k, data in G.edges(keys=True, data=True):
                length = float(data.get("length", 1.0))
                hwy = data.get("highway")
                hwy = hwy[0] if isinstance(hwy, list) and hwy else hwy
                weight = length
                if rtype == "accessible":
                    # penalize steps and tiny paths; prefer primary/secondary
                    if hwy in ("steps",):
                        weight *= 1000.0
                    elif hwy in ("path",):
                        weight *= 5.0
                    elif hwy in ("primary","secondary","tertiary"):
                        weight *= 0.8
                elif rtype == "vip":
                    # prefer major roads, avoid pedestrian-only
                    if hwy in ("primary","secondary","trunk"):
                        weight *= 0.6
                    elif hwy in ("residential","service"):
                        weight *= 1.4
                    elif hwy in ("footway","path","steps"):
                        weight *= 10.0
                elif rtype == "emergency":
                    # prefer driveable, penalize narrow/pedestrian
                    if hwy in ("primary","secondary","tertiary","trunk"):
                        weight *= 0.5
                    elif hwy in ("residential"):
                        weight *= 1.2
                    elif hwy in ("footway","path","steps"):
                        weight *= 20.0
                data["__temp_weight__"] = weight

            path = nx.shortest_path(G, start_node, end_node, weight="__temp_weight__")
            pts: List[Coord] = []
            for node in path:
                x = G.nodes[node]["x"]
                y = G.nodes[node]["y"]
                pts.append((x, y))
            return pts
        except Exception:
            return None

    @staticmethod
    def _haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        from math import radians, sin, cos, asin, sqrt
        R = 6371000.0
        dlat = radians(lat2 - lat1)
        dlon = radians(lon2 - lon1)
        a = sin(dlat / 2) ** 2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlon / 2) ** 2
        c = 2 * asin(sqrt(a))
        return R * c

    def _path_length_m(self, path: List[Coord]) -> float:
        total = 0.0
        for i in range(len(path) - 1):
            a = path[i]
            b = path[i + 1]
            total += self._haversine_m(a[1], a[0], b[1], b[0])
        return total

    def _eta_minutes(self, meters: float, rtype: str) -> float:
        if rtype == "emergency":
            speed_mps = 25_000 / 3600
        elif rtype in ("vip",):
            speed_mps = 18_000 / 3600
        else:
            speed_mps = 4_500 / 3600
        return round(meters / speed_mps / 60.0, 1)

    def calculate(self, req: RouteCalculateRequest) -> Optional[RouteResponse]:
        if not self.available:
            return None
        start: Coord = tuple(req.start)  # type: ignore
        end: Coord = tuple(req.end)      # type: ignore
        waypoints = self._route_waypoints(start, end, req.type)
        if waypoints is None or len(waypoints) < 2:
            return None
        dist = self._path_length_m(waypoints)
        eta = self._eta_minutes(dist, req.type)
        rid = f"osm_{req.type}_{int(time.time())}"
        return RouteResponse(
            route_id=rid,
            type=req.type,
            waypoints=waypoints,
            distance_m=round(dist, 1),
            estimated_time_min=eta,
            difficulty_level=None,
            facilities=[],
            zone_alerts=[],
        )
