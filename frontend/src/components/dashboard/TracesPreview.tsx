import { CheckCircle2, XCircle, Clock } from 'lucide-react';
import type { Trace } from '@/api/client';
import { formatDuration, formatRelativeTime } from '@/utils/formatters';
import { cn } from '@/utils/cn';

interface TracesPreviewProps {
  traces: Trace[];
  onTraceClick?: (traceId: string) => void;
}

export function TracesPreview({ traces, onTraceClick }: TracesPreviewProps) {
  if (traces.length === 0) {
    return (
      <div className="text-center py-12 text-muted-foreground">
        <Clock className="h-12 w-12 mx-auto mb-3 opacity-20" />
        <p className="text-sm">No traces yet</p>
        <p className="text-xs mt-1">Start using Meerkat in your code to see traces here</p>
      </div>
    );
  }

  return (
    <div className="space-y-2">
      {traces.map((trace) => (
        <div
          key={trace.id}
          onClick={() => onTraceClick?.(trace.id)}
          className={cn(
            "flex items-center gap-3 p-3 rounded-md border",
            "hover:bg-accent cursor-pointer transition-colors"
          )}
        >
          {/* Status Icon */}
          <div className="flex-shrink-0">
            {trace.error ? (
              <XCircle className="h-5 w-5 text-red-500" />
            ) : (
              <CheckCircle2 className="h-5 w-5 text-green-500" />
            )}
          </div>

          {/* Trace Info */}
          <div className="flex-1 min-w-0">
            <p className="text-sm font-medium truncate">{trace.name}</p>
            <p className="text-xs text-muted-foreground">
              {formatRelativeTime(trace.created_at)}
            </p>
          </div>

          {/* Duration */}
          <div className="flex-shrink-0 text-right">
            <p className="text-xs font-mono text-muted-foreground">
              {formatDuration(trace.duration_ms)}
            </p>
            {trace.spans && trace.spans.length > 0 && (
              <p className="text-xs text-muted-foreground">
                {trace.spans.length} {trace.spans.length === 1 ? 'span' : 'spans'}
              </p>
            )}
          </div>
        </div>
      ))}
    </div>
  );
}
