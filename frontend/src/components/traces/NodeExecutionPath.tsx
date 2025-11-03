import { ChevronRight } from 'lucide-react';
import type { Trace, Span } from '@/api/client';
import { formatDuration } from '@/utils/formatters';
import { cn } from '@/utils/cn';

interface NodeExecutionPathProps {
  trace: Trace;
}

interface NodeInfo {
  name: string;
  duration: number;
  hasError: boolean;
}

/**
 * Displays the execution path of nodes in a LangGraph trace.
 * Shows nodes as badges with arrows between them.
 */
export function NodeExecutionPath({ trace }: NodeExecutionPathProps) {
  if (!trace.spans || trace.spans.length === 0) {
    return <span className="text-xs text-muted-foreground">No nodes</span>;
  }

  // Extract node spans and sort by execution order
  const nodes: NodeInfo[] = trace.spans
    .filter((span: Span) => span.span_type === 'node')
    .sort((a: Span, b: Span) => {
      const indexA = a.metadata?.node_index ?? 0;
      const indexB = b.metadata?.node_index ?? 0;
      return indexA - indexB;
    })
    .map((span: Span) => ({
      name: span.metadata?.node_name || extractNodeNameFromSpan(span.name),
      duration: span.metadata?.duration_ms || span.duration_ms || 0,
      hasError: !!span.error,
    }));

  if (nodes.length === 0) {
    return <span className="text-xs text-muted-foreground">-</span>;
  }

  return (
    <div className="flex items-center gap-1 flex-wrap">
      {nodes.map((node, idx) => (
        <div key={idx} className="flex items-center gap-1">
          <span
            className={cn(
              "px-2 py-0.5 rounded text-xs font-medium whitespace-nowrap",
              node.hasError
                ? "bg-red-100 text-red-700 dark:bg-red-950 dark:text-red-300"
                : "bg-blue-100 text-blue-700 dark:bg-blue-950 dark:text-blue-300"
            )}
            title={`${node.name} (${formatDuration(node.duration)})`}
          >
            {node.name}
          </span>
          {idx < nodes.length - 1 && (
            <ChevronRight className="h-3 w-3 text-muted-foreground flex-shrink-0" />
          )}
        </div>
      ))}
    </div>
  );
}

/**
 * Extract node name from span name like "node.values" -> "values"
 */
function extractNodeNameFromSpan(spanName: string): string {
  if (spanName.startsWith('node.')) {
    return spanName.substring(5);
  }
  return spanName;
}
