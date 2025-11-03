import { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { ArrowLeft, RefreshCw } from 'lucide-react';
import { api } from '@/api/client';
import type { Trace } from '@/api/client';
import { TraceHeader } from '@/components/traces/TraceHeader';
import { TraceTimeline } from '@/components/traces/TraceTimeline';
import { SpanList } from '@/components/traces/SpanList';
import { SpanTree } from '@/components/traces/SpanTree';
import { JsonViewer } from '@/components/traces/JsonViewer';
import { GraphInfo } from '@/components/traces/GraphInfo';
import { NodeExecutionPath } from '@/components/traces/NodeExecutionPath';

export function TraceDetail() {
  const { traceId } = useParams<{ traceId: string }>();
  const navigate = useNavigate();
  const [trace, setTrace] = useState<Trace | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [viewMode, setViewMode] = useState<'list' | 'tree'>('list');

  useEffect(() => {
    if (traceId) {
      loadTrace();
    }
  }, [traceId]);

  async function loadTrace() {
    if (!traceId) return;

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
    navigate('/traces');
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

      {/* Graph Info Section (LangGraph metadata) */}
      <GraphInfo trace={trace} />

      {/* Node Execution Path (for LangGraph traces) */}
      {trace.spans?.some(s => s.span_type === 'node') && (
        <div className="rounded-lg border bg-card p-4">
          <div className="flex items-center gap-2 mb-3">
            <h3 className="text-sm font-semibold uppercase tracking-wide text-muted-foreground">
              Graph Execution Flow
            </h3>
          </div>
          <NodeExecutionPath trace={trace} />
        </div>
      )}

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

            {/* View Mode Toggle */}
            <div className="flex items-center gap-2">
              <button
                onClick={() => setViewMode('list')}
                className={`px-3 py-1.5 text-sm rounded-md transition-colors ${
                  viewMode === 'list'
                    ? 'bg-primary text-primary-foreground'
                    : 'bg-muted hover:bg-muted/80'
                }`}
              >
                📋 List View
              </button>
              <button
                onClick={() => setViewMode('tree')}
                className={`px-3 py-1.5 text-sm rounded-md transition-colors ${
                  viewMode === 'tree'
                    ? 'bg-primary text-primary-foreground'
                    : 'bg-muted hover:bg-muted/80'
                }`}
              >
                🌳 Tree View
              </button>
            </div>
          </div>

          {/* Render based on view mode */}
          {viewMode === 'list' ? (
            <SpanList spans={trace.spans} />
          ) : (
            <SpanTree spans={trace.spans} />
          )}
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
