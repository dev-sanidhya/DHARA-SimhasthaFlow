import { useEffect, useState } from 'react';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import {
  TrendingUp,
  TrendingDown,
  Minus,
  Activity,
  Users,
  AlertTriangle,
  Route as RouteIcon,
  BarChart3,
  LineChart
} from 'lucide-react';
import type { SystemMetrics } from '@/lib/api';

const API_BASE = import.meta.env.VITE_API_BASE || 'http://localhost:8000';

interface MetricTrend {
  metric_id: string;
  name: string;
  values: number[];
  timestamps: string[];
  trend: 'up' | 'down' | 'stable';
  change_percentage: number;
}

interface TrendData {
  trends: MetricTrend[];
  period: string;
}

export function AnalyticsDashboard() {
  const [trendData, setTrendData] = useState<TrendData | null>(null);
  const [currentMetrics, setCurrentMetrics] = useState<SystemMetrics | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    const fetchData = async () => {
      try {
        const [trendsRes, metricsRes] = await Promise.all([
          fetch(`${API_BASE}/api/metrics/trend?hours=2`),
          fetch(`${API_BASE}/api/metrics/current`)
        ]);

        if (trendsRes.ok) {
          const trends = await trendsRes.json();
          setTrendData(trends);
        }

        if (metricsRes.ok) {
          const metrics = await metricsRes.json();
          setCurrentMetrics(metrics);
        }

        setIsLoading(false);
      } catch (err) {
        console.error('Failed to fetch analytics:', err);
        setIsLoading(false);
      }
    };

    fetchData();
    const interval = setInterval(fetchData, 30000); // Refresh every 30s

    return () => clearInterval(interval);
  }, []);

  const renderSparkline = (values: number[], color: string) => {
    if (values.length < 2) return null;

    const min = Math.min(...values);
    const max = Math.max(...values);
    const range = max - min || 1;

    const points = values.map((val, idx) => {
      const x = (idx / (values.length - 1)) * 100;
      const y = 100 - ((val - min) / range) * 100;
      return `${x},${y}`;
    }).join(' ');

    return (
      <svg viewBox="0 0 100 100" className="w-full h-16" preserveAspectRatio="none">
        <polyline
          points={points}
          fill="none"
          stroke={color}
          strokeWidth="2"
          vectorEffect="non-scaling-stroke"
        />
        <polyline
          points={`0,100 ${points} 100,100`}
          fill={color}
          fillOpacity="0.1"
        />
      </svg>
    );
  };

  const getTrendIcon = (trend: 'up' | 'down' | 'stable') => {
    switch (trend) {
      case 'up':
        return <TrendingUp className="h-4 w-4 text-green-600" />;
      case 'down':
        return <TrendingDown className="h-4 w-4 text-red-600" />;
      default:
        return <Minus className="h-4 w-4 text-gray-600" />;
    }
  };

  const getTrendColor = (trend: 'up' | 'down' | 'stable') => {
    switch (trend) {
      case 'up':
        return 'text-green-600';
      case 'down':
        return 'text-red-600';
      default:
        return 'text-gray-600';
    }
  };

  const getSparklineColor = (trend: 'up' | 'down' | 'stable') => {
    switch (trend) {
      case 'up':
        return '#16a34a';
      case 'down':
        return '#dc2626';
      default:
        return '#6b7280';
    }
  };

  if (isLoading) {
    return (
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <BarChart3 className="h-5 w-5" />
            Analytics Dashboard
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="flex items-center justify-center h-64">
            <div className="animate-pulse text-muted-foreground">Loading analytics...</div>
          </div>
        </CardContent>
      </Card>
    );
  }

  return (
    <Card>
      <CardHeader>
        <div className="flex items-center justify-between">
          <div>
            <CardTitle className="flex items-center gap-2">
              <BarChart3 className="h-5 w-5" />
              Analytics Dashboard
            </CardTitle>
            <CardDescription>Real-time system metrics and trend analysis</CardDescription>
          </div>
          <Badge variant="outline" className="bg-green-500/10 text-green-700 border-green-200">
            <Activity className="h-3 w-3 mr-1 animate-pulse" />
            Live
          </Badge>
        </div>
      </CardHeader>
      <CardContent>
        <Tabs defaultValue="overview" className="w-full">
          <TabsList className="grid w-full grid-cols-3">
            <TabsTrigger value="overview">Overview</TabsTrigger>
            <TabsTrigger value="trends">Trends</TabsTrigger>
            <TabsTrigger value="performance">Performance</TabsTrigger>
          </TabsList>

          <TabsContent value="overview" className="space-y-4">
            {currentMetrics && (
              <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                <Card className="border-blue-200 bg-blue-50/50">
                  <CardContent className="pt-6">
                    <div className="flex items-center justify-between">
                      <Users className="h-8 w-8 text-blue-600" />
                      <div className="text-right">
                        <p className="text-2xl font-bold text-blue-900">
                          {currentMetrics.volunteers_active}
                        </p>
                        <p className="text-xs text-blue-700">Active Volunteers</p>
                      </div>
                    </div>
                  </CardContent>
                </Card>

                <Card className="border-green-200 bg-green-50/50">
                  <CardContent className="pt-6">
                    <div className="flex items-center justify-between">
                      <RouteIcon className="h-8 w-8 text-green-600" />
                      <div className="text-right">
                        <p className="text-2xl font-bold text-green-900">
                          {currentMetrics.active_routes}
                        </p>
                        <p className="text-xs text-green-700">Active Routes</p>
                      </div>
                    </div>
                  </CardContent>
                </Card>

                <Card className="border-purple-200 bg-purple-50/50">
                  <CardContent className="pt-6">
                    <div className="flex items-center justify-between">
                      <Activity className="h-8 w-8 text-purple-600" />
                      <div className="text-right">
                        <p className="text-2xl font-bold text-purple-900">
                          {currentMetrics.system_load_percent.toFixed(1)}%
                        </p>
                        <p className="text-xs text-purple-700">System Load</p>
                      </div>
                    </div>
                  </CardContent>
                </Card>

                <Card className="border-orange-200 bg-orange-50/50">
                  <CardContent className="pt-6">
                    <div className="flex items-center justify-between">
                      <AlertTriangle className="h-8 w-8 text-orange-600" />
                      <div className="text-right">
                        <p className="text-2xl font-bold text-orange-900">
                          {currentMetrics.incidents_active}
                        </p>
                        <p className="text-xs text-orange-700">Active Incidents</p>
                      </div>
                    </div>
                  </CardContent>
                </Card>
              </div>
            )}
          </TabsContent>

          <TabsContent value="trends" className="space-y-4">
            {trendData && trendData.trends.length > 0 ? (
              <div className="grid gap-4">
                {trendData.trends.map((trend) => (
                  <Card key={trend.metric_id} className="hover:shadow-md transition-shadow">
                    <CardHeader className="pb-3">
                      <div className="flex items-center justify-between">
                        <div className="flex items-center gap-2">
                          <CardTitle className="text-base">{trend.name}</CardTitle>
                          {getTrendIcon(trend.trend)}
                        </div>
                        <div className="text-right">
                          <p className="text-2xl font-bold">
                            {trend.values[trend.values.length - 1].toLocaleString()}
                          </p>
                          <p className={`text-sm font-medium ${getTrendColor(trend.trend)}`}>
                            {trend.change_percentage > 0 ? '+' : ''}
                            {trend.change_percentage.toFixed(1)}%
                          </p>
                        </div>
                      </div>
                    </CardHeader>
                    <CardContent>
                      {renderSparkline(trend.values, getSparklineColor(trend.trend))}
                      <div className="flex justify-between mt-2 text-xs text-muted-foreground">
                        <span>
                          {trend.timestamps.length > 0
                            ? new Date(trend.timestamps[0]).toLocaleTimeString()
                            : ''}
                        </span>
                        <span>
                          {trend.timestamps.length > 0
                            ? new Date(trend.timestamps[trend.timestamps.length - 1]).toLocaleTimeString()
                            : ''}
                        </span>
                      </div>
                    </CardContent>
                  </Card>
                ))}
              </div>
            ) : (
              <div className="text-center py-12 text-muted-foreground">
                No trend data available
              </div>
            )}
          </TabsContent>

          <TabsContent value="performance" className="space-y-4">
            {currentMetrics && (
              <>
                <Card>
                  <CardHeader>
                    <CardTitle className="text-base">System Performance</CardTitle>
                  </CardHeader>
                  <CardContent className="space-y-4">
                    <div className="space-y-2">
                      <div className="flex items-center justify-between text-sm">
                        <span>Response Time</span>
                        <span className="font-medium">{currentMetrics.response_time_seconds.toFixed(2)}s</span>
                      </div>
                      <div className="w-full bg-gray-200 rounded-full h-2">
                        <div
                          className={`h-2 rounded-full ${
                            currentMetrics.response_time_seconds < 0.1
                              ? 'bg-green-500'
                              : currentMetrics.response_time_seconds < 0.5
                              ? 'bg-yellow-500'
                              : 'bg-red-500'
                          }`}
                          style={{ width: `${Math.min((currentMetrics.response_time_seconds / 1) * 100, 100)}%` }}
                        />
                      </div>
                    </div>

                    <div className="space-y-2">
                      <div className="flex items-center justify-between text-sm">
                        <span>WebSocket Connections</span>
                        <span className="font-medium">{currentMetrics.websocket_connections}</span>
                      </div>
                      <div className="w-full bg-gray-200 rounded-full h-2">
                        <div
                          className="h-2 rounded-full bg-blue-500"
                          style={{ width: `${Math.min((currentMetrics.websocket_connections / 100) * 100, 100)}%` }}
                        />
                      </div>
                    </div>

                    <div className="space-y-2">
                      <div className="flex items-center justify-between text-sm">
                        <span>Database Queries/sec</span>
                        <span className="font-medium">{currentMetrics.database_queries_per_sec.toFixed(1)}</span>
                      </div>
                      <div className="w-full bg-gray-200 rounded-full h-2">
                        <div
                          className="h-2 rounded-full bg-purple-500"
                          style={{ width: `${Math.min((currentMetrics.database_queries_per_sec / 100) * 100, 100)}%` }}
                        />
                      </div>
                    </div>
                  </CardContent>
                </Card>

                <Card>
                  <CardHeader>
                    <CardTitle className="text-base">Operational Metrics</CardTitle>
                  </CardHeader>
                  <CardContent>
                    <div className="grid grid-cols-2 gap-4">
                      <div className="space-y-1">
                        <p className="text-sm text-muted-foreground">Avg Route Time</p>
                        <p className="text-xl font-bold">{currentMetrics.response_time_min.toFixed(1)} min</p>
                      </div>
                      <div className="space-y-1">
                        <p className="text-sm text-muted-foreground">Resolved Incidents</p>
                        <p className="text-xl font-bold">{currentMetrics.incidents_resolved_today}</p>
                      </div>
                      <div className="space-y-1">
                        <p className="text-sm text-muted-foreground">Cache Hit Rate</p>
                        <p className="text-xl font-bold">{currentMetrics.cache_hit_rate.toFixed(1)}%</p>
                      </div>
                      <div className="space-y-1">
                        <p className="text-sm text-muted-foreground">API Requests/min</p>
                        <p className="text-xl font-bold">{currentMetrics.api_requests_per_min.toFixed(0)}</p>
                      </div>
                    </div>
                  </CardContent>
                </Card>
              </>
            )}
          </TabsContent>
        </Tabs>
      </CardContent>
    </Card>
  );
}
