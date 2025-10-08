import React, { useEffect, useState } from 'react';
import { DashboardLayout } from '@/components/Layout/DashboardLayout';
import { WelcomeBanner } from '@/components/Dashboard/WelcomeBanner';
import { StatsGrid } from '@/components/Dashboard/StatsGrid';
import { MapOverview } from '@/components/Dashboard/MapOverview';
import { EmergencyAlerts } from '@/components/Dashboard/EmergencyAlerts';
import { SimulationConsole } from '@/components/Dashboard/SimulationConsole';
import { ActivityFeed } from '@/components/Dashboard/ActivityFeed';
import { AnalyticsDashboard } from '@/components/Dashboard/AnalyticsDashboard';
import { getDashboardSummary, DashboardSummary } from '@/lib/api';
import { subscribe } from '@/lib/ws';

const Index = () => {
  const [dashboardData, setDashboardData] = useState<DashboardSummary | null>(null);

  useEffect(() => {
    // Initial fetch
    getDashboardSummary()
      .then((data) => setDashboardData(data))
      .catch(() => {});

    // Subscribe to metrics updates
    const unsubscribe = subscribe('metrics_update', (msg) => {
      if (msg?.data) {
        setDashboardData((prev) => prev ? { ...prev, metrics: msg.data } : null);
      }
    });

    return () => unsubscribe();
  }, []);

  const formatNumber = (num: number): string => {
    if (num >= 1000000) return `${(num / 1000000).toFixed(1)}M`;
    if (num >= 1000) return `${(num / 1000).toFixed(0)}K`;
    return num.toString();
  };

  return (
    <DashboardLayout>
      <div className="space-y-8">
        {/* Welcome Banner */}
        <WelcomeBanner />

        {/* Stats Overview */}
        <StatsGrid />

        {/* Main Content Grid */}
        <div className="grid lg:grid-cols-3 gap-8">
          {/* Map Overview - Takes full width on smaller screens, 2 columns on large */}
          <div className="lg:col-span-3">
            <MapOverview />
          </div>

          {/* Emergency Alerts - Left column */}
          <div className="lg:col-span-2">
            <EmergencyAlerts />
          </div>

          {/* Simulation Console - Right column */}
          <div className="lg:col-span-1">
            <SimulationConsole />
          </div>
        </div>

        {/* Analytics Dashboard - Full width */}
        <div className="w-full">
          <AnalyticsDashboard />
        </div>

        {/* Activity Feed - Full width */}
        <div className="w-full">
          <ActivityFeed />
        </div>

        {/* Additional metrics with live data */}
        <div className="grid md:grid-cols-2 lg:grid-cols-4 gap-6">
          <div className="dashboard-card p-6 text-center">
            <h3 className="font-semibold text-foreground mb-2">Volunteer Network</h3>
            <p className="text-2xl font-bold text-primary">
              {dashboardData?.metrics.volunteers_active || '...'}
            </p>
            <p className="text-sm text-muted-foreground">Active volunteers</p>
            <p className="text-xs text-muted-foreground mt-1">
              {dashboardData?.metrics.volunteers_available || '...'} available
            </p>
          </div>
          
          <div className="dashboard-card p-6 text-center">
            <h3 className="font-semibold text-foreground mb-2">Weather Status</h3>
            <p className="text-2xl font-bold text-warning">42°C</p>
            <p className="text-sm text-muted-foreground">Current temperature</p>
          </div>
          
          <div className="dashboard-card p-6 text-center">
            <h3 className="font-semibold text-foreground mb-2">System Health</h3>
            <p className="text-2xl font-bold text-success">
              {dashboardData?.metrics.system_load_percent || '...'}%
            </p>
            <p className="text-sm text-muted-foreground">System load</p>
          </div>
          
          <div className="dashboard-card p-6 text-center">
            <h3 className="font-semibold text-foreground mb-2">Data Sync</h3>
            <p className="text-2xl font-bold text-secondary">
              {dashboardData?.metrics.websocket_connections || '...'}
            </p>
            <p className="text-sm text-muted-foreground">Live connections</p>
          </div>
        </div>
      </div>
    </DashboardLayout>
  );
};

export default Index;
