import { CheckCircle2, XCircle, ChevronRight } from 'lucide-react';
import type { Trace } from '@/api/client';
import { formatDuration, formatRelativeTime, formatAbsoluteTime } from '@/utils/formatters';
import { cn } from '@/utils/cn';

interface TraceTableProps {
  traces: Trace[];
  onTraceClick?: (traceId: string) => void;
}

export function TraceTable({ traces, onTraceClick }: TraceTableProps) {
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
              <th className="px-4 py-3 text-left text-xs font-medium text-muted-foreground uppercase tracking-wider">
                Status
              </th>
              <th className="px-4 py-3 text-left text-xs font-medium text-muted-foreground uppercase tracking-wider">
                Name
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
            {traces.map((trace) => (
              <tr
                key={trace.id}
                onClick={() => onTraceClick?.(trace.id)}
                className={cn(
                  "hover:bg-accent cursor-pointer transition-colors"
                )}
              >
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

                {/* Name */}
                <td className="px-4 py-3">
                  <div className="flex flex-col">
                    <span className="text-sm font-medium">{trace.name}</span>
                    <span className="text-xs text-muted-foreground font-mono truncate max-w-xs">
                      {trace.id}
                    </span>
                  </div>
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
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
