# Dhara Synthetic Data System - Live Dashboard Implementation

## Overview
We've implemented a comprehensive synthetic data generation system that brings the Dhara dashboard to life with realistic, varied, and continuously updating data. This system simulates real-world crowd management scenarios with detailed events, incidents, metrics, and activities.

## What's Been Implemented

### 1. Backend Synthetic Data Engine (`Backend/app/synthetic_data.py`)

#### **Activity Feed Generator**
Generates realistic activity streams across 8 different categories:
- **Route calculations**: Pilgrim, VIP, emergency, and accessible route events
- **Zone status changes**: Capacity alerts, density shifts, status transitions
- **Volunteer deployments**: Individual and team assignments
- **Incident reports**: Medical emergencies, lost persons, accessibility requests
- **Facility updates**: Water stations, medical posts, rest areas
- **Alert triggers**: Heat advisories, crowd surges, route diversions
- **System actions**: Auto-rerouting, model updates, health checks
- **User actions**: Admin triggers, config changes, reports

**Features:**
- 50 pre-seeded activities with staggered timestamps (0-120 minutes ago)
- Contextual data with proper locations, zones, and severity levels
- Human-readable "time ago" formatting
- Automatic activity generation every 10 seconds (20% probability)
- Rolling buffer of last 200 activities

#### **Incident Generator**
Creates detailed emergency incidents across 8 types:
- Medical emergencies (cardiac, breathing, dehydration)
- Lost persons (children, elderly with dementia)
- Crowd control (surges, queue management)
- Accessibility assistance (wheelchair support, ramps)
- Infrastructure issues (barriers, lighting, water supply)
- Security concerns (suspicious packages, unauthorized access)
- Heat exhaustion cases
- Minor injuries

**Features:**
- 15 pre-seeded incidents with realistic timestamps
- Severity-based status progression (active → responding → resolved)
- Responder assignment based on severity level
- Response time estimates and resolution tracking
- Reporter information (volunteers, pilgrims, staff, sensors)
- Auto-generation of new incidents (5% probability every 10 seconds)
- Rolling buffer of last 100 incidents

#### **System Metrics Generator**
Tracks 14 real-time metrics with intelligent variations:
- **Crowd Metrics**: Active pilgrims (varies by time of day)
- **Zone Metrics**: Critical zones, active routes
- **Volunteer Metrics**: Active, available, total, utilization percentage
- **Response Metrics**: Response time (seconds/minutes)
- **System Performance**: Load percentage, API requests/min, WebSocket connections
- **Database Performance**: Queries/sec, cache hit rate
- **Incident Tracking**: Active incidents, resolved today

**Features:**
- Time-of-day realistic variations (morning/evening peaks, night lulls)
- Gradual metric drift to simulate real-world changes
- Historical trend tracking (last 100 data points)
- Derived metrics calculation (utilization rates, converted time units)

### 2. New Backend API Endpoints

#### Activity Feed
```
GET /api/activity/feed?limit=20
```
Returns recent activity stream with detailed metadata.

#### Live Incidents
```
GET /api/incidents/live?limit=20&status=active
```
Returns detailed incident data with responder information, ETAs, and resolution tracking.

```
POST /api/incidents/{incident_id}/update
Body: { "status": "resolved" }
```
Update incident status (active → responding → resolved).

#### System Metrics
```
GET /api/metrics/current
```
Returns current snapshot of all system metrics.

```
GET /api/metrics/trend/{metric_name}?points=20
```
Returns historical trend data for specific metric.

#### Dashboard Summary
```
GET /api/dashboard/summary
```
Comprehensive dashboard snapshot combining:
- Current metrics
- Incident counts (active, responding, total)
- Zone statistics (safe/moderate/critical breakdown)
- Recent activities (last 5)
- Timestamp

### 3. Live Update Mechanism

#### Background Task (`_synthetic_data_update_loop`)
Runs continuously every 10 seconds:
1. **Activity Generation** (20% probability): Creates and broadcasts new activity via WebSocket
2. **Incident Generation** (5% probability): Creates new incident, broadcasts via WebSocket, records internally
3. **Metrics Update** (100% always): Calculates fresh metrics, broadcasts via WebSocket

