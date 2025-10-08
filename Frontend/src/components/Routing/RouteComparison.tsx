import { useState } from 'react';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Badge } from '@/components/ui/badge';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { 
  Navigation, 
  Clock, 
  TrendingUp, 
  MapPin, 
  Users,
  Shield,
  Accessibility,
  AlertCircle,
  CheckCircle2,
  Activity
} from 'lucide-react';
import type { RouteResponse } from '@/lib/api';

const API_BASE = import.meta.env.VITE_API_BASE || 'http://localhost:8000';

interface CompareResults {
  pilgrim: RouteResponse;
  vip: RouteResponse;
  accessible: RouteResponse;
  emergency: RouteResponse;
}

const ROUTE_TYPE_INFO = {
  pilgrim: {
    icon: Users,
    color: 'text-blue-600',
    bgColor: 'bg-blue-500/10',
    borderColor: 'border-blue-200',
    label: 'Pilgrim Route',
    description: 'Optimized for crowd safety with facility stops',
  },
  vip: {
    icon: Shield,
    color: 'text-purple-600',
    bgColor: 'bg-purple-500/10',
    borderColor: 'border-purple-200',
    label: 'VIP Route',
    description: 'Security-focused with minimal crowd exposure',
  },
  accessible: {
    icon: Accessibility,
    color: 'text-green-600',
    bgColor: 'bg-green-500/10',
    borderColor: 'border-green-200',
    label: 'Accessible Route',
    description: 'Wheelchair-friendly with no stairs or steep slopes',
  },
  emergency: {
    icon: AlertCircle,
    color: 'text-red-600',
    bgColor: 'bg-red-500/10',
    borderColor: 'border-red-200',
    label: 'Emergency Route',
    description: 'Fastest path optimized for ambulance access',
  },
};

