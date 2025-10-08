"""
Comprehensive Synthetic Data Generator for Dhara Dashboard
Generates realistic, varied data for:
- Live activity feed
- Incidents and emergencies
- Volunteer activities
- System metrics
- Route usage statistics
- Facility statuses
"""
from __future__ import annotations

import random
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Any
from dataclasses import dataclass, asdict
import time


def _now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace('+00:00', 'Z')


def _time_ago(minutes: int) -> str:
    """Generate human-readable time ago string"""
    if minutes < 1:
        return "Just now"
    elif minutes < 60:
        return f"{minutes} min{'s' if minutes != 1 else ''} ago"
    elif minutes < 1440:
        hours = minutes // 60
        return f"{hours} hour{'s' if hours != 1 else ''} ago"
    else:
        days = minutes // 1440
        return f"{days} day{'s' if days != 1 else ''} ago"


# ============================================================================
# ACTIVITY FEED DATA
# ============================================================================

ACTIVITY_TYPES = [
    "route_calculation",
    "zone_status_change",
    "volunteer_deployment",
    "incident_report",
    "facility_update",
    "alert_triggered",
    "system_action",
    "user_action",
]

ACTIVITY_TEMPLATES = {
    "route_calculation": [
        "Pilgrim route calculated from {from_loc} to {to_loc}",
        "Emergency route optimized for ambulance access to {to_loc}",
        "VIP corridor secured from {from_loc} to {to_loc}",
        "Accessible route with ramps planned to {to_loc}",
        "Alternative route suggested due to crowd at {from_loc}",
    ],
    "zone_status_change": [
        "{zone} status changed from {old_status} to {new_status}",
        "{zone} reached {percentage}% capacity",
        "{zone} crowd density increased by {change}%",
        "{zone} cooling down, status improving",
        "Alert: {zone} approaching critical threshold",
    ],
    "volunteer_deployment": [
        "{count} volunteers deployed to {zone}",
        "Volunteer {name} assigned to assist at {zone}",
        "Medical volunteer team dispatched to {location}",
        "Accessibility specialist deployed to {zone}",
        "Volunteer {name} completed assignment at {zone}",
    ],
    "incident_report": [
        "Medical emergency reported at {location}",
        "Lost child case opened at {location}",
        "Minor injury treated at {location}",
        "Accessibility assistance provided at {location}",
        "Heat exhaustion case at {location}",
    ],
    "facility_update": [
        "Water station refilled at {location}",
        "Medical aid post restocked at {location}",
        "Portable toilet serviced at {location}",
        "Rest area capacity increased at {location}",
        "Shade tent erected at {location}",
    ],
    "alert_triggered": [
        "Heat advisory issued for {zone}",
        "Crowd surge detected at {zone}",
        "Route diversion activated for {zone}",
        "Emergency protocol activated at {zone}",
        "Weather alert: {condition} expected",
    ],
    "system_action": [
        "Auto-rerouting {count} active routes",
        "Predictive model updated for {zone}",
        "System health check completed - all green",
        "Database backup completed successfully",
        "Real-time sync with {count} connected clients",
    ],
    "user_action": [
        "Admin triggered scenario: {scenario}",
        "Configuration updated: {setting}",
        "Report generated for {zone}",
        "Forecast requested for {zone}",
        "Route comparison performed",
    ],
}

ZONE_NAMES = [
    "Mahakaleshwar Temple",
    "Ramghat Main",
    "Harsiddhi Temple", 
    "Kal Bhairav",
    "Shipra River North",
    "Freeganj Market",
    "Station Road",
    "VIP Corridor A",
]

LOCATION_NAMES = [
    "Ramghat Gate 3",
    "Temple Entrance 1",
    "Main Procession Route",
    "Medical Aid Post 4",
    "Water Station 7",
    "Rest Area B",
    "Parking Zone 2",
    "Information Kiosk 5",
]

VOLUNTEER_NAMES = [
    "Rajesh Kumar", "Priya Sharma", "Amit Patel", "Sunita Gupta",
    "Vikram Singh", "Anjali Verma", "Rahul Joshi", "Kavita Rao",
    "Sanjay Mehta", "Pooja Desai", "Arjun Reddy", "Sneha Kapoor",
]


