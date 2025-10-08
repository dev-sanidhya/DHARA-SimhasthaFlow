from __future__ import annotations

import asyncio
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Dict, List, Optional

from .websocket_manager import ConnectionManager


def _now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace('+00:00', 'Z')


@dataclass
class ScenarioStep:
    offset_sec: int
    message_type: str  # 'crisis_alert' | 'incident_alert'
    payload: Dict


@dataclass
class Scenario:
    scenario_id: str
    name: str
    steps: List[ScenarioStep]


def _crowd_overflow() -> Scenario:
    return Scenario(
        scenario_id="crowd_overflow",
        name="Ramghat Capacity Overflow",
        steps=[
            ScenarioStep(
                offset_sec=0,
                message_type="crisis_alert",
                payload={
                    "id": f"crisis_crowd_overflow_{int(datetime.now().timestamp())}",
                    "scenario_id": "crowd_overflow",
                    "name": "Ramghat Capacity Overflow",
                    "severity": "high",
                    "affected_zones": ["ramghat_main"],
                    "start_time": _now_iso(),
                },
            ),
            ScenarioStep(
                offset_sec=5,
                message_type="incident_alert",
                payload={
                    "incident_id": f"inc_med_{int(datetime.now().timestamp())}",
                    "type": "medical_emergency",
                    "location": [75.7851, 23.1772],
                    "severity": "high",
                },
            ),
        ],
    )


def _vip_movement() -> Scenario:
    return Scenario(
        scenario_id="vip_movement",
        name="VIP Movement",
        steps=[
            ScenarioStep(
                offset_sec=0,
                message_type="crisis_alert",
                payload={
                    "id": f"crisis_vip_{int(datetime.now().timestamp())}",
                    "scenario_id": "vip_movement",
                    "name": "VIP Movement",
                    "severity": "medium",
                    "affected_zones": ["mahakal_temple"],
                    "start_time": _now_iso(),
                },
            ),
        ],
    )


def _weather_emergency() -> Scenario:
    return Scenario(
        scenario_id="weather_emergency",
        name="Heat Wave Emergency",
        steps=[
            ScenarioStep(
                offset_sec=0,
                message_type="crisis_alert",
                payload={
                    "id": f"crisis_heat_{int(datetime.now().timestamp())}",
                    "scenario_id": "weather_emergency",
                    "name": "Heat Wave Emergency",
                    "severity": "high",
                    "affected_zones": ["ramghat_main", "shipra_river_north"],
                    "start_time": _now_iso(),
                },
            ),
        ],
    )


SCENARIOS: Dict[str, Scenario] = {
    s.scenario_id: s for s in (
        _crowd_overflow(),
        _vip_movement(),
        _weather_emergency(),
    )
}


class ScenarioSimulator:
    def __init__(self, ws_manager: ConnectionManager, on_event=None) -> None:
        self.ws_manager = ws_manager
        self.on_event = on_event  # async callable(payload: dict)
        self.tasks: List[asyncio.Task] = []

    async def inject(self, scenario_id: str) -> Dict:
        scenario = SCENARIOS.get(scenario_id)
        if not scenario:
            return {"error": {"code": "invalid_scenario", "message": f"Unknown scenario: {scenario_id}"}}

        for step in scenario.steps:
            async def run_step(s: ScenarioStep):
                await asyncio.sleep(s.offset_sec)
                msg = {"type": s.message_type, "data": s.payload}
                await self.ws_manager.broadcast(msg, message_type="incidents")
                if self.on_event:
                    try:
                        await self.on_event(msg)
                    except Exception:
                        pass

            t = asyncio.create_task(run_step(step))
            self.tasks.append(t)

        return {"status": "started", "scenario_id": scenario_id}
