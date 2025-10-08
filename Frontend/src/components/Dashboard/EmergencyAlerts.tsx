import React, { useEffect, useState } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { 
  AlertTriangle, 
  Clock, 
  MapPin, 
  Phone, 
  Users, 
  Ambulance,
  Eye,
  CheckCircle
} from 'lucide-react';
import { cn } from '@/lib/utils';
import { getLiveIncidents, LiveIncident } from '@/lib/api';
import { subscribe } from '@/lib/ws';

const getAlertStyles = (severity: string) => {
  switch (severity) {
    case 'critical':
      return {
        bg: 'bg-alert-critical',
        text: 'text-white',
        border: 'border-alert-critical'
      };
    case 'high':
      return {
        bg: 'bg-alert-high',
        text: 'text-white',
        border: 'border-alert-high'
      };
    case 'medium':
      return {
        bg: 'bg-alert-medium',
        text: 'text-white',
        border: 'border-alert-medium'
      };
    case 'low':
      return {
        bg: 'bg-alert-low',
        text: 'text-white',
        border: 'border-alert-low'
      };
    default:
      return {
        bg: 'bg-muted',
        text: 'text-muted-foreground',
        border: 'border-muted'
      };
  }
};

const getStatusStyles = (status: string) => {
  switch (status) {
    case 'active':
      return 'bg-destructive text-destructive-foreground';
    case 'responding':
      return 'bg-warning text-warning-foreground';
    case 'resolved':
      return 'bg-success text-success-foreground';
    default:
      return 'bg-muted text-muted-foreground';
  }
};

const getStatusIcon = (status: string) => {
  switch (status) {
    case 'active':
      return AlertTriangle;
    case 'responding':
      return Ambulance;
    case 'resolved':
      return CheckCircle;
    default:
      return Eye;
  }
};

export const EmergencyAlerts: React.FC = () => {
  const [alerts, setAlerts] = useState<LiveIncident[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    // Initial fetch
    getLiveIncidents(10)
      .then(({ incidents }) => {
        setAlerts(incidents);
        setLoading(false);
      })
      .catch(() => setLoading(false));

    // Subscribe to live incident updates
    const unsubscribe = subscribe('incident_alert', (msg) => {
      const incident = msg?.data;
      if (incident) {
        setAlerts((prev) => {
          // Add to top, limit to 10
          const updated = [incident, ...prev].slice(0, 10);
          return updated;
        });
      }
    });

    return () => unsubscribe();
  }, []);

  if (loading) {
    return (
      <Card className="dashboard-card">
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <AlertTriangle className="h-5 w-5 text-destructive" />
            Emergency Alerts
          </CardTitle>
        </CardHeader>
        <CardContent className="p-6">
          <div className="space-y-4">
            {[1, 2, 3].map((i) => (
              <div key={i} className="p-4 rounded-lg border animate-pulse">
                <div className="h-16 bg-muted rounded"></div>
              </div>
            ))}
          </div>
        </CardContent>
      </Card>
    );
  }

  const activeCount = alerts.filter(a => a.status === 'active').length;

  return (
    <Card className="dashboard-card">
      <CardHeader>
        <div className="flex items-center justify-between">
          <CardTitle className="flex items-center gap-2">
            <AlertTriangle className="h-5 w-5 text-destructive" />
            Emergency Alerts
          </CardTitle>
          <div className="flex items-center gap-2">
            <Badge variant="outline" className="text-destructive">
              {activeCount} Active
            </Badge>
            <Button size="sm" variant="outline">
              <Phone className="h-4 w-4 mr-2" />
              Emergency Contacts
            </Button>
          </div>
        </div>
      </CardHeader>

      <CardContent className="p-6">
        {alerts.length === 0 ? (
          <div className="text-center py-8 text-muted-foreground">
            <CheckCircle className="h-12 w-12 mx-auto mb-3 text-success" />
            <p className="font-medium">No active alerts</p>
            <p className="text-sm">All systems operating normally</p>
          </div>
        ) : (
          <div className="space-y-4 max-h-[500px] overflow-y-auto">
            {alerts.map((alert, index) => {
              const styles = getAlertStyles(alert.severity);
              const statusStyles = getStatusStyles(alert.status);
              const StatusIcon = getStatusIcon(alert.status);
              
              return (
                <div 
                  key={alert.id}
                  className="group p-4 rounded-lg border border-border/50 hover:border-primary/30 transition-all duration-200 animate-fade-in bg-card"
                  style={{ animationDelay: `${index * 100}ms` }}
                >
                  <div className="flex items-start gap-4">
                    {/* Priority Indicator */}
                    <div className={cn(
                      "w-1 h-16 rounded-full",
                      styles.bg
                    )} />

                    {/* Alert Content */}
                    <div className="flex-1 min-w-0">
                      <div className="flex items-start justify-between gap-2 mb-2">
                        <div className="flex-1">
                          <h4 className="font-semibold text-foreground flex items-center gap-2">
                            {alert.title}
                            <Badge className={statusStyles}>
                              <StatusIcon className="h-3 w-3 mr-1" />
                              {alert.status}
                            </Badge>
                          </h4>
                          <p className="text-sm text-muted-foreground mt-1">
                            {alert.description}
                          </p>
                        </div>
                      </div>

                      {/* Location & Time */}
                      <div className="flex items-center gap-4 text-xs text-muted-foreground mt-2">
                        <span className="flex items-center gap-1">
                          <MapPin className="h-3 w-3" />
                          {alert.location}
                        </span>
                        <span className="flex items-center gap-1">
                          <Clock className="h-3 w-3" />
                          {alert.time_ago}
                        </span>
                        {alert.responders_assigned > 0 && (
                          <span className="flex items-center gap-1">
                            <Users className="h-3 w-3" />
                            {alert.responders_assigned} responders
                          </span>
                        )}
                      </div>

                      {/* Response Time or Notes */}
                      {alert.estimated_response_time && (
                        <div className="mt-2">
                          <Badge variant="outline" className="text-xs">
                            ETA: {alert.estimated_response_time}
                          </Badge>
                        </div>
                      )}
                      {alert.notes && (
                        <p className="text-xs text-muted-foreground mt-2 italic">
                          {alert.notes}
                        </p>
                      )}
                    </div>

                    {/* Action Button */}
                    <Button size="sm" variant="ghost">
                      <Eye className="h-4 w-4" />
                    </Button>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </CardContent>
    </Card>
  );
};