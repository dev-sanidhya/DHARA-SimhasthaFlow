from __future__ import annotations

import asyncio
import uuid
import random
from typing import List

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from .models import RouteCalculateRequest, RouteResponse, ZoneDetail, ZoneHistory, ZoneSummary
from .websocket_manager import ConnectionManager
from .zones import ZoneManager
from .weather import WeatherService
from .routing import SimpleRouter
from .osm_router import OSMRouter
from .active_routes import ActiveRouteManager
from .scenarios import ScenarioSimulator, SCENARIOS
from .volunteers import VolunteerService, Volunteer
from .connections import init_redis_bus, init_mongo_store
from .predict import ZonePredictor, generate_historical
from .synthetic_data import get_activity_feed, get_incident_generator, get_metrics_generator


app = FastAPI(title="Dhara Backend", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


weather_service = WeatherService(lat=23.1765, lon=75.7849)
zone_manager = ZoneManager(weather_service=weather_service)
ws_manager = ConnectionManager()
router_engine = SimpleRouter(zone_manager=zone_manager)
osm_router = OSMRouter()
active_routes = ActiveRouteManager(
    calculate_fn=lambda req: (osm_router.calculate(req) if osm_router.available else router_engine.calculate(req)),
    broadcaster=lambda message: ws_manager.broadcast(message, message_type="routes"),
)
volunteer_service: VolunteerService | None = None
predictor = ZonePredictor()
recent_incidents: list[dict] = []
recent_routes: list[dict] = []

# Synthetic data generators
activity_feed_gen = get_activity_feed()
incident_gen = get_incident_generator()
metrics_gen = get_metrics_generator()

def _record_incident(payload: dict):
    try:
        from datetime import datetime, timezone
        rec = {**payload, 'received_at': datetime.now(timezone.utc).isoformat().replace('+00:00','Z')}
        recent_incidents.append(rec)
        if len(recent_incidents) > 50:
            del recent_incidents[0:len(recent_incidents)-50]
    except Exception:
        pass

def _record_route(resp: RouteResponse):
    try:
        from datetime import datetime, timezone
        recent_routes.append({
            'route_id': resp.route_id,
            'type': resp.type,
            'distance_m': resp.distance_m,
            'estimated_time_min': resp.estimated_time_min,
            'updated_at': datetime.now(timezone.utc).isoformat().replace('+00:00','Z')
        })
        if len(recent_routes) > 50:
            del recent_routes[0:len(recent_routes)-50]
    except Exception:
        pass


async def handle_incident(payload: dict):
    # Expect payload with 'type': 'incident_alert' and 'data': { location: [lon,lat], ... }
    if not payload:
        return
    if payload.get("type") != "incident_alert":
        return
    data = payload.get("data") or {}
    loc = data.get("location")
    if not loc or not volunteer_service:
        return
    # assign up to 3 nearest volunteers
    res = await volunteer_service.assign_nearest((loc[0], loc[1]), count=3)
    msg = {"type": "volunteer_update", "data": res}
    await ws_manager.broadcast(msg, message_type="routes")
    if 'redis_bus' in globals() and redis_bus and redis_bus.connected:
        await redis_bus.publish("volunteer_updates", msg)


scenario_sim = ScenarioSimulator(ws_manager, on_event=handle_incident)


@app.on_event("startup")
async def _startup():
    # init external connections (optional)
    global redis_bus, mongo_store
    redis_bus = await init_redis_bus()
    mongo_store = await init_mongo_store()
    # init volunteers service if mongo connected
    global volunteer_service
    if mongo_store and mongo_store.connected:
        volunteer_service = VolunteerService(mongo_store)
        await volunteer_service.ensure_indexes()

    async def on_update(zone_id: str, message: dict):
        await ws_manager.broadcast(message, message_type="zones")
        # also publish to redis bus if available
        try:
            if redis_bus and redis_bus.connected:
                await redis_bus.publish("zone_updates", message)
        except Exception:
            pass

    # background simulation
    asyncio.create_task(zone_manager.run_loop(on_update))
    # active routes re-evaluation loop
    await active_routes.start_loop()
    # redis subscriber loop to fan-in external events to websockets
    if redis_bus and redis_bus.connected:
        async def forward(payload: dict):
            mtype = payload.get("type")
            if mtype == "zone_update":
                await ws_manager.broadcast(payload, message_type="zones")
            elif mtype == "route_update":
                await ws_manager.broadcast(payload, message_type="routes")
            elif mtype in ("crisis_alert", "incident_alert"):
                await ws_manager.broadcast(payload, message_type="incidents")
                # also trigger internal handler
                try:
                    _record_incident(payload)
                    await handle_incident(payload)
                except Exception:
                    pass

        asyncio.create_task(redis_bus.subscribe_and_forward(["zone_updates", "route_updates", "incidents"], forward))
    # sustained-critical zone monitor (auto incident)
    asyncio.create_task(_critical_zone_monitor())
    # synthetic data update loop
    asyncio.create_task(_synthetic_data_update_loop())


async def _synthetic_data_update_loop():
    """Periodically generate new synthetic data and broadcast updates"""
    await asyncio.sleep(5)  # Initial delay
    while True:
        try:
            # Randomly generate new activities (20% chance per iteration)
            if random.random() < 0.2:
                activity = activity_feed_gen.add_new_activity()
                # Broadcast activity update
                await ws_manager.broadcast(
                    {"type": "activity_update", "data": activity},
                    message_type="system"
                )
            
            # Randomly generate new incidents (5% chance per iteration)
            if random.random() < 0.05:
                incident = incident_gen.add_new_incident()
                # Broadcast incident
                await ws_manager.broadcast(
                    {"type": "incident_alert", "data": incident},
                    message_type="incidents"
                )
                _record_incident({"type": "incident_alert", "data": incident})
            
            # Update metrics every iteration and broadcast
            metrics = metrics_gen.get_current_metrics()
            await ws_manager.broadcast(
                {"type": "metrics_update", "data": metrics},
                message_type="system"
            )
            
            await asyncio.sleep(10)  # Update every 10 seconds
        except Exception as e:
            print(f"Synthetic data update error: {e}")
            await asyncio.sleep(10)


_critical_since: dict[str, float] = {}
_last_alert: dict[str, float] = {}


async def _critical_zone_monitor(threshold_sec: int = 20, cooldown_sec: int = 60):
    import time as _time
    while True:
        try:
            for z in zone_manager.list_zone_summaries():
                zid = z.zone_id
                if z.status == 'critical':
                    _critical_since.setdefault(zid, _time.time())
                    since = _critical_since.get(zid, _time.time())
                    last = _last_alert.get(zid, 0)
                    if _time.time() - since >= threshold_sec and _time.time() - last >= cooldown_sec:
                        center = zone_manager.get_zone_center(zid)
                        msg = {
                            "type": "incident_alert",
                            "data": {
                                "incident_id": f"auto_{zid}_{int(_time.time())}",
                                "type": "crowd_overflow",
                                "zone_id": zid,
                                "location": center,
                                "severity": "high",
                            }
                        }
                        await ws_manager.broadcast(msg, message_type="incidents")
                        try:
                            await handle_incident(msg)
                        except Exception:
                            pass
                        _last_alert[zid] = _time.time()
                else:
                    if zid in _critical_since:
                        del _critical_since[zid]
            await asyncio.sleep(2)
        except Exception:
            await asyncio.sleep(2)


# REST: Zones
@app.get("/api/zones", response_model=dict)
async def get_all_zones():
    zones: List[ZoneSummary] = zone_manager.list_zone_summaries()
    return {"zones": [z.model_dump() for z in zones]}


@app.get("/api/zones/{zone_id}", response_model=ZoneDetail)
async def get_zone_detail(zone_id: str):
    return zone_manager.get_zone_detail(zone_id)


@app.get("/api/zones/{zone_id}/history", response_model=ZoneHistory)
async def get_zone_history(zone_id: str, hours: int = 24):
    # Phase 1: return empty/mock history
    return {"zone_id": zone_id, "points": []}


@app.get("/api/zones/{zone_id}/forecast", response_model=dict)
async def get_zone_forecast(zone_id: str, steps: int = 12, step_minutes: int = 10):
    # use ML predictor if available; else fallback
    if zone_id in predictor.models:
        points = predictor.forecast(zone_id, steps=steps, step_minutes=step_minutes)
    else:
        points = zone_manager.forecast_zone(zone_id, steps=steps, step_minutes=step_minutes)
    return {"zone_id": zone_id, "points": points}


@app.get("/api/zones/{zone_id}/suggestions", response_model=dict)
async def get_zone_suggestions(zone_id: str, steps: int = 12, step_minutes: int = 10):
    items = zone_manager.suggest_interventions(zone_id, steps=steps, step_minutes=step_minutes)
    return {"zone_id": zone_id, "suggestions": items}


@app.post("/api/zones/{zone_id}/train", response_model=dict)
async def train_zone_predictor(zone_id: str, days: int = 14, zone_type: str | None = None):
    if zone_type is None:
        # default by id heuristics
        if "temple" in zone_id:
            zone_type = 'temple'
        elif "ghat" in zone_id or "river" in zone_id:
            zone_type = 'ghat'
        else:
            zone_type = 'other'
    rows = generate_historical(zone_type, days=days)
    res = predictor.train(zone_id, rows)
    return {"ok": True, "rmse": res.get('rmse'), "zone_id": zone_id, "zone_type": zone_type}


# WebSocket: /ws
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    client_id = str(uuid.uuid4())
    await ws_manager.connect(websocket, client_id, ["all", "zones"])  # default subs
    try:
        while True:
            data = await websocket.receive_text()
            # very minimal message handling per alignment doc
            if "subscribe" in data:
                # naive parse; real impl should json-parse and validate
                # here we just subscribe to all for phase 1
                ws_manager.subscriptions[client_id] = {"all", "zones"}
            elif "ping" in data:
                await ws_manager.broadcast({"type": "pong"})
            elif "request_data" in data and "zones" in data:
                # one-shot send of current zones
                zones = zone_manager.list_zone_summaries()
                await ws_manager.broadcast({"type": "zones_data", "data": {"zones": [z.model_dump() for z in zones]}})
    except WebSocketDisconnect:
        await ws_manager.disconnect(client_id)


# REST: Routing
@app.post("/api/routes/calculate", response_model=RouteResponse)
async def calculate_route(req: RouteCalculateRequest):
    # Prefer OSM if available; otherwise fallback to simple router
    try:
        cache_key = f"route:{req.type}:{req.start[0]:.5f},{req.start[1]:.5f}:{req.end[0]:.5f},{req.end[1]:.5f}"
        # try redis cache
        if 'redis_bus' in globals() and redis_bus and redis_bus.connected:
            try:
                val = await redis_bus._client.get(cache_key)  # type: ignore[attr-defined]
                if val:
                    import json as _json
                    data = _json.loads(val)
                    from .models import RouteResponse as RR
                    cached = RR(**data)
                    return cached
            except Exception:
                pass
        # compute
        if osm_router.available:
            resp = osm_router.calculate(req)
            if resp is None:
                resp = router_engine.calculate(req)
        else:
            resp = router_engine.calculate(req)
        # cache
        if 'redis_bus' in globals() and redis_bus and redis_bus.connected:
            try:
                import json as _json
                await redis_bus._client.setex(cache_key, 60, _json.dumps(resp.model_dump()))  # type: ignore[attr-defined]
            except Exception:
                pass
        # register active
        active_routes.add_or_update(resp, tuple(req.start), tuple(req.end))  # type: ignore
        _record_route(resp)
        return resp
    except Exception:
        pass
    resp2 = router_engine.calculate(req)
    active_routes.add_or_update(resp2, tuple(req.start), tuple(req.end))  # type: ignore
    _record_route(resp2)
    return resp2


@app.get("/api/routes/compare", response_model=dict)
async def compare_routes(start_lon: float, start_lat: float, end_lon: float, end_lat: float):
    pairs = [
        ("pilgrim", {"start": [start_lon, start_lat], "end": [end_lon, end_lat], "type": "pilgrim"}),
        ("accessible", {"start": [start_lon, start_lat], "end": [end_lon, end_lat], "type": "accessible"}),
        ("vip", {"start": [start_lon, start_lat], "end": [end_lon, end_lat], "type": "vip"}),
        ("emergency", {"start": [start_lon, start_lat], "end": [end_lon, end_lat], "type": "emergency"}),
    ]
    out = {}
    for key, body in pairs:
        try:
            req = RouteCalculateRequest(**body)  # type: ignore
            if osm_router.available:
                r = osm_router.calculate(req)
                if r is None:
                    r = router_engine.calculate(req)
            else:
                r = router_engine.calculate(req)
            out[key] = r.model_dump()
        except Exception as e:
            out[key] = {"error": str(e)}
    return {"routes": out}


@app.get("/api/health", response_model=dict)
async def get_health():
    return {
        "router": "osm" if osm_router.available else "simple",
        "zones": len(zone_manager.list_zone_summaries()),
        "redis": bool(redis_bus.connected) if 'redis_bus' in globals() else False,
        "mongo": bool(mongo_store.connected) if 'mongo_store' in globals() else False,
    }


@app.get("/api/weather/current", response_model=dict)
async def get_weather_current():
    w = await weather_service.get_current()
    return {"weather": w}


# REST: Scenarios
@app.get("/api/scenario/list", response_model=dict)
async def list_scenarios():
    return {"scenarios": [{"id": s_id, "name": s.name} for s_id, s in SCENARIOS.items()]}


@app.post("/api/scenario/{scenario_id}", response_model=dict)
async def trigger_scenario(scenario_id: str):
    res = await scenario_sim.inject(scenario_id)
    if "error" in res:
        return res
    return {"status": "started", "scenario_id": scenario_id}


@app.get("/api/incidents/recent", response_model=dict)
async def get_recent_incidents(limit: int = 20):
    return {"incidents": recent_incidents[-limit:]}


@app.get("/api/routes/recent", response_model=dict)
async def get_recent_routes(limit: int = 20):
    return {"routes": recent_routes[-limit:]}


# Volunteers API
@app.get("/api/volunteers/available", response_model=dict)
async def get_volunteers_available():
    if not volunteer_service:
        return {"volunteers": []}
    vols = await volunteer_service.list_available()
    return {"volunteers": vols}


@app.post("/api/volunteers/seed", response_model=dict)
async def seed_volunteers():
    if not volunteer_service:
        return {"ok": False, "error": "no_db"}
    seeds = [
        Volunteer(id=f"v{i}", location=(75.784 + i * 0.001, 23.176 + i * 0.001), status="free") for i in range(1, 11)
    ]
    res = await volunteer_service.seed(seeds)
    return res


@app.post("/api/volunteers/reset", response_model=dict)
async def reset_volunteers():
    if not volunteer_service:
        return {"ok": False, "error": "no_db"}
    return await volunteer_service.reset()


# ============================================================================
# SYNTHETIC DATA ENDPOINTS (Dashboard Live Data)
# ============================================================================

@app.get("/api/activity/feed", response_model=dict)
async def get_activity_feed(limit: int = 20):
    """Get recent activity feed for dashboard"""
    activities = activity_feed_gen.get_recent(limit=limit)
    return {"activities": activities, "count": len(activities)}


@app.get("/api/incidents/live", response_model=dict)
async def get_live_incidents(limit: int = 20, status: str = None):
    """Get live incidents with detailed information"""
    incidents = incident_gen.get_recent(limit=limit, status_filter=status)
    return {"incidents": incidents, "count": len(incidents)}


@app.post("/api/incidents/{incident_id}/update", response_model=dict)
async def update_incident_status(incident_id: str, status: str):
    """Update incident status"""
    incident_gen.update_incident_status(incident_id, status)
    return {"ok": True, "incident_id": incident_id, "new_status": status}


@app.get("/api/metrics/current", response_model=dict)
async def get_current_metrics():
    """Get current system metrics"""
    metrics = metrics_gen.get_current_metrics()
    return {"metrics": metrics}


@app.get("/api/metrics/trend/{metric_name}", response_model=dict)
async def get_metric_trend(metric_name: str, points: int = 20):
    """Get historical trend for a specific metric"""
    trend = metrics_gen.get_trend_data(metric_name, points)
    return {"metric": metric_name, "trend": trend, "count": len(trend)}


@app.get("/api/dashboard/summary", response_model=dict)
async def get_dashboard_summary():
    """Get comprehensive dashboard summary"""
    metrics = metrics_gen.get_current_metrics()
    incidents_active = incident_gen.get_recent(limit=100, status_filter="active")
    incidents_responding = incident_gen.get_recent(limit=100, status_filter="responding")
    recent_activities = activity_feed_gen.get_recent(limit=5)
    zones = zone_manager.list_zone_summaries()
    
    return {
        "metrics": metrics,
        "incidents": {
            "active": len(incidents_active),
            "responding": len(incidents_responding),
            "total_recent": len(incident_gen.incidents),
        },
        "zones": {
            "total": len(zones),
            "safe": len([z for z in zones if z.status == "safe"]),
            "moderate": len([z for z in zones if z.status == "moderate"]),
            "critical": len([z for z in zones if z.status == "critical"]),
        },
        "recent_activities": recent_activities,
        "timestamp": metrics["timestamp"],
    }


# ============================================================================
# WEBSOCKET
# ============================================================================