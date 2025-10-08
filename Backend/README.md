Dhara Backend (Phase 1)

FastAPI app with zone simulation and WebSocket broadcasting.

Quickstart
- Python 3.11+ recommended (tested on 3.13)
- Install deps: `python -m pip install -r Backend/requirements.txt`
- Run: `python -m uvicorn Backend.app.main:app --reload --port 8000`

Endpoints
- `GET /api/zones` → list of zones with status/density
- `GET /api/zones/{zone_id}` → zone detail
- `GET /api/zones/{zone_id}/history` → mock history (Phase 1)
- `WS /ws` → broadcasts `zone_update` every 2s; supports simple `ping`/`subscribe`
 - `POST /api/routes/calculate` → OSM (if available) or simple fallback
 - `GET /api/health` → router mode + connection status

Notes
- Phase 1: in-memory only. Current build adds optional OSM routing, Redis pub/sub fan-out, and Mongo scaffolding when services are available.

Docker Compose
- `docker compose up --build`
- Services: `app` (FastAPI), `redis`, `mongo`
- Env: `REDIS_URL`, `MONGO_URL`, `MONGO_DB`
