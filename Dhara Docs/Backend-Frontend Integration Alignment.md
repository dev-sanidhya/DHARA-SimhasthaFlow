Dhara Backend–Frontend Integration Alignment

Purpose
- Lock REST and WebSocket contracts, env vars, data conventions, and integration points so backend and frontend can develop in lockstep.

Environment
- Env vars (frontend):
  - `VITE_API_BASE` (e.g., `http://localhost:8000`)
  - `VITE_WS_URL` (e.g., `ws://localhost:8000/ws`)
- Headers: `Content-Type: application/json`
- Timezone: All timestamps ISO 8601 UTC (e.g., `2025-10-06T09:30:15Z`)
- Units: meters (distance), minutes (duration), Celsius (temperature)
- Coordinates: Always `[lon, lat]` (GeoJSON/osmnx convention `x=lon, y=lat`)

Status Vocabulary
- Zone status: `safe | moderate | critical`
- Route types: `pilgrim | vip | accessible | emergency`

REST API Contracts
1) GET `/api/zones`
   - Response 200:
     {
       "zones": [
         {
           "zone_id": "ramghat_main",
           "name": "Ramghat Main Area",
           "status": "moderate",
           "current_density": 18500,
           "percentage_full": 65.5,
           "last_updated": "2025-10-06T09:30:15Z"
         }
       ]
     }

2) GET `/api/zones/{zone_id}`
   - Response 200:
     {
       "zone_id": "ramghat_main",
       "name": "Ramghat Main Area",
       "capacity": {"safe":15000, "moderate":25000, "critical":35000},
       "current_density": 18500,
       "status": "moderate",
       "percentage_full": 52.8,
       "weather": {"temperature": 42.5, "humidity": 68},
       "last_updated": "2025-10-06T09:30:15Z"
     }

3) GET `/api/zones/{zone_id}/history?hours=24`
   - Response 200:
     {
       "zone_id": "ramghat_main",
       "points": [
         {"timestamp":"2025-10-06T08:30:00Z","crowd_density":17250,"temperature":42.1},
         {"timestamp":"2025-10-06T09:00:00Z","crowd_density":17980,"temperature":42.4}
       ]
     }

4) POST `/api/routes/calculate`
   - Request:
     {
       "start": [75.7849, 23.1765],
       "end": [75.7889, 23.1815],
       "type": "pilgrim",
       "preferences": {"require_water_stops": true}
     }
   - Response 200:
     {
       "route_id": "pilgrim_1730895015",
       "type": "pilgrim",
       "waypoints": [[75.7849,23.1765],[75.7855,23.1780],[75.7889,23.1815]],
       "distance_m": 2300,
       "estimated_time_min": 28,
       "difficulty_level": "moderate",
       "facilities": [
         {"type":"water","location":[75.7851,23.1772],"distance_from_route":50}
       ],
       "zone_alerts": ["ramghat_moderate"]
     }

5) GET `/api/routes/{route_id}`
   - Response 200: Same schema as POST response plus any computed metadata.

6) POST `/api/scenario/{scenario_id}`
   - Response 202:
     {"status":"started","scenario_id":"crowd_overflow","crisis_id":"crisis_crowd_overflow_1730895015"}

7) GET `/api/volunteers/available` (optional for demo)
   - Response 200:
     {"volunteers":[{"id":"v1","location":[75.785,23.178],"status":"free"}]}

8) GET `/api/websocket/stats`
   - Response 200:
     {"active_connections": 12, "total_connections": 84, "messages_sent": 1420, "uptime": 3600}

Error Envelope (all endpoints)
- Non-2xx: {"error": {"code": "string", "message": "human readable", "details": {}}}

WebSocket Contracts
- Endpoint: `/ws` (default); `/ws/admin` for admin-only features (future)
- Client → Server messages:
  - Subscribe: {"type":"subscribe","subscriptions":["zones","routes","incidents","system","metrics","all"]}
  - Ping: {"type":"ping"} → Server replies {"type":"pong","timestamp":"..."}
  - Request data: {"type":"request_data","data_type":"zones"}
- Server → Client messages (envelope):
  - Shared envelope: {"type":"<one_of_below>", "timestamp":"2025-10-06T09:30:15Z", "data": {...}}
  - `zone_update`:
    {"type":"zone_update","zone_id":"ramghat_main","data":{ "current_density":18500, "status":"moderate", "percentage_full":65.5, "timestamp":"2025-10-06T09:30:15Z"}}
  - `route_update`:
    {"type":"route_update","route_id":"pilgrim_1730895015","change_reason":"zone_conditions","data":{ /* Route response schema */ }}
  - `incident_alert` | `crisis_alert`:
    {"type":"crisis_alert","data": {"id":"crisis_crowd_overflow_...","scenario_id":"crowd_overflow","severity":"high","affected_zones":["ramghat_main"],"start_time":"..."}}
  - `system_health`:
    {"type":"system_health","data": {"active_connections": 12, "cpu_usage": 34.2, "redis_status": "ok"}}
  - `performance_metrics`:
    {"type":"performance_metrics","data": {"messages_sent": 240, "messages_failed": 0, "average_latency_ms": 12.3}}

Update Cadence
- Zones: broadcast every 2s
- Route re-evaluation (active routes): check every 10s; broadcast only on meaningful change
- System health: every 30s
- Metrics: every 60s

Normalization Rules
- Use async clients across services (Motor for Mongo, `redis.asyncio` for Redis)
- Consistent `[lon, lat]` ordering across all payloads
- Use small, hand-authored zone polygons for demo MVP (expand later)

Frontend Integration Points
- Env: add `VITE_API_BASE`, `VITE_WS_URL` to `.env` (or vite config)
- API wrapper (to add): `Frontend/src/lib/api.ts`
  - `getZones()`, `getZoneDetail(id)`, `getZoneHistory(id, hours)`
  - `calculateRoute(payload)`, `getRoute(routeId)`
  - `triggerScenario(id)`
- WebSocket manager (to add): `Frontend/src/lib/ws.ts`
  - Single `WebSocket` connection to `VITE_WS_URL`
  - Simple pub/sub for message types: `zones`, `routes`, `incidents`, `system`, `metrics`
- Component wiring (first pass):
  - Zones (WS): `MapOverview`, `MapView`, `StatsGrid`
  - Routing (REST + WS): `RoutingInsights`
  - Scenarios (REST trigger + WS alerts): `SimulationConsole`, `EmergencyResponse`
  - System health (WS): `Settings` status tiles

Rollout Plan (Lockstep)
1) Phase 1 – Zones + WS: `/api/zones`, `/ws` with `zone_update` (2s); wire badges/indicators
2) Phase 2 – Routing: `POST /api/routes/calculate` (pilgrim + emergency); render simple overlays
3) Phase 3 – Scenarios: `POST /api/scenario/{id}`; surface `incident/crisis` updates
4) Phase 4 – Volunteers or Health: pick one to enhance UI live tiles

Testing/Smoke
- Backend CI smoke: `GET /api/zones`, `POST /api/routes/calculate`, open `/ws` → expect `zone_update`
- Frontend manual: see live map badges increment; trigger one route; start one scenario and observe alert

