import { Network, GitBranch, Activity } from 'lucide-react';
import type { Trace } from '@/api/client';

interface GraphInfoProps {
  trace: Trace;
}

/**
 * Displays LangGraph-specific metadata prominently.
 * Only renders if the trace has graph framework metadata.
 */
export function GraphInfo({ trace }: GraphInfoProps) {
  const { metadata } = trace;

  // Only show for graph/framework traces
  if (!metadata?.framework) {
    return null;
  }

  const framework = metadata.framework;
  const graphType = metadata.type || 'unknown';
  const graphName = metadata.graph_name || trace.name.split('.').pop();
  const nodesExecuted = metadata.nodes_executed;

  // Format graph type for display
  const formatGraphType = (type: string): string => {
    if (type === 'graph_stream') return 'Stream Mode';
    if (type === 'graph') return 'Invoke Mode';
    if (type === 'message_graph') return 'Message Graph';
    return type;
  };

  return (
    <div className="border rounded-lg p-4 bg-card">
      <div className="flex items-center gap-2 mb-3">
        <Network className="h-5 w-5 text-primary" />
        <h3 className="font-semibold text-sm uppercase tracking-wide text-muted-foreground">
          Graph Info
        </h3>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {/* Framework and Type */}
        <div className="space-y-2">
          <div className="flex items-center gap-2">
            <span className="text-xs text-muted-foreground">Framework:</span>
            <span className="px-2 py-1 bg-purple-100 text-purple-700 dark:bg-purple-950 dark:text-purple-300 text-xs font-medium rounded">
              {framework}
            </span>
          </div>

          <div className="flex items-center gap-2">
            <span className="text-xs text-muted-foreground">Type:</span>
            <span className="px-2 py-1 bg-blue-100 text-blue-700 dark:bg-blue-950 dark:text-blue-300 text-xs font-medium rounded">
              {formatGraphType(graphType)}
            </span>
          </div>
        </div>

        {/* Graph Name and Nodes */}
        <div className="space-y-2">
          {graphName && (
            <div className="flex items-center gap-2">
              <GitBranch className="h-3.5 w-3.5 text-muted-foreground" />
              <span className="text-xs text-muted-foreground">Graph:</span>
              <span className="text-sm font-mono">{graphName}</span>
            </div>
          )}

          {nodesExecuted !== undefined && (
            <div className="flex items-center gap-2">
              <Activity className="h-3.5 w-3.5 text-muted-foreground" />
              <span className="text-xs text-muted-foreground">Nodes:</span>
              <span className="text-sm font-medium">
                {nodesExecuted} executed
              </span>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