export function RouteComparison() {
  const [startLon, setStartLon] = useState('75.7849');
  const [startLat, setStartLat] = useState('23.1765');
  const [endLon, setEndLon] = useState('75.7889');
  const [endLat, setEndLat] = useState('23.1815');
  const [results, setResults] = useState<CompareResults | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleCompare = async () => {
    setIsLoading(true);
    setError(null);

    try {
      const url = `${API_BASE}/api/routes/compare?start_lon=${startLon}&start_lat=${startLat}&end_lon=${endLon}&end_lat=${endLat}`;
      const response = await fetch(url);
      
      if (!response.ok) {
        throw new Error(`Failed to compare routes: ${response.status}`);
      }

      const data = await response.json();
      setResults(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to compare routes');
      console.error('Route comparison error:', err);
    } finally {
      setIsLoading(false);
    }
  };

  const formatDistance = (meters: number) => {
    if (meters < 1000) return `${Math.round(meters)}m`;
    return `${(meters / 1000).toFixed(2)}km`;
  };

  const formatTime = (minutes: number) => {
    if (minutes < 60) return `${Math.round(minutes)}min`;
    const hours = Math.floor(minutes / 60);
    const mins = Math.round(minutes % 60);
    return `${hours}h ${mins}m`;
  };

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <Navigation className="h-5 w-5" />
          Route Comparison Tool
        </CardTitle>
        <CardDescription>
          Compare all four route types side-by-side to find the optimal path
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-6">
        {/* Input Form */}
        <div className="grid grid-cols-2 gap-4">
          <div className="space-y-2">
            <Label>Start Location</Label>
            <div className="flex gap-2">
              <Input
                placeholder="Longitude"
                value={startLon}
                onChange={(e) => setStartLon(e.target.value)}
              />
              <Input
                placeholder="Latitude"
                value={startLat}
                onChange={(e) => setStartLat(e.target.value)}
              />
            </div>
          </div>
          <div className="space-y-2">
            <Label>End Location</Label>
            <div className="flex gap-2">
              <Input
                placeholder="Longitude"
                value={endLon}
                onChange={(e) => setEndLon(e.target.value)}
              />
              <Input
                placeholder="Latitude"
                value={endLat}
                onChange={(e) => setEndLat(e.target.value)}
              />
            </div>
          </div>
        </div>

        <Button onClick={handleCompare} disabled={isLoading} className="w-full">
          {isLoading ? (
            <>
              <Activity className="mr-2 h-4 w-4 animate-spin" />
              Comparing Routes...
            </>
          ) : (
            <>
              <TrendingUp className="mr-2 h-4 w-4" />
              Compare All Routes
            </>
          )}
        </Button>

        {error && (
          <div className="p-4 bg-red-50 border border-red-200 rounded-lg text-red-700">
            {error}
          </div>
        )}

        {/* Results */}
        {results && (
          <Tabs defaultValue="pilgrim" className="w-full">
            <TabsList className="grid w-full grid-cols-4">
              {Object.keys(ROUTE_TYPE_INFO).map((type) => {
                const info = ROUTE_TYPE_INFO[type as keyof typeof ROUTE_TYPE_INFO];
                const Icon = info.icon;
                return (
                  <TabsTrigger key={type} value={type} className="flex items-center gap-2">
                    <Icon className="h-4 w-4" />
                    <span className="hidden sm:inline">{info.label}</span>
                  </TabsTrigger>
                );
              })}
            </TabsList>

            {Object.entries(results).map(([type, route]) => {
              const info = ROUTE_TYPE_INFO[type as keyof typeof ROUTE_TYPE_INFO];
              const Icon = info.icon;

              return (
                <TabsContent key={type} value={type} className="space-y-4">
                  <Card className={`border-2 ${info.borderColor} ${info.bgColor}`}>
                    <CardHeader>
                      <CardTitle className={`flex items-center gap-2 ${info.color}`}>
                        <Icon className="h-5 w-5" />
                        {info.label}
                      </CardTitle>
                      <CardDescription>{info.description}</CardDescription>
                    </CardHeader>
                    <CardContent className="space-y-4">
                      {/* Key Metrics */}
                      <div className="grid grid-cols-3 gap-4">
                        <div className="space-y-1">
                          <p className="text-sm text-muted-foreground">Distance</p>
                          <p className="text-2xl font-bold">{formatDistance(route.distance_m)}</p>
                        </div>
                        <div className="space-y-1">
                          <p className="text-sm text-muted-foreground">Est. Time</p>
                          <p className="text-2xl font-bold">{formatTime(route.estimated_time_min)}</p>
                        </div>
                        <div className="space-y-1">
                          <p className="text-sm text-muted-foreground">Waypoints</p>
                          <p className="text-2xl font-bold">{route.waypoints.length}</p>
                        </div>
                      </div>

                      {/* Difficulty */}
                      {route.difficulty_level && (
                        <div className="flex items-center gap-2">
                          <span className="text-sm font-medium">Difficulty:</span>
                          <Badge variant={
                            route.difficulty_level === 'easy' ? 'default' :
                            route.difficulty_level === 'moderate' ? 'secondary' :
                            'destructive'
                          }>
                            {route.difficulty_level}
                          </Badge>
                        </div>
                      )}

                      {/* Facilities */}
                      {route.facilities && route.facilities.length > 0 && (
                        <div className="space-y-2">
                          <p className="text-sm font-medium flex items-center gap-2">
                            <MapPin className="h-4 w-4" />
                            Nearby Facilities ({route.facilities.length})
                          </p>
                          <div className="flex flex-wrap gap-2">
                            {route.facilities.slice(0, 6).map((facility, idx) => (
                              <Badge key={idx} variant="outline">
                                {facility.type}
                              </Badge>
                            ))}
                            {route.facilities.length > 6 && (
                              <Badge variant="outline">+{route.facilities.length - 6} more</Badge>
                            )}
                          </div>
                        </div>
                      )}

                      {/* Zone Alerts */}
                      {route.zone_alerts && route.zone_alerts.length > 0 && (
                        <div className="space-y-2">
                          <p className="text-sm font-medium flex items-center gap-2">
                            <AlertCircle className="h-4 w-4" />
                            Zone Alerts
                          </p>
                          <div className="space-y-1">
                            {route.zone_alerts.map((alert, idx) => (
                              <div key={idx} className="flex items-center gap-2 text-sm">
                                <div className={`h-2 w-2 rounded-full ${
                                  alert.includes('critical') ? 'bg-red-500' :
                                  alert.includes('moderate') ? 'bg-yellow-500' :
                                  'bg-green-500'
                                }`} />
                                {alert}
                              </div>
                            ))}
                          </div>
                        </div>
                      )}

                      {/* Route Preview SVG */}
                      {route.waypoints.length > 0 && (
                        <div className="border rounded-lg p-4 bg-white">
                          <p className="text-sm font-medium mb-2">Route Path</p>
                          <svg viewBox="0 0 400 200" className="w-full h-48 border rounded">
                            <polyline
                              points={route.waypoints.map((pt, i) => {
                                const x = ((pt[0] - parseFloat(startLon)) * 10000) + 50;
                                const y = 200 - ((pt[1] - parseFloat(startLat)) * 10000) - 50;
                                return `${x},${y}`;
                              }).join(' ')}
                              fill="none"
                              stroke={info.color.replace('text-', '')}
                              strokeWidth="3"
                              strokeLinecap="round"
                            />
                            {/* Start marker */}
                            <circle
                              cx={50}
                              cy={150}
                              r="6"
                              fill="green"
                            />
                            {/* End marker */}
                            <circle
                              cx={((parseFloat(endLon) - parseFloat(startLon)) * 10000) + 50}
                              cy={200 - ((parseFloat(endLat) - parseFloat(startLat)) * 10000) - 50}
                              r="6"
                              fill="red"
                            />
                          </svg>
                        </div>
                      )}

                      {/* Success Indicator */}
                      <div className="flex items-center gap-2 p-3 bg-green-50 border border-green-200 rounded-lg text-green-700">
                        <CheckCircle2 className="h-4 w-4" />
                        <span className="text-sm font-medium">Route calculated successfully</span>
                      </div>
                    </CardContent>
                  </Card>
                </TabsContent>
              );
            })}
          </Tabs>
        )}
      </CardContent>
    </Card>
  );
}
