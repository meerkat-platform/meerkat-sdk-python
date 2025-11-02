/**
 * API Client for Meerkat Local Server
 *
 * Provides typed interface to consume FastAPI endpoints from the embedded server.
 */

const API_BASE = import.meta.env.DEV
  ? 'http://localhost:3333/api'  // Dev mode: separate Vite dev server
  : '/api';                        // Production: same origin (served by FastAPI)

/**
 * Trace represents a complete execution trace with metadata and spans.
 */
export interface Trace {
  id: string;
  name: string;
  project_id: string;
  created_at: string;
  updated_at: string;
  duration_ms?: number;
  input_data?: Record<string, any>;
  output_data?: Record<string, any>;
  error?: string;
  tags?: string[];
  metadata?: Record<string, any>;
  spans?: Span[];
}

/**
 * Span represents a single operation within a trace (e.g., LLM call, tool execution).
 */
export interface Span {
  id: string;
  trace_id: string;
  parent_span_id?: string;
  span_type: string; // 'llm', 'tool', 'agent', 'chain', etc.
  name: string;
  start_time: string;
  end_time?: string;
  duration_ms?: number;
  input_data?: Record<string, any>;
  output_data?: Record<string, any>;
  error?: string;
  metadata?: Record<string, any>;
  tokens_input?: number;
  tokens_output?: number;
  cost_usd?: number;
}

/**
 * Response from /api/traces endpoint.
 */
export interface TracesResponse {
  traces: Trace[];
  limit: number;
  offset: number;
  count: number;
}

/**
 * Response from /api/stats endpoint.
 */
export interface StatsResponse {
  total_traces: number;
  total_spans: number;
  database_path: string;
}

/**
 * Health check response.
 */
export interface HealthResponse {
  status: string;
  mode: string;
}

/**
 * Parameters for listing traces.
 */
export interface ListTracesParams {
  limit?: number;
  offset?: number;
  filters?: string; // JSON string of filters
}

/**
 * API Client class for making requests to the local server.
 */
class MeerkatAPI {
  private baseUrl: string;

  constructor(baseUrl: string = API_BASE) {
    this.baseUrl = baseUrl;
  }

  /**
   * Fetch wrapper with error handling.
   */
  private async request<T>(endpoint: string, options?: RequestInit): Promise<T> {
    try {
      const response = await fetch(`${this.baseUrl}${endpoint}`, {
        ...options,
        headers: {
          'Content-Type': 'application/json',
          ...options?.headers,
        },
      });

      if (!response.ok) {
        const error = await response.json().catch(() => ({ detail: response.statusText }));
        throw new Error(error.detail || `HTTP ${response.status}: ${response.statusText}`);
      }

      return response.json();
    } catch (error) {
      console.error(`API Error [${endpoint}]:`, error);
      throw error;
    }
  }

  /**
   * Health check - verify server is running.
   */
  async checkHealth(): Promise<HealthResponse> {
    // Health endpoint is at root /health, not /api/health
    const response = await fetch(this.baseUrl.replace('/api', '/health'));
    return response.json();
  }

  /**
   * Get list of traces with pagination and filters.
   */
  async getTraces(params?: ListTracesParams): Promise<TracesResponse> {
    const queryParams = new URLSearchParams();

    if (params?.limit) queryParams.set('limit', params.limit.toString());
    if (params?.offset) queryParams.set('offset', params.offset.toString());
    if (params?.filters) queryParams.set('filters', params.filters);

    const query = queryParams.toString();
    const endpoint = query ? `/traces?${query}` : '/traces';

    return this.request<TracesResponse>(endpoint);
  }

  /**
   * Get single trace by ID with all spans.
   */
  async getTrace(traceId: string): Promise<Trace> {
    return this.request<Trace>(`/traces/${encodeURIComponent(traceId)}`);
  }

  /**
   * Get server statistics.
   */
  async getStats(): Promise<StatsResponse> {
    return this.request<StatsResponse>('/stats');
  }
}

// Export singleton instance
export const api = new MeerkatAPI();

// Also export class for testing/customization
export { MeerkatAPI };
