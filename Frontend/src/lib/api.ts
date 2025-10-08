import { API_BASE } from "./config";

export type ZoneStatus = "safe" | "moderate" | "critical";

export interface ZoneSummary {
  zone_id: string;
  name: string;
  status: ZoneStatus;
  current_density: number;
  percentage_full: number;
  last_updated: string;
}

export async function getZones(): Promise<{ zones: ZoneSummary[] }> {
  const res = await fetch(`${API_BASE}/api/zones`);
  if (!res.ok) throw new Error(`Failed to load zones: ${res.status}`);
  return res.json();
}

export type RouteType = "pilgrim" | "vip" | "accessible" | "emergency";

export interface RouteCalculateRequest {
  start: [number, number]; // [lon,lat]
  end: [number, number];
  type: RouteType;
  preferences?: { require_water_stops?: boolean };
}

export interface RouteResponse {
  route_id: string;
  type: RouteType | string;
  waypoints: [number, number][];
  distance_m: number;
  estimated_time_min: number;
  difficulty_level?: string;
  facilities?: { type: string; location: [number, number]; distance_from_route?: number }[];
  zone_alerts?: string[];
}

export async function calculateRoute(req: RouteCalculateRequest): Promise<RouteResponse> {
  const res = await fetch(`${API_BASE}/api/routes/calculate`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(req),
  });
  if (!res.ok) throw new Error(`Route calc failed: ${res.status}`);
  return res.json();
}

export async function triggerScenario(id: string): Promise<{ status: string; scenario_id: string } | { error: any } > {
  const res = await fetch(`${API_BASE}/api/scenario/${id}`, { method: 'POST' });
  if (!res.ok) throw new Error(`Scenario trigger failed: ${res.status}`);
  return res.json();
}

export interface VolunteerDoc { id: string; location: [number, number]; status: string }

export async function getAvailableVolunteers(): Promise<{ volunteers: VolunteerDoc[] }>{
  const res = await fetch(`${API_BASE}/api/volunteers/available`);
  if (!res.ok) throw new Error(`Failed volunteers: ${res.status}`);
  return res.json();
}

export interface ZoneForecastPoint { timestamp: string; crowd_density: number }
export async function getZoneForecast(zoneId: string, steps = 12, stepMinutes = 10): Promise<{ zone_id: string; points: ZoneForecastPoint[] }>{
  const res = await fetch(`${API_BASE}/api/zones/${zoneId}/forecast?steps=${steps}&step_minutes=${stepMinutes}`);
  if (!res.ok) throw new Error(`Failed forecast: ${res.status}`);
  return res.json();
}

export interface ZoneSuggestion { type: string; reason: string; effective_from?: string | null }
export async function getZoneSuggestions(zoneId: string, steps = 12, stepMinutes = 10): Promise<{ zone_id: string; suggestions: ZoneSuggestion[] }>{
  const res = await fetch(`${API_BASE}/api/zones/${zoneId}/suggestions?steps=${steps}&step_minutes=${stepMinutes}`);
  if (!res.ok) throw new Error(`Failed suggestions: ${res.status}`);
  return res.json();
}

export interface RecentIncident { type: string; data: any; received_at: string }
export async function getRecentIncidents(limit = 20): Promise<{ incidents: RecentIncident[] }>{
  const res = await fetch(`${API_BASE}/api/incidents/recent?limit=${limit}`);
  if (!res.ok) throw new Error(`Failed recent incidents: ${res.status}`);
  return res.json();
}

// ============================================================================
// SYNTHETIC DATA / DASHBOARD APIs
// ============================================================================

export interface Activity {
  id: string;
  type: string;
  description: string;
  timestamp: string;
  time_ago: string;
  severity: string;
  zone?: string | null;
  metadata: {
    source: string;
    related_entities: number;
  };
}

export async function getActivityFeed(limit = 20): Promise<{ activities: Activity[]; count: number }> {
  const res = await fetch(`${API_BASE}/api/activity/feed?limit=${limit}`);
  if (!res.ok) throw new Error(`Failed activity feed: ${res.status}`);
  return res.json();
}

export interface LiveIncident {
  id: string;
  type: string;
  title: string;
  description: string;
  location: string;
  coordinates: [number, number];
  severity: string;
  status: string;
  timestamp: string;
  time_ago: string;
  responders_assigned: number;
  responders_en_route: number;
  estimated_response_time: string | null;
  resolution_time_min: number | null;
  reporter: {
    name: string;
    type: string;
  };
  notes: string | null;
}

export async function getLiveIncidents(limit = 20, status?: string): Promise<{ incidents: LiveIncident[]; count: number }> {
  let url = `${API_BASE}/api/incidents/live?limit=${limit}`;
  if (status) url += `&status=${status}`;
  const res = await fetch(url);
  if (!res.ok) throw new Error(`Failed live incidents: ${res.status}`);
  return res.json();
}

export interface SystemMetrics {
  active_pilgrims: number;
  active_routes: number;
  critical_zones: number;
  accessibility_aids: number;
  response_time_seconds: number;
  response_time_min: number;
  system_load_percent: number;
  volunteers_active: number;
  volunteers_available: number;
  volunteers_total: number;
  volunteers_utilization: number;
  incidents_active: number;
  incidents_resolved_today: number;
  api_requests_per_min: number;
  websocket_connections: number;
  database_queries_per_sec: number;
  cache_hit_rate: number;
  timestamp: string;
}

export async function getCurrentMetrics(): Promise<{ metrics: SystemMetrics }> {
  const res = await fetch(`${API_BASE}/api/metrics/current`);
  if (!res.ok) throw new Error(`Failed metrics: ${res.status}`);
  return res.json();
}

export interface DashboardSummary {
  metrics: SystemMetrics;
  incidents: {
    active: number;
    responding: number;
    total_recent: number;
  };
  zones: {
    total: number;
    safe: number;
    moderate: number;
    critical: number;
  };
  recent_activities: Activity[];
  timestamp: string;
}

export async function getDashboardSummary(): Promise<DashboardSummary> {
  const res = await fetch(`${API_BASE}/api/dashboard/summary`);
  if (!res.ok) throw new Error(`Failed dashboard summary: ${res.status}`);
  return res.json();
}
