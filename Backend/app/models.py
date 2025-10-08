from __future__ import annotations

from typing import Dict, List, Literal, Optional, Tuple
from pydantic import BaseModel, Field


Coord = Tuple[float, float]  # [lon, lat]


ZoneCapacity = Dict[str, int]
ZoneStatus = Literal["safe", "moderate", "critical"]


class ZoneSummary(BaseModel):
    zone_id: str
    name: str
    status: ZoneStatus
    current_density: int
    percentage_full: float
    last_updated: str


class ZoneDetail(BaseModel):
    zone_id: str
    name: str
    capacity: ZoneCapacity
    current_density: int
    status: ZoneStatus
    percentage_full: float
    weather: Optional[Dict[str, float]] = None
    last_updated: str
    facilities: Optional[Dict[str, int]] = None
    cultural_significance: Optional[str] = None
    zone_type: Optional[str] = None
    geometry: Optional[Dict] = None


class ZoneHistoryPoint(BaseModel):
    timestamp: str
    crowd_density: int
    temperature: Optional[float] = None


class ZoneHistory(BaseModel):
    zone_id: str
    points: List[ZoneHistoryPoint]


class RoutePreferences(BaseModel):
    require_water_stops: Optional[bool] = True


class RouteCalculateRequest(BaseModel):
    start: Coord
    end: Coord
    type: Literal["pilgrim", "vip", "accessible", "emergency"]
    preferences: Optional[RoutePreferences] = None


class Facility(BaseModel):
    type: str
    location: Coord
    distance_from_route: Optional[float] = None


class RouteResponse(BaseModel):
    route_id: str
    type: str
    waypoints: List[Coord]
    distance_m: float
    estimated_time_min: float
    difficulty_level: Optional[str] = None
    facilities: Optional[List[Facility]] = None
    zone_alerts: Optional[List[str]] = None