#### WebSocket Message Types
- **`activity_update`**: New activity events
- **`incident_alert`**: New or updated incidents
- **`metrics_update`**: Updated system metrics (every 10 seconds)

### 4. Frontend Integration

#### Updated Components

**`StatsGrid.tsx`**
- Fetches live metrics from `/api/metrics/current`
- Subscribes to `metrics_update` WebSocket messages
- Calculates and displays trends (up/down/neutral)
- Shows change deltas compared to previous metrics
- Intelligent trend display (fewer critical zones = better)
- Smooth loading skeleton states

**`EmergencyAlerts.tsx`**
- Fetches initial incidents from `/api/incidents/live`
- Subscribes to `incident_alert` WebSocket messages
- Displays detailed incident information:
  - Type, title, description
  - Location and coordinates
  - Severity (critical/high/medium/low) with color coding
  - Status (active/responding/resolved) with icons
  - Responder counts and ETAs
  - Reporter information and notes
- Real-time incident prepending (newest at top)
- Maximum 10 displayed incidents
- Empty state for when all is clear

**`Index.tsx` (Dashboard Page)**
- Fetches comprehensive dashboard summary
- Subscribes to `metrics_update` for live data
- Live volunteer counts (active + available)
- Live system load percentage
- Live WebSocket connection count
- Formatted number display (1.2M, 847K, etc.)

**`WebSocket Library` (`lib/ws.ts`)**
- Auto-subscribes to all channels on connection: `zones`, `routes`, `incidents`, `system`, `all`
- Enables comprehensive real-time updates across entire dashboard

**`API Library` (`lib/api.ts`)**
- TypeScript interfaces for all new data types:
  - `Activity`
  - `LiveIncident`
  - `SystemMetrics`
  - `DashboardSummary`
- Type-safe API functions for all new endpoints

## Data Realism Features

### Contextual Intelligence
- **Location Variety**: 8 zones, 8 specific locations (gates, posts, kiosks)
- **Personnel Names**: 12 Indian volunteer names for authenticity
- **Severity Weighting**: Medical emergencies skew critical, accessibility requests skew medium/low
- **Status Progression**: Incidents naturally progress from active → responding → resolved based on age

### Time-Based Variation
- **Pilgrim Crowds**:
  - 4-8 AM (morning prayers): 1.3-1.6x base
  - 9-5 PM (midday): 0.8-1.1x base
  - 6-10 PM (evening aarti): 1.2-1.5x base
  - 11 PM-3 AM (night): 0.3-0.6x base

### Temporal Awareness
- "Just now", "5 mins ago", "2 hours ago", "3 days ago" formatting
- Incident aging affects status likelihood
- Older incidents more likely resolved

### Probability-Based Generation
- **Activities**: 20% chance every 10s → avg 1 new activity per minute
- **Incidents**: 5% chance every 10s → avg 1 new incident every 3-4 minutes
- **Metrics**: Always updates for smooth dashboard experience

## Dashboard Live Experience

### What Users See
1. **Stats Grid**: 6 metric cards updating every 10 seconds with trend arrows
2. **Emergency Alerts**: Live incident feed with newest incidents appearing at top
3. **Activity Stream**: (Ready for future Activity Feed component)
4. **Zone Status**: Already implemented, now enhanced with synthetic data context
5. **Bottom Metrics**: Live volunteer counts, system load, connection stats

### Visual Feedback
- **Trend Indicators**: Green ↑ (improving), Red ↓ (worsening), Gray → (stable)
- **Severity Colors**: Critical (red), High (orange), Medium (yellow), Low (blue)
- **Status Badges**: Active (red), Responding (yellow), Resolved (green)
- **Loading States**: Pulse animations during initial fetch
- **Empty States**: Friendly "all clear" message when no incidents

### Update Frequency
- **Zone densities**: Every 2 seconds (existing)
- **System metrics**: Every 10 seconds (new)
- **Activities**: Random, avg ~1/minute (new)
- **Incidents**: Random, avg ~1 per 3-4 min (new)
- **Routes**: Every 10 seconds for active routes (existing)