class ActivityFeedGenerator:
    def __init__(self):
        self.activities: List[Dict[str, Any]] = []
        self.activity_counter = 0
        self._seed_initial_activities()
    
    def _seed_initial_activities(self):
        """Generate initial 50 activities with varied timestamps"""
        for i in range(50):
            # Stagger timestamps from 0 to 120 minutes ago
            minutes_ago = random.randint(0, 120)
            self.activities.append(self._generate_activity(minutes_ago))
        self.activities.sort(key=lambda x: x['timestamp'], reverse=True)
    
    def _generate_activity(self, minutes_ago: int = 0) -> Dict[str, Any]:
        """Generate a single activity"""
        self.activity_counter += 1
        activity_type = random.choice(ACTIVITY_TYPES)
        template = random.choice(ACTIVITY_TEMPLATES[activity_type])
        
        # Generate contextual data
        zone = random.choice(ZONE_NAMES)
        location = random.choice(LOCATION_NAMES)
        
        description = template.format(
            zone=zone,
            location=location,
            from_loc=random.choice(LOCATION_NAMES),
            to_loc=random.choice(LOCATION_NAMES),
            old_status=random.choice(["safe", "moderate"]),
            new_status=random.choice(["moderate", "critical"]),
            percentage=random.randint(65, 95),
            change=random.randint(5, 25),
            count=random.randint(1, 5),
            name=random.choice(VOLUNTEER_NAMES),
            scenario=random.choice(["Crowd Overflow", "VIP Movement", "Heat Emergency"]),
            setting=random.choice(["Alert Threshold", "Route Weights", "Volunteer Count"]),
            condition=random.choice(["Heavy Rain", "Heat Wave", "Dust Storm"]),
        )
        
        timestamp = datetime.now(timezone.utc) - timedelta(minutes=minutes_ago)
        
        # Determine severity/priority
        severity_map = {
            "incident_report": "high",
            "alert_triggered": "critical",
            "zone_status_change": "medium",
            "volunteer_deployment": "medium",
        }
        severity = severity_map.get(activity_type, "low")
        
        return {
            "id": f"activity_{self.activity_counter}_{int(time.time())}",
            "type": activity_type,
            "description": description,
            "timestamp": timestamp.isoformat().replace('+00:00', 'Z'),
            "time_ago": _time_ago(minutes_ago),
            "severity": severity,
            "zone": zone if random.random() > 0.3 else None,
            "metadata": {
                "source": random.choice(["system", "volunteer", "sensor", "admin"]),
                "related_entities": random.randint(0, 3),
            }
        }
    
    def get_recent(self, limit: int = 20) -> List[Dict[str, Any]]:
        """Get recent activities"""
        return self.activities[:limit]
    
    def add_new_activity(self) -> Dict[str, Any]:
        """Generate and add a new activity"""
        activity = self._generate_activity(minutes_ago=0)
        self.activities.insert(0, activity)
        # Keep only last 200 activities
        if len(self.activities) > 200:
            self.activities = self.activities[:200]
        return activity


# ============================================================================
# INCIDENT DATA
# ============================================================================

INCIDENT_TYPES = [
    "medical_emergency",
    "lost_person",
    "crowd_control",
    "accessibility_assistance",
    "infrastructure_issue",
    "security_concern",
    "heat_exhaustion",
    "minor_injury",
]

INCIDENT_DETAILS = {
    "medical_emergency": [
        "Elderly pilgrim experiencing chest pain",
        "Cardiac emergency - ambulance requested",
        "Breathing difficulty reported",
        "Diabetic emergency - insulin needed",
        "Severe dehydration case",
    ],
    "lost_person": [
        "Child separated from family",
        "Elderly person with dementia missing",
        "Group member lost in crowd",
        "Minor unaccompanied at gate",
    ],
    "crowd_control": [
        "Excessive crowding at temple gate",
        "Queue management required",
        "Crowd surge detected",
        "Pilgrim flow disrupted",
    ],
    "accessibility_assistance": [
        "Wheelchair user needs assistance",
        "Elderly pilgrim requires support",
        "Portable ramp deployment needed",
        "Accessible route guidance requested",
    ],
    "infrastructure_issue": [
        "Barrier collapse reported",
        "Lighting failure in zone",
        "Water supply interruption",
        "Signage damaged or missing",
    ],
    "security_concern": [
        "Suspicious package reported",
        "Unauthorized person in VIP area",
        "Minor altercation between pilgrims",
        "Lost valuables reported",
    ],
    "heat_exhaustion": [
        "Pilgrim overcome by heat",
        "Multiple heat fatigue cases",
        "Shade and water urgently needed",
        "Cool down area requested",
    ],
    "minor_injury": [
        "Slip and fall injury",
        "Minor cut requiring first aid",
        "Ankle sprain reported",
        "Bruise from crowd jostling",
    ],
}


