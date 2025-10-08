Dhara Implementation Status (Hackathon Build)

Summary
- Scope: End‑to‑end MVP with live zones, multi‑priority routing on OSM, scenarios + auto incidents, volunteer assignment, forecasts + suggestions, and a working dashboard UI.
- Run mode: Local app only (no Docker required). Redis/Mongo optional; system still works without them.

What’s Implemented
- Backend
  - Zones
    - Simulated densities and statuses for 5 Ujjain zones; thresholds drive `safe|moderate|critical`.
    - Endpoints: `GET /api/zones`, `GET /api/zones/{id}`, `GET /api/zones/{id}/history` (mock), `GET /api/zones/{id}/forecast`, `GET /api/zones/{id}/suggestions`.
    - WebSocket: periodic `zone_update` every ~2s.
  - Routing
    - OSM‑backed routing (osmnx + networkx) with fallback to straight‑line if OSM unavailable.
    - Route types with weights: `pilgrim`, `accessible` (avoid steps/paths), `vip` (prefer major roads), `emergency` (vehicle‑friendly).
    - Endpoint: `POST /api/routes/calculate` returns waypoints, distance, ETA, nearby facilities, and `zone_alerts` along the path.
    - Active routes: in‑app manager re-evaluates routes every 10s; WebSocket `route_update` messages on creation and significant change.
    - Compare endpoint: `GET /api/routes/compare?start_lon&start_lat&end_lon&end_lat` returns all four types in one call.
    - Optional Redis route cache (TTL 60s) when Redis is connected.
  - Scenarios + Alerts
    - Scenarios endpoint: `POST /api/scenario/{id}` (crowd_overflow, vip_movement, weather_emergency) broadcasting `crisis_alert` and `incident_alert`.
    - Auto emergency: background monitor emits `incident_alert` if a zone stays `critical` for sustained time; integrates with volunteers.
  - Volunteers (optional if Mongo is connected)
    - Endpoints: `GET /api/volunteers/available`, `POST /api/volunteers/seed`, `POST /api/volunteers/reset`.
    - Auto assignment: on `incident_alert`, assign up to 3 nearest available volunteers; broadcast `volunteer_update`.
  - Forecasts + Suggestions
    - Heuristic forecast (always available) + tiny ML predictor (optional): `POST /api/zones/{id}/train` trains a linear model on generated historical patterns; `GET /forecast` uses the model if trained.
    - Suggestions: `GET /api/zones/{id}/suggestions` (e.g., reroute_flows, temporary_closure, deploy_volunteers, water_points) based on forecast exceedance.
  - Recent feeds (in‑app)
    - Endpoints: `GET /api/incidents/recent`, `GET /api/routes/recent`.
  - Health
    - `GET /api/health` → router mode (`osm|simple`), zone count, redis/mongo connected flags.
  - Weather (real data)
    - Service fetches real weather for Ujjain. Prefers OpenWeatherMap via `OWM_API_KEY`; falls back to Open‑Meteo.
    - Endpoint: `GET /api/weather/current`. Zone simulation uses temperature to modulate densities.

- Frontend
  - Dashboard/MapOverview: shows live zone counts and connection status via WS.
  - RoutingInsights: live route calculator calling `POST /api/routes/calculate`; shows distance/ETA/point count and SVG route preview; listens for `route_update`.
  - MapView: Quick Route Preview with inline SVG overlay.
  - SimulationConsole: triggers scenarios; shows toasts for alerts.
  - EmergencyResponse: live incidents panel subscribed to `incident_alert` + seeded from `GET /api/incidents/recent`.
  - VolunteerPortal: lists available volunteers (if DB connected); refreshes on `volunteer_update`.
  - Reports: Zone Forecast & Suggestions panel fetching `/api/zones`, `/forecast`, `/suggestions`.

What’s Real vs Simulated
- Real‑ish
  - OSM graph routing (walk network) with per‑type weights; distances/ETAs computed from actual path lengths.
- Simulated
  - Zone densities/time‑of‑day patterns; weather values; facilities dataset (small hand‑crafted list).
  - Historical data for ML training is generated synthetically; predictor is a simple linear regression.
  - Scenarios and auto alerts are rule‑based; no external feeds.

