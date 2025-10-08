import React, { useEffect, useState } from 'react';
import { Users, MapPin, AlertTriangle, Accessibility, TrendingUp, Clock } from 'lucide-react';
import { Card, CardContent } from '@/components/ui/card';
import { cn } from '@/lib/utils';
import { getCurrentMetrics, SystemMetrics } from '@/lib/api';
import { subscribe } from '@/lib/ws';

interface StatCardProps {
  title: string;
  value: string;
  change?: string;
  icon: React.ElementType;
  color: string;
  trend?: 'up' | 'down' | 'neutral';
}

const StatCard: React.FC<StatCardProps> = ({ title, value, change, icon: Icon, color, trend }) => {
  return (
    <Card className="metric-card group cursor-pointer hover:scale-105 transition-transform duration-200">
      <CardContent className="p-6">
        <div className="flex items-center justify-between">
          <div className="flex-1">
            <p className="text-sm font-medium text-muted-foreground mb-1">{title}</p>
            <p className="text-2xl font-bold text-foreground">{value}</p>
            {change && (
              <div className="flex items-center gap-1 mt-2">
                <TrendingUp className={cn(
                  "h-3 w-3",
                  trend === 'up' ? "text-success rotate-0" : 
                  trend === 'down' ? "text-destructive rotate-180" : "text-muted-foreground"
                )} />
                <span className={cn(
                  "text-xs font-medium",
                  trend === 'up' ? "text-success" : 
                  trend === 'down' ? "text-destructive" : "text-muted-foreground"
                )}>
                  {change}
                </span>
              </div>
            )}
          </div>
          <div className={cn(
            "h-12 w-12 rounded-lg flex items-center justify-center",
            color,
            "bg-opacity-10 group-hover:bg-opacity-20 transition-colors duration-200"
          )}>
            <Icon className={cn("h-6 w-6", color)} />
          </div>
        </div>
      </CardContent>
    </Card>
  );
};

const formatNumber = (num: number): string => {
  if (num >= 1000000) return `${(num / 1000000).toFixed(1)}M`;
  if (num >= 1000) return `${(num / 1000).toFixed(0)}K`;
  return num.toString();
};

export const StatsGrid: React.FC = () => {
  const [metrics, setMetrics] = useState<SystemMetrics | null>(null);
  const [prevMetrics, setPrevMetrics] = useState<SystemMetrics | null>(null);

  useEffect(() => {
    // Initial fetch
    getCurrentMetrics()
      .then(({ metrics: m }) => setMetrics(m))
      .catch(() => {});

    // Subscribe to live updates
    const unsubscribe = subscribe('metrics_update', (msg) => {
      const data = msg?.data;
      if (data) {
        setPrevMetrics(metrics);
        setMetrics(data);
      }
    });

    return () => unsubscribe();
  }, []);

  if (!metrics) {
    return (
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 animate-fade-in">
        {[1, 2, 3, 4, 5, 6].map((i) => (
          <Card key={i} className="metric-card">
            <CardContent className="p-6">
              <div className="h-20 animate-pulse bg-muted rounded"></div>
            </CardContent>
          </Card>
        ))}
      </div>
    );
  }

  // Calculate trends
  const calculateTrend = (current: number, previous: number | undefined): 'up' | 'down' | 'neutral' => {
    if (!previous) return 'neutral';
    if (current > previous) return 'up';
    if (current < previous) return 'down';
    return 'neutral';
  };

  const calculateChange = (current: number, previous: number | undefined, format: 'number' | 'percent' = 'number'): string => {
    if (!previous) return 'Initializing...';
    const diff = current - previous;
    const absDiff = Math.abs(diff);
    const sign = diff > 0 ? '+' : diff < 0 ? '-' : '';
    
    if (format === 'percent') {
      return `${sign}${absDiff.toFixed(1)}%`;
    }
    return `${sign}${formatNumber(absDiff)}`;
  };

  const stats = [
    {
      title: "Active Pilgrims",
      value: formatNumber(metrics.active_pilgrims),
      change: calculateChange(metrics.active_pilgrims, prevMetrics?.active_pilgrims),
      icon: Users,
      color: "text-primary bg-primary",
      trend: calculateTrend(metrics.active_pilgrims, prevMetrics?.active_pilgrims)
    },
    {
      title: "Critical Zones",
      value: metrics.critical_zones.toString(),
      change: prevMetrics ? `${metrics.critical_zones - prevMetrics.critical_zones > 0 ? '+' : ''}${metrics.critical_zones - prevMetrics.critical_zones} from last` : 'Monitoring',
      icon: AlertTriangle,
      color: "text-destructive bg-destructive",
      trend: calculateTrend(prevMetrics?.critical_zones || 999, metrics.critical_zones) // Inverted: fewer is better
    },
    {
      title: "Active Routes",
      value: metrics.active_routes.toString(),
      change: "All operational",
      icon: MapPin,
      color: "text-secondary bg-secondary",
      trend: 'neutral' as const
    },
    {
      title: "Accessibility Aids",
      value: metrics.accessibility_aids.toString(),
      change: calculateChange(metrics.accessibility_aids, prevMetrics?.accessibility_aids),
      icon: Accessibility,
      color: "text-accent bg-accent",
      trend: calculateTrend(metrics.accessibility_aids, prevMetrics?.accessibility_aids)
    },
    {
      title: "Response Time",
      value: `${metrics.response_time_min}m`,
      change: prevMetrics ? `${(metrics.response_time_min - prevMetrics.response_time_min).toFixed(1)}m` : 'Tracking',
      icon: Clock,
      color: "text-warning bg-warning",
      trend: calculateTrend(prevMetrics?.response_time_min || 999, metrics.response_time_min) // Inverted
    },
    {
      title: "System Load",
      value: `${metrics.system_load_percent}%`,
      change: prevMetrics ? `${metrics.system_load_percent - prevMetrics.system_load_percent > 0 ? '+' : ''}${metrics.system_load_percent - prevMetrics.system_load_percent}%` : 'Within limits',
      icon: TrendingUp,
      color: "text-success bg-success",
      trend: metrics.system_load_percent < 80 ? 'neutral' as const : 'up' as const
    }
  ];

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 animate-fade-in">
      {stats.map((stat, index) => (
        <div
          key={stat.title}
          style={{ animationDelay: `${index * 100}ms` }}
          className="animate-scale-in"
        >
          <StatCard {...stat} />
        </div>
      ))}
    </div>
  );
};
