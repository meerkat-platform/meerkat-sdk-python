import type { Span } from '@/api/client';
import { formatDuration } from '@/utils/formatters';
import { cn } from '@/utils/cn';

interface TraceTimelineProps {
  spans: Span[];
  totalDuration: number;
}

export function TraceTimeline({ spans, totalDuration }: TraceTimelineProps) {
  if (!spans || spans.length === 0) {
    return (
      <div className="text-center py-8 text-muted-foreground">
        <p className="text-sm">No timeline data available</p>
      </div>
    );
  }

  // Find earliest start time to use as baseline
  const startTimes = spans.map(s => new Date(s.start_time).getTime());
  const baselineTime = Math.min(...startTimes);

  // Calculate position and width for each span
  const timelineItems = spans.map(span => {
    const spanStart = new Date(span.start_time).getTime();
    const spanDuration = span.duration_ms || 0;

    const offsetMs = spanStart - baselineTime;
    const offsetPercent = totalDuration > 0 ? (offsetMs / totalDuration) * 100 : 0;
    const widthPercent = totalDuration > 0 ? (spanDuration / totalDuration) * 100 : 0;

    return {
      span,
      offsetPercent: Math.max(0, Math.min(100, offsetPercent)),
      widthPercent: Math.max(1, Math.min(100 - offsetPercent, widthPercent)), // Min 1% width for visibility
    };
  });

  // Sort by offset (start time)
  const sortedItems = [...timelineItems].sort((a, b) => a.offsetPercent - b.offsetPercent);

  // Determine span type color
  const getSpanColor = (type: string) => {
    switch (type.toLowerCase()) {
      case 'llm':
        return 'bg-blue-500';
      case 'tool':
        return 'bg-green-500';
      case 'agent':
        return 'bg-purple-500';
      case 'chain':
        return 'bg-orange-500';
      case 'node':
        return 'bg-indigo-500';
      default:
        return 'bg-gray-500';
    }
  };

  return (
    <div className="space-y-3">
      {/* Timeline Header */}
      <div className="flex items-center justify-between text-xs text-muted-foreground px-1">
        <span>0ms</span>
        <span>Timeline</span>
        <span>{formatDuration(totalDuration)}</span>
      </div>

      {/* Timeline Track */}
      <div className="relative h-2 bg-muted rounded-full overflow-hidden">
        {sortedItems.map((item) => (
          <div
            key={item.span.id}
            className={cn(
              "absolute h-full transition-all hover:h-3 hover:-translate-y-0.5",
              getSpanColor(item.span.span_type),
              item.span.error && "bg-red-500"
            )}
            style={{
              left: `${item.offsetPercent}%`,
              width: `${item.widthPercent}%`,
            }}
            title={`${item.span.name} (${formatDuration(item.span.duration_ms)})`}
          />
        ))}
      </div>

      {/* Legend */}
      <div className="space-y-2">
        {sortedItems.map((item, idx) => (
          <div
            key={item.span.id}
            className="flex items-center gap-2 text-sm"
          >
            <div className={cn(
              "h-3 w-3 rounded-sm flex-shrink-0",
              getSpanColor(item.span.span_type),
              item.span.error && "bg-red-500"
            )} />

            <span className="text-xs text-muted-foreground w-4">#{idx + 1}</span>

            <span className="flex-1 truncate">{item.span.name}</span>

            <span className="text-xs font-mono text-muted-foreground">
              {formatDuration(item.span.duration_ms)}
            </span>
          </div>
        ))}
      </div>

      {/* Type Legend */}
      <div className="flex flex-wrap gap-3 pt-2 border-t">
        <div className="flex items-center gap-1.5 text-xs">
          <div className="h-2.5 w-2.5 rounded-sm bg-purple-500" />
          <span className="text-muted-foreground">Agent</span>
        </div>
        <div className="flex items-center gap-1.5 text-xs">
          <div className="h-2.5 w-2.5 rounded-sm bg-indigo-500" />
          <span className="text-muted-foreground">Node</span>
        </div>
        <div className="flex items-center gap-1.5 text-xs">
          <div className="h-2.5 w-2.5 rounded-sm bg-blue-500" />
          <span className="text-muted-foreground">LLM</span>
        </div>
        <div className="flex items-center gap-1.5 text-xs">
          <div className="h-2.5 w-2.5 rounded-sm bg-green-500" />
          <span className="text-muted-foreground">Tool</span>
        </div>
        <div className="flex items-center gap-1.5 text-xs">
          <div className="h-2.5 w-2.5 rounded-sm bg-orange-500" />
          <span className="text-muted-foreground">Chain</span>
        </div>
        <div className="flex items-center gap-1.5 text-xs">
          <div className="h-2.5 w-2.5 rounded-sm bg-red-500" />
          <span className="text-muted-foreground">Error</span>
        </div>
      </div>
    </div>
  );
}
