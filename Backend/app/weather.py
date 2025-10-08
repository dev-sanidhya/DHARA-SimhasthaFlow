from __future__ import annotations

import os
from typing import Dict, Optional
import asyncio
import httpx


class WeatherService:
    def __init__(self, lat: float = 23.1765, lon: float = 75.7849) -> None:
        self.lat = lat
        self.lon = lon
        self._client = httpx.AsyncClient(timeout=10.0)
        self._last: Optional[Dict] = None
        self._lock = asyncio.Lock()

    async def get_current(self) -> Dict:
        async with self._lock:
            w = await self._fetch()
            self._last = w or self._last
            return self._last or {"temperature": 35.0, "humidity": 40}

    async def _fetch(self) -> Optional[Dict]:
        # Try OpenWeatherMap if key present
        api_key = os.getenv("OWM_API_KEY")
        if api_key:
            try:
                url = (
                    f"https://api.openweathermap.org/data/2.5/weather?lat={self.lat}&lon={self.lon}"
                    f"&appid={api_key}&units=metric"
                )
                r = await self._client.get(url)
                if r.status_code == 200:
                    j = r.json()
                    main = j.get("main", {})
                    return {
                        "temperature": float(main.get("temp", 35.0)),
                        "humidity": float(main.get("humidity", 40.0)),
                        "source": "openweathermap",
                    }
            except Exception:
                pass
        # Fallback to Open‑Meteo (no key)
        try:
            url = (
                f"https://api.open-meteo.com/v1/forecast?latitude={self.lat}&longitude={self.lon}"
                f"&current=temperature_2m,relative_humidity_2m"
            )
            r = await self._client.get(url)
            if r.status_code == 200:
                j = r.json()
                c = j.get("current", {})
                return {
                    "temperature": float(c.get("temperature_2m", 35.0)),
                    "humidity": float(c.get("relative_humidity_2m", 40.0)),
                    "source": "open-meteo",
                }
        except Exception:
            pass
        return None