Backend Plan Coverage
- Feature 1: Real‑Time Zone Management System
  - Implemented (sim data, thresholds, WS updates, REST); history is mock; forecast + suggestions added.
- Feature 2: Multi‑Priority Routing Engine
  - Implemented (OSM routing, 4 types, facilities, `zone_alerts`, compare endpoint). Elevation/slope filtering approximated via tags only.
- Feature 3: WebSocket Live Data Streaming
  - Implemented (central `/ws`, zones and routes; incidents and volunteer updates; basic subscribe semantics).
- Feature 4: Crisis Scenario Simulation
  - Implemented (3 scenarios, timed steps, WS broadcast); plus auto incidents monitor.
- Feature 5: Volunteer Assignment Service
  - Implemented (Mongo‑optional); nearest‑volunteer assignment; available list; WS updates. Advanced capacity/skills matchmaking not yet.
- Predictive Analytics Engine
  - Implemented minimally (heuristic + simple ML model, training endpoint, forecast; suggestions).
- Emergency Alert System
  - Implemented (scenarios + sustained‑critical monitor). Broadcast API for arbitrary alerts not added.

What’s Not Done / Deferred
- Route compare endpoint/UI; richer route analytics and alternatives.
  - UI compare panel still pending (backend compare done).
- Elevation/slope for accessibility from real DEM data (tag‑only constraints for now).
- Persistence of incidents/routes in Mongo (currently in‑app memory; optional persistence can be added if Mongo is present).
- Authentication/authorization; admin WS; RBAC.
- Comprehensive tests and CI scripts (smoke could be added quickly if needed).
- Offline‑first mobile features; real external weather/facilities feeds.

How to Run (Local)
- Backend: `python -m uvicorn Backend.app.main:app --reload --port 8000`
- Frontend: `cd Frontend && npm run dev`
- Optional deps:
  - OSM routing: `pip install osmnx networkx` (already assumed installed if health shows `router: "osm"`).
  - Volunteers: MongoDB running locally if you want seed/reset/assignment to persist; otherwise endpoints return `{ ok: false, error: "no_db" }`.

Key Endpoints
- Zones: `GET /api/zones`, `GET /api/zones/{id}`, `GET /api/zones/{id}/forecast`, `GET /api/zones/{id}/suggestions`
- Routing: `POST /api/routes/calculate`
- Scenarios: `POST /api/scenario/{id}`, `GET /api/scenario/list`
- Volunteers: `GET /api/volunteers/available`, `POST /api/volunteers/seed`, `POST /api/volunteers/reset`
- Feeds: `GET /api/incidents/recent`, `GET /api/routes/recent`
- Health: `GET /api/health`
- WebSocket: `/ws` (messages: `zone_update`, `route_update`, `incident_alert`, `crisis_alert`, `volunteer_update`)

Demo Flow (Suggested)
1) Open dashboard → confirm “Live Data” status and zone counts moving.
2) RoutingInsights → calculate a `pilgrim` route; see preview and `route_update` toast.
3) SimulationConsole → trigger `crowd_overflow`; see alerts toasts.
4) EmergencyResponse → watch “Live Incidents” populate.
5) (Optional) Seed volunteers → `POST /api/volunteers/seed`; trigger incident; VolunteerPortal updates.
6) Reports → select a zone; view Forecast & Suggestions; (Optionally) `POST /api/zones/{zone}/train` then refresh.

Known Limitations / Notes
- Redis/Mongo are optional; the app functions fully in‑app without them.
- First OSM routing call may take longer to cache the graph; subsequent calls are fast.
- Accessibility routing is tag‑based (no elevation/slope data yet).
- Forecasts are synthetic/ML‑light to showcase the concept.

Next Steps (High Value)
- EmergencyResponse: show assigned volunteer counts per incident; quick actions.
- RoutingInsights: add route compare UI using `/api/routes/compare` (side‑by‑side stats + preview).
- Persist recent incidents/routes when Mongo is connected (fallback remains in‑app memory).
- Add quick smoke script for health, route calc, WS zone_update, and scenario alert.
- (Optional) Fetch real facilities from Overpass/OSM and cache in memory to enrich route facilities.
