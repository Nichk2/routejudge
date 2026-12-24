export type Difficulty = 'EASY' | 'MEDIUM' | 'HARD';

export interface QueryRequest {
  query: string;
}

export interface ClassifyResponse {
  query: string;
  difficulty: Difficulty;
  confidence: number;
  latency_ms: number;
}

export interface RouteAlternative {
  model: string;
  cost: number;
  /** null = never measured for this model. */
  latency: number | null;
}

/** Why the router picked the model — translated in the UI, unlike the English `reasoning` string. */
export type RouteReasonCode = 'classifier' | 'history' | 'tier_floor';

export interface RouteResponse {
  query_id: number | null;
  query: string;
  difficulty: Difficulty;
  recommended_model: string;
  reasoning: string;
  reason_code: RouteReasonCode;
  /** Similar past queries the history (RAG) lookup used; null when it found none. */
  rag_support: number | null;
  rag_confidence: number | null;
  /** Probability the classifier gave its own label; 0 when it couldn't be read (fallback path). */
  confidence: number;
  rag_used: boolean;
  estimated_cost: number;
  /** Measured classifier time for this request. */
  classifier_latency_ms: number;
  /** Typical answer time of the recommended model (measured offline); null = never measured. */
  estimated_latency_ms: number | null;
  alternatives: RouteAlternative[] | null;
}

export interface FeedbackRequest {
  query_id: number;
  rating: number;
  comment?: string;
}

export interface FeedbackResponse {
  status: string;
  message: string;
}

/** Backend groups by whatever difficulties exist in the DB, so any key may be absent. */
export type RouteDistribution = Partial<Record<Difficulty, number>>;

export interface StatsResponse {
  total_queries: number;
  avg_latency_ms: number;
  route_distribution: RouteDistribution;
  cost_saved: number;
  avg_user_rating: number;
}

export interface HistoryItem {
  id: number;
  query: string;
  difficulty: Difficulty;
  model_used: string;
  user_rating: number | null;
  latency_ms: number;
  estimated_cost: number;
  timestamp: string;
}

export type SortOrder = 'asc' | 'desc';
export type HistorySortField = 'id' | 'query' | 'difficulty' | 'model_used' | 'estimated_cost' | 'timestamp';

export interface HistoryQueryParams {
  page: number;
  pageSize: number;
  search?: string;
  difficulty?: Difficulty;
  sortBy?: HistorySortField;
  sortOrder?: SortOrder;
}

export interface HistoryResponse {
  items: HistoryItem[];
  total: number;
}

/**
 * Per-model performance stats from GET /leaderboard. `precision` and
 * `f1_score` are proxies computed from user ratings, not real classification
 * metrics — see backend/main.py's get_leaderboard() for exactly what they
 * mean. `rank` is the backend's precision-descending order; the frontend
 * still recomputes rank locally when the user sorts by a different column.
 */
export interface LeaderboardModelStats {
  model: string;
  precision: number;
  f1_score: number;
  total_queries: number;
  avg_rating: number;
  avg_cost: number;
  rank: number;
}

export interface LeaderboardResponse {
  leaderboard: LeaderboardModelStats[];
  /** A reason code (e.g. "insufficient_data"), not display text — map it to a translated string, don't render it directly. */
  message: string | null;
}