class IncidentGenerator:
    def __init__(self):
        self.incidents: List[Dict[str, Any]] = []
        self.incident_counter = 0
        self._seed_initial_incidents()
    
    def _seed_initial_incidents(self):
        """Generate initial incidents"""
        for i in range(15):
            minutes_ago = random.randint(5, 180)
            self.incidents.append(self._generate_incident(minutes_ago))
        self.incidents.sort(key=lambda x: x['timestamp'], reverse=True)
    
    def _generate_incident(self, minutes_ago: int = 0) -> Dict[str, Any]:
        """Generate a single incident"""
        self.incident_counter += 1
        incident_type = random.choice(INCIDENT_TYPES)
        description = random.choice(INCIDENT_DETAILS[incident_type])
        location = random.choice(LOCATION_NAMES)
        
        # Determine severity
        severity_weights = {
            "medical_emergency": ["critical"] * 6 + ["high"] * 4,
            "lost_person": ["high"] * 7 + ["medium"] * 3,
            "crowd_control": ["high"] * 5 + ["medium"] * 5,
            "heat_exhaustion": ["high"] * 6 + ["medium"] * 4,
            "security_concern": ["critical"] * 3 + ["high"] * 7,
            "accessibility_assistance": ["medium"] * 7 + ["low"] * 3,
            "infrastructure_issue": ["medium"] * 6 + ["low"] * 4,
            "minor_injury": ["medium"] * 5 + ["low"] * 5,
        }
        severity = random.choice(severity_weights.get(incident_type, ["medium"]))
        
        # Determine status
        if minutes_ago < 5:
            status = "active"
        elif minutes_ago < 20:
            status = random.choice(["active", "responding", "responding"])
        elif minutes_ago < 60:
            status = random.choice(["responding", "resolved"])
        else:
            status = random.choice(["resolved"] * 8 + ["responding"] * 2)
        
        # Responder count based on severity
        responder_count = {
            "critical": random.randint(3, 6),
            "high": random.randint(2, 4),
            "medium": random.randint(1, 3),
            "low": random.randint(0, 2),
        }[severity]
        
        timestamp = datetime.now(timezone.utc) - timedelta(minutes=minutes_ago)
        
        # Calculate response/resolution time
        if status == "resolved":
            resolution_time = random.randint(3, 15)
        else:
            resolution_time = None
        
        return {
            "id": f"incident_{self.incident_counter}_{int(time.time())}",
            "type": incident_type,
            "title": incident_type.replace('_', ' ').title(),
            "description": description,
            "location": location,
            "coordinates": [
                round(75.7849 + random.uniform(-0.01, 0.01), 6),
                round(23.1765 + random.uniform(-0.01, 0.01), 6)
            ],
            "severity": severity,
            "status": status,
            "timestamp": timestamp.isoformat().replace('+00:00', 'Z'),
            "time_ago": _time_ago(minutes_ago),
            "responders_assigned": responder_count if status != "resolved" else 0,
            "responders_en_route": random.randint(0, responder_count) if status == "responding" else 0,
            "estimated_response_time": f"{random.randint(2, 8)} min" if status == "active" else None,
            "resolution_time_min": resolution_time,
            "reporter": {
                "name": random.choice(VOLUNTEER_NAMES) if random.random() > 0.3 else "Anonymous",
                "type": random.choice(["volunteer", "pilgrim", "staff", "sensor"]),
            },
            "notes": random.choice([
                "Ambulance requested",
                "Additional support needed",
                "Situation under control",
                "Monitoring closely",
                None, None
            ])
        }
    
    def get_recent(self, limit: int = 20, status_filter: str = None) -> List[Dict[str, Any]]:
        """Get recent incidents with optional status filter"""
        incidents = self.incidents
        if status_filter:
            incidents = [i for i in incidents if i['status'] == status_filter]
        return incidents[:limit]
    
    def add_new_incident(self) -> Dict[str, Any]:
        """Generate and add a new incident"""
        incident = self._generate_incident(minutes_ago=0)
        self.incidents.insert(0, incident)
        if len(self.incidents) > 100:
            self.incidents = self.incidents[:100]
        return incident
    
    def update_incident_status(self, incident_id: str, new_status: str):
        """Update an incident's status"""
        for incident in self.incidents:
            if incident['id'] == incident_id:
                incident['status'] = new_status
                if new_status == "resolved":
                    incident['resolution_time_min'] = random.randint(5, 30)
                break


