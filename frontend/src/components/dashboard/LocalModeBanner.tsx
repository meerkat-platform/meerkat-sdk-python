import { Info } from 'lucide-react';
import { cn } from '@/utils/cn';

export function LocalModeBanner() {
  return (
    <div className={cn(
      "flex items-center gap-3 px-4 py-3 rounded-lg",
      "bg-blue-50 dark:bg-blue-950 border border-blue-200 dark:border-blue-800"
    )}>
      <Info className="h-5 w-5 text-blue-600 dark:text-blue-400 flex-shrink-0" />
      <div className="flex-1">
        <p className="text-sm font-medium text-blue-900 dark:text-blue-100">
          🦊 Running in Local Mode
        </p>
        <p className="text-xs text-blue-700 dark:text-blue-300 mt-0.5">
          Data stored locally in SQLite. No internet connection required.
        </p>
      </div>
      <a
        href="#"
        onClick={(e) => {
          e.preventDefault();
          alert('Cloud upgrade coming in Phase 2! Stay tuned.');
        }}
        className="text-sm font-medium text-blue-600 dark:text-blue-400 hover:underline whitespace-nowrap"
      >
        Upgrade to Cloud →
      </a>
    </div>
  );
}
