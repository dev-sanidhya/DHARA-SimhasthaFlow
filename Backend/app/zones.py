from __future__ import annotations

import asyncio
import math
import random
from datetime import datetime, timezone
from typing import Any, Dict, List

from .models import ZoneDetail, ZoneSummary


def _utcnow_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace('+00:00', 'Z')


class ZoneManager:
    """
    Minimal in-memory zone manager with simulated densities.
    Phase 1: no external DB/Redis; focuses on periodic updates.
    """

    def _generate_zone_geometry(self, center: List[float], radius_m: float) -> Dict:
        """Generate a circular polygon geometry from center point and radius."""
        import math
        lon, lat = center
        # Approximate degrees per meter at this latitude
        meters_per_deg_lat = 111320.0
        meters_per_deg_lon = 111320.0 * math.cos(math.radians(lat))
        
        # Create a circle with 16 points
        coordinates = []
        num_points = 16
        for i in range(num_points + 1):  # +1 to close the polygon
            angle = 2 * math.pi * i / num_points
            dx = radius_m * math.cos(angle) / meters_per_deg_lon
            dy = radius_m * math.sin(angle) / meters_per_deg_lat
            coordinates.append([lon + dx, lat + dy])
        
        return {
            "type": "Polygon",
            "coordinates": [coordinates]
        }

    def __init__(self, weather_service=None) -> None:
        # Demo zone definitions (lon, lat centers) with simple capacities
        self._zones_meta: Dict[str, Dict[str, Any]] = {
            "mahakal_temple": {
                "name": "Mahakaleshwar Temple",
                "center": [75.7849, 23.1765],
                "capacity": {"safe": 20000, "moderate": 35000, "critical": 50000},
                "radius_m": 500,
                "type": "temple_complex",
                "facilities": {
                    "water_points": 12,
                    "medical_posts": 3,
                    "toilets": 18,
                    "security_posts": 6,
                    "rest_areas": 8,
                    "food_stalls": 15,
                },
                "cultural_significance": "Main Jyotirlinga shrine, highest religious importance",
            },
            "ramghat_main": {
                "name": "Ramghat Main Area",
                "center": [75.7889, 23.1815],
                "capacity": {"safe": 15000, "moderate": 25000, "critical": 40000},
                "radius_m": 800,
                "type": "bathing_ghat",
                "facilities": {
                    "water_points": 10,
                    "medical_posts": 2,
                    "toilets": 14,
                    "security_posts": 4,
                    "rest_areas": 6,
                    "changing_rooms": 20,
                },
                "cultural_significance": "Sacred bathing ghat on Shipra river",
            },
            "harsiddhi_temple": {
                "name": "Harsiddhi Temple",
                "center": [75.7726, 23.1947],
                "capacity": {"safe": 8000, "moderate": 15000, "critical": 25000},
                "radius_m": 300,
                "type": "temple",
                "facilities": {
                    "water_points": 6,
                    "medical_posts": 1,
                    "toilets": 8,
                    "security_posts": 3,
                    "rest_areas": 4,
                    "food_stalls": 8,
                },
                "cultural_significance": "Shakti Peetha, important goddess temple",
            },
            "kal_bhairav": {
                "name": "Kal Bhairav",
                "center": [75.7858, 23.1889],
                "capacity": {"safe": 5000, "moderate": 10000, "critical": 18000},
                "radius_m": 250,
                "type": "temple",
                "facilities": {
                    "water_points": 4,
                    "medical_posts": 1,
                    "toilets": 6,
                    "security_posts": 2,
                    "rest_areas": 3,
                    "food_stalls": 5,
                },
                "cultural_significance": "Guardian deity of Ujjain",
            },
            "shipra_river_north": {
                "name": "Shipra River North",
                "center": [75.7901, 23.1832],
                "capacity": {"safe": 25000, "moderate": 40000, "critical": 60000},
                "radius_m": 1000,
                "type": "river_area",
                "facilities": {
                    "water_points": 15,
                    "medical_posts": 4,
                    "toilets": 20,
                    "security_posts": 8,
                    "rest_areas": 10,
                    "changing_rooms": 30,
                },
                "cultural_significance": "Sacred river, main bathing area during Simhastha",
            },
        }

        # Internal state updated by simulation
        self._state: Dict[str, Dict[str, Any]] = {
            zone_id: {
                "current_density": 0,
                "status": "safe",
                "percentage_full": 0.0,
                "last_updated": _utcnow_iso(),
            }
            for zone_id in self._zones_meta.keys()
        }
        self._weather = weather_service

    def get_zone_center(self, zone_id: str) -> List[float]:
        meta = self._zones_meta.get(zone_id) or {}
        return list(meta.get("center", [0.0, 0.0]))

    def list_zone_summaries(self) -> List[ZoneSummary]:
        out: List[ZoneSummary] = []
        for zone_id, meta in self._zones_meta.items():
            state = self._state[zone_id]
            out.append(
                ZoneSummary(
                    zone_id=zone_id,
                    name=meta["name"],
                    status=state["status"],
                    current_density=state["current_density"],
                    percentage_full=state["percentage_full"],
                    last_updated=state["last_updated"],
                )
            )
        return out

    def get_zone_detail(self, zone_id: str) -> ZoneDetail:
        meta = self._zones_meta[zone_id]
        state = self._state[zone_id]
        # Get real weather if available
        weather = {"temperature": round(random.uniform(30, 44), 1), "humidity": random.randint(35, 75)}
        if self._weather:
            try:
                import asyncio
                loop = asyncio.get_event_loop()
                if loop.is_running():
                    # Can't await in sync context, use cached
                    pass
                else:
                    w = loop.run_until_complete(self._weather.get_current())
                    if w:
                        weather = w
            except:
                pass
        
        return ZoneDetail(
            zone_id=zone_id,
            name=meta["name"],
            capacity=meta["capacity"],
            current_density=state["current_density"],
            status=state["status"],
            percentage_full=state["percentage_full"],
            weather=weather,
            last_updated=state["last_updated"],
            facilities=meta.get("facilities", {}),
            cultural_significance=meta.get("cultural_significance", ""),
            zone_type=meta.get("type", "general"),
            geometry=self._generate_zone_geometry(meta["center"], meta["radius_m"]),
        )

    async def simulate_once(self) -> Dict[str, Dict[str, Any]]:
        # Simple day-cycle + zone-type factor + randomness
        hour = datetime.now(timezone.utc).hour
        # real weather if available
        weather_data = None
        if self._weather is not None:
            try:
                weather_data = await self._weather.get_current()
            except Exception:
                weather_data = None
        temp_c = (weather_data or {}).get("temperature", None)
        humidity = (weather_data or {}).get("humidity", None)
        for zone_id, meta in self._zones_meta.items():
            cap = meta["capacity"]
            base = {
                "mahakal_temple": 15000,
                "ramghat_main": 12000,
                "harsiddhi_temple": 5000,
                "kal_bhairav": 3000,
                "shipra_river_north": 14000,
            }.get(zone_id, 2000)

            # time-based multiplier (temples peak 4–8 and 18–22; ghats early morning)
            if zone_id in ("mahakal_temple", "harsiddhi_temple", "kal_bhairav"):
                if 4 <= hour <= 8:
                    time_mult = 1.8
                elif 18 <= hour <= 22:
                    time_mult = 1.6
                elif 9 <= hour <= 17:
                    time_mult = 1.2
                else:
                    time_mult = 0.5
            elif zone_id in ("ramghat_main", "shipra_river_north"):
                if 4 <= hour <= 10:
                    time_mult = 2.0
                elif 16 <= hour <= 19:
                    time_mult = 1.3
                else:
                    time_mult = 0.7
            else:
                time_mult = 1.0

            # periodic wave to look dynamic
            t = datetime.now(timezone.utc).timestamp()
            wave = 1.0 + 0.2 * math.sin(t / 120.0)
            noise = random.uniform(0.85, 1.15)

            # weather multiplier
            weather_mult = 1.0
            if isinstance(temp_c, (int, float)):
                if temp_c > 45:
                    weather_mult *= 0.6
                elif temp_c > 40:
                    weather_mult *= 0.8

            density = int(base * time_mult * wave * noise * weather_mult)
            # clamp to at most 110% of critical for realism
            density = min(density, int(cap["critical"] * 1.1))

            if density < cap["safe"]:
                status = "safe"
            elif density < cap["moderate"]:
                status = "moderate"
            else:
                status = "critical"

            self._state[zone_id].update(
                {
                    "current_density": density,
                    "status": status,
                    "percentage_full": round(density / cap["critical"] * 100.0, 1),
                    "last_updated": _utcnow_iso(),
                }
            )

        return self._state

    async def run_loop(self, on_update):
        """Runs forever; calls on_update(zone_id, message_dict) every 2s for each zone."""
        while True:
            try:
                await self.simulate_once()
                for zone_id in self._zones_meta.keys():
                    state = self._state[zone_id]
                    msg = {
                        "type": "zone_update",
                        "zone_id": zone_id,
                        "data": {
                            "current_density": state["current_density"],
                            "status": state["status"],
                            "percentage_full": state["percentage_full"],
                            "timestamp": state["last_updated"],
                        },
                    }
                    await on_update(zone_id, msg)
            except Exception:
                # swallow exceptions to keep loop alive; real impl would log
                pass
            await asyncio.sleep(2)

    # --- Routing proximity helpers ---
    @staticmethod
    def _haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        from math import radians, sin, cos, asin, sqrt
        R = 6371000.0
        dlat = radians(lat2 - lat1)
        dlon = radians(lon2 - lon1)
        a = sin(dlat / 2) ** 2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlon / 2) ** 2
        c = 2 * asin(sqrt(a))
        return R * c

    def _nearest_distance_to_path_m(self, point: List[float], path: List[List[float]]) -> float:
        px, py = point  # [lon, lat]
        best = float("inf")
        for vx, vy in path:
            d = self._haversine_m(py, px, vy, vx)
            if d < best:
                best = d
        return best

    def get_zone_alerts_for_path(self, path: List[List[float]]) -> List[str]:
        alerts: List[str] = []
        for zone_id, meta in self._zones_meta.items():
            state = self._state.get(zone_id, {})
            if state.get("status") != "critical":
                continue
            center = meta["center"]  # [lon, lat]
            radius = meta.get("radius_m", 500)
            d = self._nearest_distance_to_path_m(center, path)
            if d <= radius:
                alerts.append(f"{zone_id}_critical")
        return alerts

    # --- Simple forecasting (demo) ---
    def forecast_zone(self, zone_id: str, steps: int = 12, step_minutes: int = 10) -> List[Dict[str, Any]]:
        """Naive forecast using current density and time-of-day modulation."""
        from datetime import timedelta
        now = datetime.now(timezone.utc)
        state = self._state.get(zone_id, {})
        current = state.get("current_density", 1000)
        out: List[Dict[str, Any]] = []
        for i in range(1, steps + 1):
            t = now + timedelta(minutes=i * step_minutes)
            # periodic modulation to simulate peaks
            wave = 1.0 + 0.15 * math.sin((t.timestamp() / 600.0) + (i * 0.3))
            val = int(current * wave)
            out.append({
                "timestamp": t.replace(microsecond=0).isoformat().replace('+00:00', 'Z'),
                "crowd_density": val,
            })
        return out

    def suggest_interventions(self, zone_id: str, steps: int = 12, step_minutes: int = 10) -> List[Dict[str, Any]]:
        meta = self._zones_meta.get(zone_id)
        if not meta:
            return []
        capacity = meta["capacity"]["critical"]
        forecast = self.forecast_zone(zone_id, steps=steps, step_minutes=step_minutes)
        suggestions: List[Dict[str, Any]] = []
        # Simple rules: if any point exceeds 85% critical, suggest actions
        for p in forecast:
            density = int(p.get("crowd_density", 0))
            pct = density / capacity if capacity else 0
            if pct >= 0.85:
                ts = p.get("timestamp")
                suggestions.append({
                    "type": "reroute_flows",
                    "reason": "Forecast density exceeds 85% of critical",
                    "effective_from": ts,
                })
                suggestions.append({
                    "type": "temporary_closure",
                    "reason": "Prevent overflow and allow dissipation",
                    "effective_from": ts,
                })
                suggestions.append({
                    "type": "deploy_volunteers",
                    "reason": "Queue and crowd management needs increase",
                    "effective_from": ts,
                })
                suggestions.append({
                    "type": "water_points",
                    "reason": "Heat/crowd stress mitigation",
                    "effective_from": ts,
                })
                break
        if not suggestions:
            suggestions.append({
                "type": "monitor",
                "reason": "No exceedance in forecast window; continue monitoring",
                "effective_from": forecast[0]["timestamp"] if forecast else None,
            })
        return suggestions