## Technical Architecture

### Data Flow
```
Synthetic Data Generators (in-memory singletons)
    ↓
Background Update Loop (every 10s)
    ↓
WebSocket Broadcast (to all connected clients)
    ↓
Frontend Components (React state updates)
    ↓
Live Dashboard UI
```

### Memory Management
- **Activities**: Rolling buffer, max 200 items
- **Incidents**: Rolling buffer, max 100 items
- **Metrics History**: Last 100 data points per metric
- Automatic cleanup prevents memory growth

### Scalability Considerations
- All data generation happens in memory (no DB load)
- WebSocket broadcasts are non-blocking
- Frontend limits display to top 10-20 items per component
- Singleton pattern ensures single source of truth

## Demo Workflow

1. **Start Backend**: `python -m uvicorn Backend.app.main:app --reload --port 8000`
2. **Start Frontend**: `cd Frontend && npm run dev`
3. **Open Dashboard**: Navigate to `http://localhost:5173`
4. **Watch Live Data**:
   - Stats Grid updating every 10 seconds
   - Incident alerts appearing randomly
   - Trend arrows changing direction
   - Volunteer counts fluctuating
5. **Trigger Scenarios**: Use Simulation Console to add crisis events
6. **Observe Integration**: Scenarios → Incidents → Volunteer assignments → Activity feed

## Future Enhancements

### Immediate Additions
- **Activity Feed Component**: Dedicated scrollable feed of recent activities
- **Metric Trend Charts**: Mini sparklines showing last 20 data points
- **Incident Map Overlay**: Plot incident locations on MapOverview
- **Volunteer Dashboard**: Real-time volunteer assignment tracking

### Advanced Features
- **Incident Resolution Actions**: Click-to-resolve with confirmation
- **Activity Filtering**: Filter by type, zone, severity
- **Export/Download**: CSV export of incidents and activities
- **Custom Alerts**: User-configurable alert thresholds
- **Historical Playback**: Replay past incidents and responses

## Benefits

### For Hackathon Demo
- **Immediate Visual Impact**: Dashboard comes alive within seconds
- **Realistic Simulation**: Data feels authentic with proper context
- **Continuous Interest**: New events keep demo engaging
- **Scenario Integration**: Works seamlessly with manual scenario triggers
- **Professional Polish**: Type-safe, well-structured, production-quality code

### For Development
- **No External Dependencies**: Works entirely in-memory
- **Instant Testing**: No need to wait for real events
- **Reproducible**: Consistent data patterns for debugging
- **Extensible**: Easy to add new event types or metrics
- **Documented**: Clear interfaces and TypeScript types

## Testing the System

### Backend Endpoints
```bash
# Activity feed
curl http://localhost:8000/api/activity/feed?limit=5

# Live incidents
curl http://localhost:8000/api/incidents/live?limit=5

# Current metrics
curl http://localhost:8000/api/metrics/current

# Dashboard summary
curl http://localhost:8000/api/dashboard/summary

# Metric trend
curl http://localhost:8000/api/metrics/trend/active_pilgrims?points=10
```

### WebSocket Connection
```javascript
// Browser console
const ws = new WebSocket('ws://localhost:8000/ws');
ws.onmessage = (e) => console.log(JSON.parse(e.data));
ws.send(JSON.stringify({type: 'subscribe', subscriptions: ['system', 'incidents']}));
```

## Summary

We've created a **living, breathing dashboard** with:
- **500+ lines of synthetic data generation logic**
- **5 new API endpoints** for dashboard data
- **3 enhanced frontend components** with live updates
- **3 WebSocket message types** for real-time streaming
- **Realistic data** across activities, incidents, and metrics
- **Automatic updates** every 10 seconds
- **Time-aware variations** mimicking real-world patterns
- **Professional TypeScript integration** with type safety

The dashboard now showcases the full potential of the Dhara system with continuous, realistic updates that demonstrate real-time crowd management capabilities for the Simhastha 2028 Kumbh Mela.
