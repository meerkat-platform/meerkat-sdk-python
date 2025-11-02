import { useEffect, useState } from 'react';
import { RefreshCw, ArrowLeft } from 'lucide-react';
import { api } from '@/api/client';
import type { Trace } from '@/api/client';
import { TraceTable } from '@/components/traces/TraceTable';
import { TraceFilters } from '@/components/traces/TraceFilters';
import { Pagination } from '@/components/traces/Pagination';

export function TraceList() {
  const [traces, setTraces] = useState<Trace[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Filters
  const [searchQuery, setSearchQuery] = useState('');
  const [statusFilter, setStatusFilter] = useState<'all' | 'success' | 'error'>('all');

  // Pagination
  const [currentPage, setCurrentPage] = useState(1);
  const [pageSize, setPageSize] = useState(25);
  const [totalTraces, setTotalTraces] = useState(0);

  // Load traces when filters or pagination changes
  useEffect(() => {
    loadTraces();
  }, [currentPage, pageSize, statusFilter]);

  // Debounced search
  useEffect(() => {
    const timer = setTimeout(() => {
      if (currentPage !== 1) {
        setCurrentPage(1); // Reset to first page when searching
      } else {
        loadTraces();
      }
    }, 300);

    return () => clearTimeout(timer);
  }, [searchQuery]);

  async function loadTraces() {
    setLoading(true);
    setError(null);

    try {
      const offset = (currentPage - 1) * pageSize;

      // Build filters JSON
      const filters: Record<string, any> = {};

      if (searchQuery) {
        filters.name = searchQuery; // Simple name search
      }

      if (statusFilter === 'success') {
        filters.error = null; // No error = success
      } else if (statusFilter === 'error') {
        filters.error_exists = true; // Has error
      }

      const response = await api.getTraces({
        limit: pageSize,
        offset,
        filters: Object.keys(filters).length > 0 ? JSON.stringify(filters) : undefined,
      });

      setTraces(response.traces);
      setTotalTraces(response.count);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load traces');
      console.error('Load traces error:', err);
    } finally {
      setLoading(false);
    }
  }

  const handleTraceClick = (traceId: string) => {
    // TODO: Navigate to trace detail when router is set up
    console.log('Navigate to trace:', traceId);
    alert(`Trace detail page coming soon!\nTrace ID: ${traceId}`);
  };

  const handleRefresh = () => {
    loadTraces();
  };

  const handleBackToDashboard = () => {
    // TODO: Use router navigation when set up
    window.location.href = '/';
  };

  const handlePageChange = (page: number) => {
    setCurrentPage(page);
  };

  const handlePageSizeChange = (size: number) => {
    setPageSize(size);
    setCurrentPage(1); // Reset to first page
  };

  return (
    <div className="min-h-screen bg-background p-6 space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          <button
            onClick={handleBackToDashboard}
            className="p-2 hover:bg-accent rounded-md transition-colors"
            title="Back to Dashboard"
          >
            <ArrowLeft className="h-5 w-5" />
          </button>
          <div>
            <h1 className="text-3xl font-bold">Traces</h1>
            <p className="text-muted-foreground mt-1">
              View and filter all execution traces
            </p>
          </div>
        </div>

        <button
          onClick={handleRefresh}
          disabled={loading}
          className="flex items-center gap-2 px-4 py-2 bg-primary text-primary-foreground rounded-md hover:bg-primary/90 disabled:opacity-50"
        >
          <RefreshCw className={`h-4 w-4 ${loading ? 'animate-spin' : ''}`} />
          <span>Refresh</span>
        </button>
      </div>

      {/* Filters */}
      <TraceFilters
        searchQuery={searchQuery}
        onSearchChange={setSearchQuery}
        statusFilter={statusFilter}
        onStatusFilterChange={setStatusFilter}
      />

      {/* Content */}
      {error ? (
        <div className="rounded-lg border border-destructive bg-destructive/10 p-6 text-center">
          <p className="font-semibold text-destructive mb-2">Error Loading Traces</p>
          <p className="text-sm text-muted-foreground">{error}</p>
          <button
            onClick={handleRefresh}
            className="mt-4 px-4 py-2 bg-primary text-primary-foreground rounded-md hover:bg-primary/90"
          >
            Try Again
          </button>
        </div>
      ) : loading ? (
        <div className="flex items-center justify-center py-12">
          <div className="text-center">
            <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary mx-auto"></div>
            <p className="text-sm text-muted-foreground mt-4">Loading traces...</p>
          </div>
        </div>
      ) : (
        <>
          {/* Table */}
          <TraceTable traces={traces} onTraceClick={handleTraceClick} />

          {/* Pagination */}
          {totalTraces > 0 && (
            <Pagination
              currentPage={currentPage}
              totalItems={totalTraces}
              pageSize={pageSize}
              onPageChange={handlePageChange}
              onPageSizeChange={handlePageSizeChange}
            />
          )}
        </>
      )}
    </div>
  );
}
