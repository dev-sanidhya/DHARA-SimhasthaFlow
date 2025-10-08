from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Tuple
import math
import random
import numpy as np
from datetime import datetime, timedelta, timezone


Coord = Tuple[float, float]


def generate_historical(zone_type: str, days: int = 14) -> List[Dict]:
    """Synthetic historical data for ML training.
    zone_type: 'temple'|'ghat'|'other' to shape patterns
    """
    rows: List[Dict] = []
    now = datetime.now(timezone.utc)
    base = 5000 if zone_type == 'other' else (15000 if zone_type == 'temple' else 10000)
    for d in range(days):
        date = now - timedelta(days=d)
        for hour in range(24):
            # time-of-day profile
            if zone_type == 'temple':
                if 4 <= hour <= 8:
                    mult = random.uniform(1.5, 2.2)
                elif 18 <= hour <= 22:
                    mult = random.uniform(1.3, 1.9)
                elif 9 <= hour <= 17:
                    mult = random.uniform(0.6, 1.0)
                else:
                    mult = random.uniform(0.2, 0.6)
            elif zone_type == 'ghat':
                if 4 <= hour <= 10:
                    mult = random.uniform(1.6, 2.3)
                elif 16 <= hour <= 19:
                    mult = random.uniform(1.2, 1.7)
                else:
                    mult = random.uniform(0.4, 1.1)
            else:
                mult = random.uniform(0.5, 1.4)

            temp = random.uniform(20, 45)
            if temp > 42:
                mult *= 0.85
            weekend = 1 if date.weekday() >= 5 else 0
            if weekend:
                mult *= 1.1
            # festival chance
            if random.random() < 0.04:
                mult *= random.uniform(1.8, 3.0)
            crowd = int(base * mult)
            rows.append({
                'timestamp': date.replace(hour=hour, minute=0, second=0, microsecond=0).isoformat().replace('+00:00','Z'),
                'hour': hour,
                'weekend': weekend,
                'temperature': temp,
                'crowd_density': crowd,
            })
    return rows


def _features(hour: int, weekend: int, temperature: float) -> np.ndarray:
    # hour as cyclical, plus weekend, temp
    sin_h = math.sin(2*math.pi*hour/24)
    cos_h = math.cos(2*math.pi*hour/24)
    return np.array([1.0, sin_h, cos_h, float(weekend), float(temperature)])


@dataclass
class LinRegModel:
    coef: np.ndarray  # shape (5,)

    def predict_one(self, hour: int, weekend: int, temperature: float) -> float:
        x = _features(hour, weekend, temperature)
        return float(x @ self.coef)


class ZonePredictor:
    def __init__(self) -> None:
        self.models: Dict[str, LinRegModel] = {}
        self.zone_types: Dict[str, str] = {}  # zone_id -> type

    def set_zone_type(self, zone_id: str, zone_type: str) -> None:
        self.zone_types[zone_id] = zone_type

    def train(self, zone_id: str, rows: List[Dict]) -> Dict:
        # build X, y from rows
        X_list = []
        y_list = []
        for r in rows:
            X_list.append(_features(int(r['hour']), int(r['weekend']), float(r['temperature'])))
            y_list.append(float(r['crowd_density']))
        X = np.vstack(X_list)
        y = np.array(y_list)
        # closed-form solution: coef = (X^T X)^-1 X^T y (with ridge for stability)
        lam = 1e-3
        XtX = X.T @ X + lam * np.eye(X.shape[1])
        Xty = X.T @ y
        coef = np.linalg.solve(XtX, Xty)
        self.models[zone_id] = LinRegModel(coef=coef)
        # quick rmse on training (demo)
        preds = X @ coef
        rmse = float(np.sqrt(np.mean((preds - y)**2)))
        return { 'ok': True, 'rmse': rmse }

    def forecast(self, zone_id: str, steps: int = 12, step_minutes: int = 10) -> List[Dict]:
        now = datetime.now(timezone.utc)
        model = self.models.get(zone_id)
        out: List[Dict] = []
        for i in range(1, steps+1):
            t = now + timedelta(minutes=i*step_minutes)
            hour = t.hour
            weekend = 1 if t.weekday() >= 5 else 0
            # assume temp varies mildly; demo constant mid 35
            temp = 35.0
            if model:
                yhat = model.predict_one(hour, weekend, temp)
                val = max(0, int(yhat))
            else:
                # fallback linear baseline
                base = 8000.0
                sin_h = math.sin(2*math.pi*hour/24)
                cos_h = math.cos(2*math.pi*hour/24)
                val = int(base * (1+0.2*sin_h+0.1*cos_h) * (1.1 if weekend else 1.0))
            out.append({
                'timestamp': t.replace(microsecond=0).isoformat().replace('+00:00','Z'),
                'crowd_density': val,
            })
        return out

