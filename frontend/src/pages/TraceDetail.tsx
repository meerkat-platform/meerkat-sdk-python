import { useEffect, useState } from 'react';
import { ArrowLeft, RefreshCw } from 'lucide-react';
import { api } from '@/api/client';
import type { Trace } from '@/api/client';
import { TraceHeader } from '@/components/traces/TraceHeader';
import { TraceTimeline } from '@/components/traces/TraceTimeline';
import { SpanList } from '@/components/traces/SpanList';
import { JsonViewer } from '@/components/traces/JsonViewer';

interface TraceDetailProps {
  traceId: string;
  onBack?: () => void;
}

export function TraceDetail({ traceId, onBack }: TraceDetailProps) {
  const [trace, setTrace] = useState<Trace | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    loadTrace();
  }, [traceId]);

  async function loadTrace() {
    setLoading(true);
    setError(null);

    try {
      const data = await api.getTrace(traceId);
      setTrace(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load trace');
      console.error('Load trace error:', err);
    } finally {
      setLoading(false);
    }
  }

  const handleBack = () => {
    if (onBack) {
      onBack();
    } else {
      // TODO: Use router navigation when set up
      window.history.back();
    }
  };

  const handleRefresh = () => {
    loadTrace();
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-background flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary mx-auto"></div>
          <p className="text-sm text-muted-foreground mt-4">Loading trace...</p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="min-h-screen bg-background flex items-center justify-center">
        <div className="text-center max-w-md">
          <p className="text-lg font-semibold text-destructive mb-2">Error</p>
          <p className="text-sm text-muted-foreground">{error}</p>
          <div className="flex gap-3 justify-center mt-4">
            <button
              onClick={handleBack}
              className="px-4 py-2 border rounded-md hover:bg-accent"
            >
              Go Back
            </button>
            <button
              onClick={handleRefresh}
              className="px-4 py-2 bg-primary text-primary-foreground rounded-md hover:bg-primary/90"
            >
              Retry
            </button>
          </div>
        </div>
      </div>
    );
  }

  if (!trace) {
    return (
      <div className="min-h-screen bg-background flex items-center justify-center">
        <div className="text-center">
          <p className="text-muted-foreground">Trace not found</p>
          <button
            onClick={handleBack}
            className="mt-4 px-4 py-2 bg-primary text-primary-foreground rounded-md hover:bg-primary/90"
          >
            Go Back
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-background p-6 space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <button
          onClick={handleBack}
          className="flex items-center gap-2 px-3 py-2 hover:bg-accent rounded-md transition-colors"
        >
          <ArrowLeft className="h-4 w-4" />
          <span className="text-sm font-medium">Back</span>
        </button>

        <button
          onClick={handleRefresh}
          disabled={loading}
          className="flex items-center gap-2 px-4 py-2 bg-primary text-primary-foreground rounded-md hover:bg-primary/90 disabled:opacity-50"
        >
          <RefreshCw className={`h-4 w-4 ${loading ? 'animate-spin' : ''}`} />
          <span>Refresh</span>
        </button>
      </div>

      {/* Trace Header */}
      <TraceHeader trace={trace} />

      {/* Input/Output Section */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {trace.input_data && (
          <div className="rounded-lg border bg-card p-4">
            <h3 className="text-sm font-semibold mb-3">Input Data</h3>
            <JsonViewer data={trace.input_data} />
          </div>
        )}

        {trace.output_data && (
          <div className="rounded-lg border bg-card p-4">
            <h3 className="text-sm font-semibold mb-3">Output Data</h3>
            <JsonViewer data={trace.output_data} />
          </div>
        )}
      </div>

      {/* Timeline Section */}
      {trace.spans && trace.spans.length > 0 && (
        <div className="rounded-lg border bg-card p-6">
          <h3 className="text-lg font-semibold mb-4">Timeline</h3>
          <TraceTimeline
            spans={trace.spans}
            totalDuration={trace.duration_ms || 0}
          />
        </div>
      )}

      {/* Spans Section */}
      {trace.spans && trace.spans.length > 0 && (
        <div className="rounded-lg border bg-card p-6">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-lg font-semibold">
              Spans ({trace.spans.length})
            </h3>
            <p className="text-sm text-muted-foreground">
              Click on a span to see details
            </p>
          </div>
          <SpanList spans={trace.spans} />
        </div>
      )}

      {/* Metadata Section */}
      {trace.metadata && Object.keys(trace.metadata).length > 0 && (
        <div className="rounded-lg border bg-card p-6">
          <h3 className="text-lg font-semibold mb-4">Metadata</h3>
          <JsonViewer data={trace.metadata} />
        </div>
      )}
    </div>
  );
}
