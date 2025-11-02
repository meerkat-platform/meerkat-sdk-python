import { useState } from 'react';
import { ChevronDown, ChevronRight, Clock, DollarSign } from 'lucide-react';
import type { Span } from '@/api/client';
import { formatDuration, formatCost } from '@/utils/formatters';
import { JsonViewer } from './JsonViewer';
import { cn } from '@/utils/cn';

interface SpanListProps {
  spans: Span[];
}

export function SpanList({ spans }: SpanListProps) {
  if (!spans || spans.length === 0) {
    return (
      <div className="text-center py-8 text-muted-foreground">
        <p className="text-sm">No spans recorded</p>
      </div>
    );
  }

  // Sort spans by start time
  const sortedSpans = [...spans].sort((a, b) =>
    new Date(a.start_time).getTime() - new Date(b.start_time).getTime()
  );

  return (
    <div className="space-y-3">
      {sortedSpans.map((span, index) => (
        <SpanItem key={span.id} span={span} index={index + 1} />
      ))}
    </div>
  );
}

interface SpanItemProps {
  span: Span;
  index: number;
}

function SpanItem({ span, index }: SpanItemProps) {
  const [expanded, setExpanded] = useState(false);

  // Determine span type color
  const getSpanTypeColor = (type: string) => {
    switch (type.toLowerCase()) {
      case 'llm':
        return 'bg-blue-100 dark:bg-blue-950 text-blue-700 dark:text-blue-300';
      case 'tool':
        return 'bg-green-100 dark:bg-green-950 text-green-700 dark:text-green-300';
      case 'agent':
        return 'bg-purple-100 dark:bg-purple-950 text-purple-700 dark:text-purple-300';
      case 'chain':
        return 'bg-orange-100 dark:bg-orange-950 text-orange-700 dark:text-orange-300';
      default:
        return 'bg-gray-100 dark:bg-gray-950 text-gray-700 dark:text-gray-300';
    }
  };

  const hasError = !!span.error;

  return (
    <div className="rounded-lg border bg-card">
      {/* Span Header - Always Visible */}
      <button
        onClick={() => setExpanded(!expanded)}
        className="w-full px-4 py-3 flex items-center gap-3 hover:bg-accent/50 transition-colors text-left"
      >
        {/* Expand Icon */}
        {expanded ? (
          <ChevronDown className="h-4 w-4 flex-shrink-0" />
        ) : (
          <ChevronRight className="h-4 w-4 flex-shrink-0" />
        )}

        {/* Span Number */}
        <span className="text-xs font-medium text-muted-foreground w-6">
          #{index}
        </span>

        {/* Span Type Badge */}
        <span className={cn(
          "px-2 py-1 rounded text-xs font-medium flex-shrink-0",
          getSpanTypeColor(span.span_type)
        )}>
          {span.span_type}
        </span>

        {/* Span Name */}
        <span className="flex-1 font-medium truncate">{span.name}</span>

        {/* Duration */}
        <div className="flex items-center gap-1 text-sm text-muted-foreground">
          <Clock className="h-3 w-3" />
          <span className="font-mono">{formatDuration(span.duration_ms)}</span>
        </div>

        {/* Cost */}
        {span.cost_usd !== undefined && span.cost_usd > 0 && (
          <div className="flex items-center gap-1 text-sm text-muted-foreground">
            <DollarSign className="h-3 w-3" />
            <span className="font-mono">{formatCost(span.cost_usd)}</span>
          </div>
        )}

        {/* Error Indicator */}
        {hasError && (
          <span className="px-2 py-1 bg-red-100 dark:bg-red-950 text-red-700 dark:text-red-300 text-xs rounded">
            Error
          </span>
        )}
      </button>

      {/* Span Details - Shown When Expanded */}
      {expanded && (
        <div className="px-4 pb-4 space-y-4 border-t">
          {/* Metadata */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 pt-4">
            <div>
              <p className="text-xs text-muted-foreground mb-1">Span ID</p>
              <p className="text-xs font-mono truncate">{span.id}</p>
            </div>

            {span.parent_span_id && (
              <div>
                <p className="text-xs text-muted-foreground mb-1">Parent Span</p>
                <p className="text-xs font-mono truncate">{span.parent_span_id}</p>
              </div>
            )}

            {(span.tokens_input || span.tokens_output) && (
              <div>
                <p className="text-xs text-muted-foreground mb-1">Tokens</p>
                <p className="text-xs font-mono">
                  <span className="text-muted-foreground">↓</span> {span.tokens_input || 0}{' '}
                  <span className="text-muted-foreground">↑</span> {span.tokens_output || 0}
                </p>
              </div>
            )}

            <div>
              <p className="text-xs text-muted-foreground mb-1">Started</p>
              <p className="text-xs">
                {new Date(span.start_time).toLocaleTimeString()}
              </p>
            </div>
          </div>

          {/* Error Message */}
          {hasError && (
            <div className="rounded-md bg-red-50 dark:bg-red-950/50 border border-red-200 dark:border-red-800 p-3">
              <p className="text-xs font-medium text-red-900 dark:text-red-100 mb-1">Error</p>
              <p className="text-xs text-red-700 dark:text-red-300 font-mono">{span.error}</p>
            </div>
          )}

          {/* Input Data */}
          {span.input_data && (
            <div>
              <JsonViewer data={span.input_data} title="Input" />
            </div>
          )}

          {/* Output Data */}
          {span.output_data && (
            <div>
              <JsonViewer data={span.output_data} title="Output" />
            </div>
          )}

          {/* Metadata */}
          {span.metadata && Object.keys(span.metadata).length > 0 && (
            <div>
              <JsonViewer data={span.metadata} title="Metadata" />
            </div>
          )}
        </div>
      )}
    </div>
  );
}
