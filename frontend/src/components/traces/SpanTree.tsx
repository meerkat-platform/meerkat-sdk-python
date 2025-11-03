import { useState } from 'react';
import { ChevronRight, ChevronDown, AlertCircle } from 'lucide-react';
import type { Span } from '@/api/client';
import { formatDuration } from '@/utils/formatters';
import { cn } from '@/utils/cn';
import { JsonViewer } from './JsonViewer';

interface SpanTreeProps {
  spans: Span[];
}

interface SpanNode {
  span: Span;
  children: SpanNode[];
  depth: number;
}

/**
 * Displays spans in a hierarchical tree view showing parent-child relationships.
 */
export function SpanTree({ spans }: SpanTreeProps) {
  if (!spans || spans.length === 0) {
    return (
      <div className="text-center py-4 text-muted-foreground text-sm">
        No spans to display
      </div>
    );
  }

  // Build tree structure
  const tree = buildSpanTree(spans);

  return (
    <div className="space-y-1">
      {tree.map((node) => (
        <TreeNode key={node.span.id} node={node} />
      ))}
    </div>
  );
}

/**
 * Builds a tree structure from flat span list using parent_span_id.
 */
function buildSpanTree(spans: Span[]): SpanNode[] {
  // Create a map of span ID to span for quick lookup
  const spanMap = new Map<string, Span>();
  spans.forEach(span => spanMap.set(span.id, span));

  // Create node map
  const nodeMap = new Map<string, SpanNode>();
  spans.forEach(span => {
    nodeMap.set(span.id, {
      span,
      children: [],
      depth: 0,
    });
  });

  // Build tree by linking parents and children
  const roots: SpanNode[] = [];

  spans.forEach(span => {
    const node = nodeMap.get(span.id)!;

    if (span.parent_span_id && nodeMap.has(span.parent_span_id)) {
      // Has parent - add to parent's children
      const parent = nodeMap.get(span.parent_span_id)!;
      parent.children.push(node);
      node.depth = parent.depth + 1;
    } else {
      // No parent - it's a root node
      roots.push(node);
    }
  });

  // Sort children by start time
  const sortChildren = (node: SpanNode) => {
    node.children.sort((a, b) =>
      new Date(a.span.start_time).getTime() - new Date(b.span.start_time).getTime()
    );
    node.children.forEach(sortChildren);
  };

  roots.forEach(sortChildren);

  // Sort roots by start time
  roots.sort((a, b) =>
    new Date(a.span.start_time).getTime() - new Date(b.span.start_time).getTime()
  );

  return roots;
}

/**
 * Recursive tree node component.
 */
