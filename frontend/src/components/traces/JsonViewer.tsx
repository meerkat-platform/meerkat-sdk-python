import { useState } from 'react';
import { ChevronRight, ChevronDown, Copy, Check } from 'lucide-react';

interface JsonViewerProps {
  data: any;
  title?: string;
}

export function JsonViewer({ data, title }: JsonViewerProps) {
  const [copied, setCopied] = useState(false);

  const handleCopy = () => {
    navigator.clipboard.writeText(JSON.stringify(data, null, 2));
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  if (!data || (typeof data === 'object' && Object.keys(data).length === 0)) {
    return (
      <div className="text-sm text-muted-foreground italic">No data</div>
    );
  }

  return (
    <div className="rounded-md border bg-muted/30">
      {title && (
        <div className="flex items-center justify-between px-3 py-2 border-b bg-muted/50">
          <span className="text-sm font-medium">{title}</span>
          <button
            onClick={handleCopy}
            className="text-xs flex items-center gap-1 px-2 py-1 hover:bg-accent rounded transition-colors"
            title="Copy JSON"
          >
            {copied ? (
              <>
                <Check className="h-3 w-3" />
                <span>Copied!</span>
              </>
            ) : (
              <>
                <Copy className="h-3 w-3" />
                <span>Copy</span>
              </>
            )}
          </button>
        </div>
      )}
      <div className="p-3 overflow-x-auto">
        <JsonNode data={data} level={0} />
      </div>
    </div>
  );
}

interface JsonNodeProps {
  data: any;
  level: number;
}

function JsonNode({ data, level }: JsonNodeProps) {
  const [expanded, setExpanded] = useState(level < 2); // Auto-expand first 2 levels

  // Primitives
  if (data === null) {
    return <span className="text-muted-foreground">null</span>;
  }

  if (typeof data === 'boolean') {
    return <span className="text-blue-600 dark:text-blue-400">{data.toString()}</span>;
  }

  if (typeof data === 'number') {
    return <span className="text-green-600 dark:text-green-400">{data}</span>;
  }

  if (typeof data === 'string') {
    return <span className="text-orange-600 dark:text-orange-400">"{data}"</span>;
  }

  // Arrays
  if (Array.isArray(data)) {
    if (data.length === 0) {
      return <span className="text-muted-foreground">[]</span>;
    }

    return (
      <div>
        <button
          onClick={() => setExpanded(!expanded)}
          className="inline-flex items-center gap-1 hover:bg-accent px-1 rounded transition-colors"
        >
          {expanded ? (
            <ChevronDown className="h-3 w-3" />
          ) : (
            <ChevronRight className="h-3 w-3" />
          )}
          <span className="text-sm text-muted-foreground">
            Array[{data.length}]
          </span>
        </button>

        {expanded && (
          <div className="ml-4 border-l border-muted-foreground/20 pl-2 mt-1">
            {data.map((item, idx) => (
              <div key={idx} className="py-0.5">
                <span className="text-muted-foreground text-sm">{idx}: </span>
                <JsonNode data={item} level={level + 1} />
              </div>
            ))}
          </div>
        )}
      </div>
    );
  }

  // Objects
  if (typeof data === 'object') {
    const keys = Object.keys(data);

    if (keys.length === 0) {
      return <span className="text-muted-foreground">{'{}'}</span>;
    }

    return (
      <div>
        <button
          onClick={() => setExpanded(!expanded)}
          className="inline-flex items-center gap-1 hover:bg-accent px-1 rounded transition-colors"
        >
          {expanded ? (
            <ChevronDown className="h-3 w-3" />
          ) : (
            <ChevronRight className="h-3 w-3" />
          )}
          <span className="text-sm text-muted-foreground">
            Object{'{'}
            {keys.length}
            {'}'}
          </span>
        </button>

        {expanded && (
          <div className="ml-4 border-l border-muted-foreground/20 pl-2 mt-1">
            {keys.map((key) => (
              <div key={key} className="py-0.5">
                <span className="text-purple-600 dark:text-purple-400 font-medium">
                  {key}
                </span>
                <span className="text-muted-foreground">: </span>
                <JsonNode data={data[key]} level={level + 1} />
              </div>
            ))}
          </div>
        )}
      </div>
    );
  }

  return <span>{String(data)}</span>;
}
