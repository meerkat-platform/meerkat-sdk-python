import { CheckCircle2, XCircle, Clock, Calendar, Hash } from 'lucide-react';
import type { Trace } from '@/api/client';
import { formatDuration, formatAbsoluteTime, formatCost } from '@/utils/formatters';
import { cn } from '@/utils/cn';

interface TraceHeaderProps {
  trace: Trace;
}

export function TraceHeader({ trace }: TraceHeaderProps) {
  const hasError = !!trace.error;
  const totalCost = trace.spans?.reduce((sum, span) => sum + (span.cost_usd || 0), 0) || 0;
  const totalTokens = {
    input: trace.spans?.reduce((sum, span) => sum + (span.tokens_input || 0), 0) || 0,
    output: trace.spans?.reduce((sum, span) => sum + (span.tokens_output || 0), 0) || 0,
  };

  // Check if updated_at is different from created_at
  const hasUpdated = trace.updated_at && trace.updated_at !== trace.created_at;

  return (
    <div className="rounded-lg border bg-card p-6 space-y-4">
      {/* Title and Status */}
      <div className="flex items-start justify-between">
        <div className="flex-1">
          <div className="flex items-center gap-3 mb-2">
            {hasError ? (
              <XCircle className="h-6 w-6 text-red-500 flex-shrink-0" />
            ) : (
              <CheckCircle2 className="h-6 w-6 text-green-500 flex-shrink-0" />
            )}
            <h2 className="text-2xl font-bold">{trace.name}</h2>
          </div>

          <div className="flex items-center gap-2 flex-wrap">
            <div className="flex items-center gap-2 text-sm text-muted-foreground font-mono">
              <Hash className="h-3 w-3" />
              <span>{trace.id}</span>
            </div>
            {trace.project_id && (
              <span className="px-2 py-0.5 bg-secondary text-secondary-foreground text-xs rounded">
                Project: {trace.project_id}
              </span>
            )}
          </div>
        </div>

        <div className={cn(
          "px-3 py-1 rounded-full text-sm font-medium",
          hasError
            ? "bg-red-100 dark:bg-red-950 text-red-700 dark:text-red-300"
            : "bg-green-100 dark:bg-green-950 text-green-700 dark:text-green-300"
        )}>
          {hasError ? "Failed" : "Success"}
        </div>
      </div>

      {/* Error Message */}
      {hasError && (
        <div className="rounded-md bg-red-50 dark:bg-red-950/50 border border-red-200 dark:border-red-800 p-4">
          <p className="text-sm font-medium text-red-900 dark:text-red-100 mb-1">Error</p>
          <p className="text-sm text-red-700 dark:text-red-300 font-mono">{trace.error}</p>
        </div>
      )}

      {/* Metadata Grid */}
      <div className={`grid grid-cols-2 md:grid-cols-${hasUpdated ? '5' : '4'} gap-4 pt-4 border-t`}>
        <div>
          <div className="flex items-center gap-2 text-xs text-muted-foreground mb-1">
            <Clock className="h-3 w-3" />
            <span>Duration</span>
          </div>
          <p className="text-sm font-semibold">{formatDuration(trace.duration_ms)}</p>
        </div>

        <div>
          <div className="flex items-center gap-2 text-xs text-muted-foreground mb-1">
            <Calendar className="h-3 w-3" />
            <span>Created</span>
          </div>
          <p className="text-sm font-semibold">{formatAbsoluteTime(trace.created_at)}</p>
        </div>

        {hasUpdated && (
          <div>
            <div className="flex items-center gap-2 text-xs text-muted-foreground mb-1">
              <Calendar className="h-3 w-3" />
              <span>Updated</span>
            </div>
            <p className="text-sm font-semibold">{formatAbsoluteTime(trace.updated_at!)}</p>
          </div>
        )}

        <div>
          <div className="text-xs text-muted-foreground mb-1">Tokens</div>
          <p className="text-sm font-semibold">
            {totalTokens.input + totalTokens.output > 0 ? (
              <>
                <span className="text-muted-foreground">↓</span> {totalTokens.input.toLocaleString()}{' '}
                <span className="text-muted-foreground">↑</span> {totalTokens.output.toLocaleString()}
              </>
            ) : (
              'N/A'
            )}
          </p>
        </div>

        <div>
          <div className="text-xs text-muted-foreground mb-1">Cost</div>
          <p className="text-sm font-semibold">{formatCost(totalCost)}</p>
        </div>
      </div>

      {/* Tags */}
      {trace.tags && trace.tags.length > 0 && (
        <div className="pt-4 border-t">
          <p className="text-xs text-muted-foreground mb-2">Tags</p>
          <div className="flex flex-wrap gap-2">
            {trace.tags.map((tag, idx) => (
              <span
                key={idx}
                className="px-2 py-1 bg-secondary text-secondary-foreground text-xs rounded-md"
              >
                {tag}
              </span>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
