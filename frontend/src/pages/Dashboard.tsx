import { useEffect, useState } from 'react';
import { Activity, CheckCircle, Clock, Database } from 'lucide-react';
import { api } from '@/api/client';
import type { Trace, StatsResponse } from '@/api/client';
import { LocalModeBanner } from '@/components/dashboard/LocalModeBanner';
import { MetricsCard } from '@/components/dashboard/MetricsCard';
import { TracesPreview } from '@/components/dashboard/TracesPreview';
import { formatNumber } from '@/utils/formatters';

export function Dashboard() {
  const [stats, setStats] = useState<StatsResponse | null>(null);
  const [recentTraces, setRecentTraces] = useState<Trace[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Load data on mount
  useEffect(() => {
    loadDashboardData();
  }, []);

  async function loadDashboardData() {
    setLoading(true);
    setError(null);

    try {
      // Load stats and recent traces in parallel
      const [statsData, tracesData] = await Promise.all([
        api.getStats(),
        api.getTraces({ limit: 10, offset: 0 }),
      ]);

      setStats(statsData);
      setRecentTraces(tracesData.traces);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load dashboard data');
      console.error('Dashboard load error:', err);
    } finally {
      setLoading(false);
    }
  }

  const handleTraceClick = (traceId: string) => {
    // TODO: Navigate to trace detail page when router is set up
    console.log('Navigate to trace:', traceId);
    alert(`Trace detail page coming soon!\nTrace ID: ${traceId}`);
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary mx-auto"></div>
          <p className="text-sm text-muted-foreground mt-4">Loading dashboard...</p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <div className="text-center max-w-md">
          <p className="text-lg font-semibold text-destructive mb-2">Error</p>
          <p className="text-sm text-muted-foreground">{error}</p>
          <button
            onClick={loadDashboardData}
            className="mt-4 px-4 py-2 bg-primary text-primary-foreground rounded-md hover:bg-primary/90"
          >
            Retry
          </button>
        </div>
      </div>
    );
  }

  // Calculate success rate
  const successRate = recentTraces.length > 0
    ? (recentTraces.filter(t => !t.error).length / recentTraces.length) * 100
    : 0;

  // Calculate average duration
  const avgDuration = recentTraces.length > 0
    ? recentTraces.reduce((sum, t) => sum + (t.duration_ms || 0), 0) / recentTraces.length
    : 0;

  return (
    <div className="min-h-screen bg-background p-6 space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-3xl font-bold">🦊 Meerkat Dashboard</h1>
        <p className="text-muted-foreground mt-1">
          Monitor your AI traces in real-time
        </p>
      </div>

      {/* Local Mode Banner */}
      <LocalModeBanner />

      {/* Metrics Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <MetricsCard
          title="Total Traces"
          value={formatNumber(stats?.total_traces || 0)}
          icon={Activity}
          description="All time"
        />

        <MetricsCard
          title="Success Rate"
          value={`${successRate.toFixed(1)}%`}
          icon={CheckCircle}
          description="Last 10 traces"
        />

        <MetricsCard
          title="Avg Duration"
          value={`${(avgDuration / 1000).toFixed(2)}s`}
          icon={Clock}
          description="Last 10 traces"
        />

        <MetricsCard
          title="Total Spans"
          value={formatNumber(stats?.total_spans || 0)}
          icon={Database}
          description="All operations"
        />
      </div>

      {/* Recent Traces */}
      <div className="rounded-lg border bg-card text-card-foreground shadow-sm p-6">
        <div className="flex items-center justify-between mb-4">
          <div>
            <h2 className="text-lg font-semibold">Recent Traces</h2>
            <p className="text-sm text-muted-foreground">Last 10 executions</p>
          </div>
          <button
            onClick={() => alert('View all traces page coming soon!')}
            className="text-sm font-medium text-primary hover:underline"
          >
            View All →
          </button>
        </div>

        <TracesPreview traces={recentTraces} onTraceClick={handleTraceClick} />
      </div>

      {/* Database Info */}
      {stats && (
        <div className="rounded-lg border bg-muted/50 p-4">
          <div className="flex items-center gap-2 text-sm text-muted-foreground">
            <Database className="h-4 w-4" />
            <span>Database: {stats.database_path}</span>
          </div>
        </div>
      )}
    </div>
  );
}