# ============================================================================
# SYSTEM METRICS
# ============================================================================

class SystemMetricsGenerator:
    def __init__(self):
        self.base_metrics = {
            "active_pilgrims": 847000,
            "active_routes": 24,
            "critical_zones": 3,
            "accessibility_aids": 156,
            "response_time_seconds": 138,  # 2.3 minutes
            "system_load_percent": 67,
            "volunteers_active": 287,
            "volunteers_available": 143,
            "incidents_active": 8,
            "incidents_resolved_today": 142,
            "api_requests_per_min": 1247,
            "websocket_connections": 89,
            "database_queries_per_sec": 234,
            "cache_hit_rate": 87.3,
        }
        self.history: List[Dict[str, Any]] = []
    
    def get_current_metrics(self) -> Dict[str, Any]:
        """Get current metrics with slight random variations"""
        metrics = self.base_metrics.copy()
        
        # Add realistic variations
        hour = datetime.now().hour
        
        # Pilgrim count varies by time of day
        if 4 <= hour <= 8:  # Morning peak
            metrics["active_pilgrims"] = int(metrics["active_pilgrims"] * random.uniform(1.3, 1.6))
        elif 18 <= hour <= 22:  # Evening peak
            metrics["active_pilgrims"] = int(metrics["active_pilgrims"] * random.uniform(1.2, 1.5))
        elif 9 <= hour <= 17:  # Midday
            metrics["active_pilgrims"] = int(metrics["active_pilgrims"] * random.uniform(0.8, 1.1))
        else:  # Night
            metrics["active_pilgrims"] = int(metrics["active_pilgrims"] * random.uniform(0.3, 0.6))
        
        # Small random variations
        metrics["active_routes"] = max(15, metrics["active_routes"] + random.randint(-3, 5))
        metrics["critical_zones"] = max(0, min(5, metrics["critical_zones"] + random.randint(-1, 1)))
        metrics["accessibility_aids"] = max(100, metrics["accessibility_aids"] + random.randint(-5, 10))
        metrics["response_time_seconds"] = max(60, metrics["response_time_seconds"] + random.randint(-20, 30))
        metrics["system_load_percent"] = max(40, min(95, metrics["system_load_percent"] + random.randint(-5, 8)))
        metrics["volunteers_active"] = max(200, metrics["volunteers_active"] + random.randint(-15, 20))
        metrics["volunteers_available"] = max(50, metrics["volunteers_available"] + random.randint(-10, 15))
        
        # Calculate derived metrics
        metrics["response_time_min"] = round(metrics["response_time_seconds"] / 60, 1)
        metrics["volunteers_total"] = metrics["volunteers_active"] + metrics["volunteers_available"]
        metrics["volunteers_utilization"] = round(
            (metrics["volunteers_active"] / metrics["volunteers_total"]) * 100, 1
        )
        
        # Add timestamp
        metrics["timestamp"] = _now_iso()
        
        # Store in history
        self.history.append(metrics)
        if len(self.history) > 100:
            self.history = self.history[-100:]
        
        # Update base for next call (gradual drift)
        for key in ["active_pilgrims", "volunteers_active"]:
            self.base_metrics[key] = metrics[key]
        
        return metrics
    
    def get_trend_data(self, metric_name: str, points: int = 20) -> List[Dict[str, Any]]:
        """Get historical trend for a specific metric"""
        if not self.history:
            return []
        
        recent = self.history[-points:]
        return [
            {
                "timestamp": h["timestamp"],
                "value": h.get(metric_name, 0)
            }
            for h in recent
        ]


# ============================================================================
# SINGLETON INSTANCES
# ============================================================================

_activity_feed = ActivityFeedGenerator()
_incident_gen = IncidentGenerator()
_metrics_gen = SystemMetricsGenerator()


def get_activity_feed() -> ActivityFeedGenerator:
    return _activity_feed


def get_incident_generator() -> IncidentGenerator:
    return _incident_gen


def get_metrics_generator() -> SystemMetricsGenerator:
    return _metrics_gen