function TreeNode({ node }: { node: SpanNode }) {
  const [expanded, setExpanded] = useState(true);
  const [detailsExpanded, setDetailsExpanded] = useState(false);

  const hasChildren = node.children.length > 0;
  const indent = node.depth * 24; // 24px per level

  // Get span type color
  const getTypeColor = (type: string) => {
    switch (type.toLowerCase()) {
      case 'llm':
        return 'bg-blue-100 text-blue-700 dark:bg-blue-950 dark:text-blue-300';
      case 'tool':
        return 'bg-green-100 text-green-700 dark:bg-green-950 dark:text-green-300';
      case 'agent':
        return 'bg-purple-100 text-purple-700 dark:bg-purple-950 dark:text-purple-300';
      case 'chain':
        return 'bg-orange-100 text-orange-700 dark:bg-orange-950 dark:text-orange-300';
      case 'node':
        return 'bg-indigo-100 text-indigo-700 dark:bg-indigo-950 dark:text-indigo-300';
      default:
        return 'bg-gray-100 text-gray-700 dark:bg-gray-800 dark:text-gray-300';
    }
  };

  return (
    <div>
      {/* Span Row */}
      <div
        className={cn(
          "group flex items-center gap-2 py-2 px-3 rounded hover:bg-accent transition-colors cursor-pointer",
          detailsExpanded && "bg-accent/50"
        )}
        style={{ paddingLeft: `${indent + 12}px` }}
        onClick={() => setDetailsExpanded(!detailsExpanded)}
      >
        {/* Tree Lines */}
        <span className="text-muted-foreground font-mono text-xs flex-shrink-0 w-4">
          {node.depth > 0 ? (hasChildren ? '├─' : '└─') : ''}
        </span>

        {/* Expand/Collapse Button (for children) */}
        <button
          onClick={(e) => {
            e.stopPropagation();
            setExpanded(!expanded);
          }}
          className={cn(
            "flex-shrink-0 hover:bg-accent/50 rounded p-0.5",
            !hasChildren && "invisible"
          )}
        >
          {expanded ? (
            <ChevronDown className="h-3.5 w-3.5 text-muted-foreground" />
          ) : (
            <ChevronRight className="h-3.5 w-3.5 text-muted-foreground" />
          )}
        </button>

        {/* Span Type Badge */}
        <span className={cn(
          "px-2 py-0.5 rounded text-xs font-medium flex-shrink-0",
          getTypeColor(node.span.span_type)
        )}>
          {node.span.span_type}
        </span>

        {/* Span Name */}
        <span className="flex-1 text-sm font-mono truncate">
          {node.span.name}
        </span>

        {/* Duration */}
        <span className="text-xs font-mono text-muted-foreground flex-shrink-0">
          {formatDuration(node.span.metadata?.duration_ms || node.span.duration_ms)}
        </span>

        {/* Error Indicator */}
        {node.span.error && (
          <AlertCircle className="h-4 w-4 text-red-500 flex-shrink-0" />
        )}

        {/* Expand Details Indicator */}
        <ChevronRight className={cn(
          "h-3.5 w-3.5 text-muted-foreground flex-shrink-0 transition-transform",
          detailsExpanded && "rotate-90"
        )} />
      </div>

      {/* Span Details (expanded) */}
      {detailsExpanded && (
        <div
          className="ml-8 mt-1 mb-2 p-3 rounded border bg-muted/30 text-sm space-y-2"
          style={{ marginLeft: `${indent + 32}px` }}
        >
          <div className="grid grid-cols-2 gap-2 text-xs">
            <div>
              <span className="text-muted-foreground">Span ID:</span>
              <span className="ml-2 font-mono">{node.span.id}</span>
            </div>
            {node.span.parent_span_id && (
              <div>
                <span className="text-muted-foreground">Parent ID:</span>
                <span className="ml-2 font-mono">{node.span.parent_span_id}</span>
              </div>
            )}
            <div>
              <span className="text-muted-foreground">Start:</span>
              <span className="ml-2 font-mono">
                {new Date(node.span.start_time).toLocaleTimeString()}
              </span>
            </div>
            {node.span.end_time && (
              <div>
                <span className="text-muted-foreground">End:</span>
                <span className="ml-2 font-mono">
                  {new Date(node.span.end_time).toLocaleTimeString()}
                </span>
              </div>
            )}
            {node.span.tokens_input !== undefined && (
              <div>
                <span className="text-muted-foreground">Tokens In:</span>
                <span className="ml-2">{node.span.tokens_input.toLocaleString()}</span>
              </div>
            )}
            {node.span.tokens_output !== undefined && (
              <div>
                <span className="text-muted-foreground">Tokens Out:</span>
                <span className="ml-2">{node.span.tokens_output.toLocaleString()}</span>
              </div>
            )}
            {node.span.cost_usd !== undefined && (
              <div>
                <span className="text-muted-foreground">Cost:</span>
                <span className="ml-2">${node.span.cost_usd.toFixed(4)}</span>
              </div>
            )}
          </div>

          {node.span.error && (
            <div className="p-2 bg-red-100 dark:bg-red-950 rounded text-red-700 dark:text-red-300 text-xs">
              <div className="font-semibold mb-1">Error:</div>
              <div className="font-mono">{node.span.error}</div>
            </div>
          )}

          {node.span.input_data && (
            <div>
              <div className="text-xs font-semibold mb-1 text-muted-foreground">Input Data:</div>
              <JsonViewer data={node.span.input_data} />
            </div>
          )}

          {node.span.output_data && (
            <div>
              <div className="text-xs font-semibold mb-1 text-muted-foreground">Output Data:</div>
              <JsonViewer data={node.span.output_data} />
            </div>
          )}

          {node.span.metadata && Object.keys(node.span.metadata).length > 0 && (
            <div>
              <div className="text-xs font-semibold mb-1 text-muted-foreground">Metadata:</div>
              <JsonViewer data={node.span.metadata} />
            </div>
          )}
        </div>
      )}

      {/* Render Children */}
      {expanded && hasChildren && (
        <div>
          {node.children.map((child) => (
            <TreeNode key={child.span.id} node={child} />
          ))}
        </div>
      )}
    </div>
  );
}
