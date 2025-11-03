import { useState } from 'react';
import { CheckCircle2, XCircle, ChevronRight, ChevronDown } from 'lucide-react';
import type { Trace } from '@/api/client';
import { formatDuration, formatRelativeTime, formatAbsoluteTime } from '@/utils/formatters';
import { cn } from '@/utils/cn';
import { NodeExecutionPath } from './NodeExecutionPath';

interface TraceTableProps {
  traces: Trace[];
  onTraceClick?: (traceId: string) => void;
}

export function TraceTable({ traces, onTraceClick }: TraceTableProps) {
  const [expandedRows, setExpandedRows] = useState<Set<string>>(new Set());

  const toggleRow = (traceId: string, e: React.MouseEvent) => {
    e.stopPropagation();
    setExpandedRows((prev) => {
      const next = new Set(prev);
      if (next.has(traceId)) {
        next.delete(traceId);
      } else {
        next.add(traceId);
      }
      return next;
    });
  };
  if (traces.length === 0) {
    return (
      <div className="text-center py-12 border rounded-lg">
        <p className="text-muted-foreground">No traces found</p>
        <p className="text-sm text-muted-foreground mt-1">
          Try adjusting your filters or create some traces
        </p>
      </div>
    );
  }

  return (
    <div className="border rounded-lg overflow-hidden">
      <div className="overflow-x-auto">
        <table className="w-full">
          <thead className="bg-muted/50">
            <tr className="border-b">
              <th className="px-4 py-3 text-left text-xs font-medium text-muted-foreground uppercase tracking-wider w-10">
              </th>
              <th className="px-4 py-3 text-left text-xs font-medium text-muted-foreground uppercase tracking-wider">
                Status
              </th>
              <th className="px-4 py-3 text-left text-xs font-medium text-muted-foreground uppercase tracking-wider">
                Name
              </th>
              <th className="px-4 py-3 text-left text-xs font-medium text-muted-foreground uppercase tracking-wider">
                Execution Path
              </th>
              <th className="px-4 py-3 text-left text-xs font-medium text-muted-foreground uppercase tracking-wider">
                Duration
              </th>
              <th className="px-4 py-3 text-left text-xs font-medium text-muted-foreground uppercase tracking-wider">
                Spans
              </th>
              <th className="px-4 py-3 text-left text-xs font-medium text-muted-foreground uppercase tracking-wider">
                Created
              </th>
              <th className="px-4 py-3 text-left text-xs font-medium text-muted-foreground uppercase tracking-wider w-10">
              </th>
            </tr>
          </thead>
          <tbody className="bg-background divide-y">
            {traces.map((trace) => {
              const isExpanded = expandedRows.has(trace.id);
              const hasSpans = trace.spans && trace.spans.length > 0;

              return (
                <>
                  <tr
                    key={trace.id}
                    onClick={() => onTraceClick?.(trace.id)}
                    className={cn(
                      "hover:bg-accent cursor-pointer transition-colors"
                    )}
                  >
                    {/* Expand/Collapse Button */}
                    <td className="px-4 py-3">
                      {hasSpans && (
                        <button
                          onClick={(e) => toggleRow(trace.id, e)}
                          className="hover:bg-accent/50 rounded p-1 transition-colors"
                        >
                          {isExpanded ? (
                            <ChevronDown className="h-4 w-4 text-muted-foreground" />
                          ) : (
                            <ChevronRight className="h-4 w-4 text-muted-foreground" />
                          )}
                        </button>
                      )}
                    </td>

                    {/* Status */}
                    <td className="px-4 py-3">
                      <div className="flex items-center gap-2">
                        {trace.error ? (
                          <>
                            <XCircle className="h-4 w-4 text-red-500" />
                            <span className="text-xs text-red-600 dark:text-red-400">Error</span>
                          </>
                        ) : (
                          <>
                            <CheckCircle2 className="h-4 w-4 text-green-500" />
                            <span className="text-xs text-green-600 dark:text-green-400">Success</span>
                          </>
                        )}
                      </div>
                    </td>

                    {/* Name with Metadata Badges */}
                    <td className="px-4 py-3">
                      <div className="flex flex-col gap-1">
                        <div className="flex items-center gap-2 flex-wrap">
                          <span className="text-sm font-medium">{trace.name}</span>
                          {trace.metadata?.type && (
                            <span className="px-1.5 py-0.5 bg-gray-100 dark:bg-gray-800 text-gray-700 dark:text-gray-300 text-xs rounded">
                              {trace.metadata.type}
                            </span>
                          )}
                          {trace.metadata?.framework && (
                            <span className="px-1.5 py-0.5 bg-purple-100 dark:bg-purple-950 text-purple-700 dark:text-purple-300 text-xs rounded">
                              {trace.metadata.framework}
                            </span>
                          )}
                        </div>
                        {trace.metadata?.nodes_executed !== undefined && (
                          <span className="text-xs text-muted-foreground">
                            {trace.metadata.nodes_executed} nodes executed
                          </span>
                        )}
                        <span className="text-xs text-muted-foreground font-mono truncate max-w-xs">
                          {trace.id}
                        </span>
                      </div>
                    </td>

                    {/* Execution Path */}
                    <td className="px-4 py-3">
                      <NodeExecutionPath trace={trace} />
                    </td>

                    {/* Duration */}
                    <td className="px-4 py-3">
                      <span className="text-sm font-mono">{formatDuration(trace.duration_ms)}</span>
                    </td>

                    {/* Spans */}
                    <td className="px-4 py-3">
                      <span className="text-sm">
                        {trace.spans?.length || 0}
                      </span>
                    </td>

                    {/* Created */}
                    <td className="px-4 py-3">
                      <div className="flex flex-col">
                        <span className="text-sm">{formatRelativeTime(trace.created_at)}</span>
                        <span className="text-xs text-muted-foreground">
                          {formatAbsoluteTime(trace.created_at)}
                        </span>
                      </div>
                    </td>

                    {/* Arrow */}
                    <td className="px-4 py-3">
                      <ChevronRight className="h-4 w-4 text-muted-foreground" />
                    </td>
                  </tr>

                  {/* Expanded Row with Timeline */}
                  {isExpanded && hasSpans && (
                    <tr key={`${trace.id}-expanded`}>
                      <td colSpan={8} className="bg-accent/30 px-4 py-4">
                        <div className="text-sm space-y-2">
                          <div className="font-medium text-muted-foreground mb-2">Span Timeline:</div>
                          {trace.spans?.map((span) => (
                            <div key={span.id} className="flex items-center gap-2 font-mono text-xs">
                              <span className="text-muted-foreground">
                                {span.span_type === 'node' ? '  ├─' : ''}
                              </span>
                              <span className={cn(
                                "px-2 py-0.5 rounded font-medium",
                                span.span_type === 'node'
                                  ? "bg-blue-100 text-blue-700 dark:bg-blue-950 dark:text-blue-300"
                                  : "bg-green-100 text-green-700 dark:bg-green-950 dark:text-green-300"
                              )}>
                                {span.span_type}
                              </span>
                              <span className="text-foreground">{span.name}</span>
                              <span className="text-muted-foreground">
                                {formatDuration(span.metadata?.duration_ms || span.duration_ms)}
                              </span>
                              {span.error && (
                                <span className="px-2 py-0.5 bg-red-100 text-red-700 dark:bg-red-950 dark:text-red-300 rounded text-xs">
                                  ERROR
                                </span>
                              )}
                            </div>
                          ))}
                        </div>
                      </td>
                    </tr>
                  )}
                </>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}
