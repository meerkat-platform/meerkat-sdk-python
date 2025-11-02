import { formatDistanceToNow, format } from 'date-fns';

/**
 * Format duration in milliseconds to human-readable string.
 * Examples: "1.2s", "234ms", "1m 30s"
 */
export function formatDuration(ms: number | undefined | null): string {
  if (ms === undefined || ms === null) return 'N/A';

  if (ms < 1000) {
    return `${Math.round(ms)}ms`;
  }

  if (ms < 60000) {
    return `${(ms / 1000).toFixed(1)}s`;
  }

  const minutes = Math.floor(ms / 60000);
  const seconds = Math.floor((ms % 60000) / 1000);
  return `${minutes}m ${seconds}s`;
}

/**
 * Format cost in USD to human-readable string.
 * Examples: "$0.004", "$1.23", "$0.00"
 */
export function formatCost(usd: number | undefined | null): string {
  if (usd === undefined || usd === null) return '$0.00';

  if (usd === 0) return '$0.00';

  if (usd < 0.01) {
    return `$${usd.toFixed(4)}`;
  }

  return `$${usd.toFixed(2)}`;
}

/**
 * Format date to relative time (e.g., "2 minutes ago").
 */
export function formatRelativeTime(dateString: string): string {
  try {
    return formatDistanceToNow(new Date(dateString), { addSuffix: true });
  } catch {
    return 'Unknown';
  }
}

/**
 * Format date to absolute time (e.g., "Nov 2, 2025 3:45 PM").
 */
export function formatAbsoluteTime(dateString: string): string {
  try {
    return format(new Date(dateString), 'MMM d, yyyy h:mm a');
  } catch {
    return 'Invalid date';
  }
}

/**
 * Format number with thousands separators.
 * Examples: "1,234", "1,234,567"
 */
export function formatNumber(num: number | undefined | null): string {
  if (num === undefined || num === null) return '0';
  return new Intl.NumberFormat('en-US').format(num);
}

/**
 * Format percentage.
 * Examples: "98.5%", "100%"
 */
export function formatPercentage(value: number | undefined | null, decimals = 1): string {
  if (value === undefined || value === null) return '0%';
  return `${value.toFixed(decimals)}%`;
}
