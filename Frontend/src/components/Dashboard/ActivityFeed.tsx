import { useEffect, useState } from 'react';
import { Activity, getActivityFeed } from '@/lib/api';
import { subscribe } from '@/lib/ws';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { ScrollArea } from '@/components/ui/scroll-area';
import { 
  Users, 
  Route, 
  AlertTriangle, 
  MapPin, 
  TrendingUp,
  Activity as ActivityIcon,
  CheckCircle2,
  Clock
} from 'lucide-react';

const ACTIVITY_ICONS: Record<string, typeof Users> = {
  route_created: Route,
  incident_reported: AlertTriangle,
  zone_status_change: MapPin,
  volunteer_assigned: Users,
  resource_allocated: TrendingUp,
  scenario_triggered: ActivityIcon,
  alert_resolved: CheckCircle2,
  system_update: Clock,
};

const ACTIVITY_COLORS: Record<string, string> = {
  route_created: 'bg-blue-500/10 text-blue-700 border-blue-200',
  incident_reported: 'bg-red-500/10 text-red-700 border-red-200',
  zone_status_change: 'bg-yellow-500/10 text-yellow-700 border-yellow-200',
  volunteer_assigned: 'bg-green-500/10 text-green-700 border-green-200',
  resource_allocated: 'bg-purple-500/10 text-purple-700 border-purple-200',
  scenario_triggered: 'bg-orange-500/10 text-orange-700 border-orange-200',
  alert_resolved: 'bg-emerald-500/10 text-emerald-700 border-emerald-200',
  system_update: 'bg-gray-500/10 text-gray-700 border-gray-200',
};

export function ActivityFeed() {
  const [activities, setActivities] = useState<Activity[]>([]);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    // Initial fetch
    getActivityFeed(30)
      .then((data) => {
        setActivities(data.activities);
        setIsLoading(false);
      })
      .catch((err) => {
        console.error('Failed to load activity feed:', err);
        setIsLoading(false);
      });

    // Subscribe to real-time updates
    const unsubscribe = subscribe('activity_update', (msg: any) => {
      if (msg.activity) {
        setActivities((prev) => {
          // Add new activity at the top, keep max 50
          const updated = [msg.activity, ...prev].slice(0, 50);
          return updated;
        });
      }
    });

    return () => unsubscribe();
  }, []);

  const formatTimestamp = (timestamp: string) => {
    const date = new Date(timestamp);
    const now = new Date();
    const diffMs = now.getTime() - date.getTime();
    const diffMins = Math.floor(diffMs / 60000);
    
    if (diffMins < 1) return 'Just now';
    if (diffMins < 60) return `${diffMins}m ago`;
    const diffHours = Math.floor(diffMins / 60);
    if (diffHours < 24) return `${diffHours}h ago`;
    const diffDays = Math.floor(diffHours / 24);
    return `${diffDays}d ago`;
  };

  const getActivityIcon = (type: string) => {
    const Icon = ACTIVITY_ICONS[type] || ActivityIcon;
    return Icon;
  };

  const getActivityColor = (type: string) => {
    return ACTIVITY_COLORS[type] || ACTIVITY_COLORS.system_update;
  };

  if (isLoading) {
    return (
      <Card className="h-full">
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <ActivityIcon className="h-5 w-5" />
            Live Activity Feed
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="flex items-center justify-center h-64">
            <div className="animate-pulse text-muted-foreground">Loading activities...</div>
          </div>
        </CardContent>
      </Card>
    );
  }

  return (
    <Card className="h-full flex flex-col">
      <CardHeader className="pb-3">
        <div className="flex items-center justify-between">
          <CardTitle className="flex items-center gap-2">
            <ActivityIcon className="h-5 w-5" />
            Live Activity Feed
          </CardTitle>
          <Badge variant="outline" className="bg-green-500/10 text-green-700 border-green-200">
            <div className="h-2 w-2 rounded-full bg-green-500 mr-2 animate-pulse" />
            Live
          </Badge>
        </div>
      </CardHeader>
      <CardContent className="flex-1 p-0">
        <ScrollArea className="h-[600px] px-6 pb-6">
          <div className="space-y-3">
            {activities.length === 0 ? (
              <div className="text-center py-12 text-muted-foreground">
                No recent activity
              </div>
            ) : (
              activities.map((activity, index) => {
                const Icon = getActivityIcon(activity.type);
                const colorClass = getActivityColor(activity.type);
                
                return (
                  <div
                    key={activity.id}
                    className={`flex gap-3 p-3 rounded-lg border transition-all hover:shadow-md ${
                      index === 0 ? 'ring-2 ring-primary/20 animate-in fade-in slide-in-from-top-2' : ''
                    } ${colorClass}`}
                  >
                    <div className="flex-shrink-0">
                      <div className={`p-2 rounded-full ${colorClass}`}>
                        <Icon className="h-4 w-4" />
                      </div>
                    </div>
                    <div className="flex-1 min-w-0">
                      <div className="flex items-start justify-between gap-2">
                        <p className="text-sm font-medium leading-tight">
                          {activity.description}
                        </p>
                        <span className="text-xs text-muted-foreground whitespace-nowrap">
                          {formatTimestamp(activity.timestamp)}
                        </span>
                      </div>
                      {activity.metadata && Object.keys(activity.metadata).length > 0 && (
                        <div className="mt-2 flex flex-wrap gap-2">
                          {Object.entries(activity.metadata).map(([key, value]) => (
                            <Badge key={key} variant="secondary" className="text-xs">
                              {key}: {String(value)}
                            </Badge>
                          ))}
                        </div>
                      )}
                    </div>
                  </div>
                );
              })
            )}
          </div>
        </ScrollArea>
      </CardContent>
    </Card>
  );
}
