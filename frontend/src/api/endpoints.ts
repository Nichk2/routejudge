import type {
  ClassifyResponse,
  FeedbackRequest,
  FeedbackResponse,
  HistoryQueryParams,
  HistoryResponse,
  LeaderboardResponse,
  QueryRequest,
  RouteResponse,
  StatsResponse,
} from '../types';

/**
 * Central registry of backend routes — keep in sync with backend/main.py.
 * NOTE: HISTORY has no backend implementation yet (planned, not built) —
 * the frontend contract below (HistoryQueryParams/HistoryResponse) is what
 * GET /history is expected to implement once it exists.
 */
export const ENDPOINTS = {
  ROOT: '/',
  HEALTH: '/health',
  CLASSIFY: '/classify',
  ROUTE: '/route',
  FEEDBACK: '/feedback',
  STATS: '/stats',
  HISTORY: '/history',
  LEADERBOARD: '/leaderboard',
} as const;

export type EndpointPath = (typeof ENDPOINTS)[keyof typeof ENDPOINTS];

/** Maps each endpoint to its request/response shape for compile-time checked calls. */
export interface EndpointMap {
  [ENDPOINTS.CLASSIFY]: { request: QueryRequest; response: ClassifyResponse };
  [ENDPOINTS.ROUTE]: { request: QueryRequest; response: RouteResponse };
  [ENDPOINTS.FEEDBACK]: { request: FeedbackRequest; response: FeedbackResponse };
  [ENDPOINTS.STATS]: { request: undefined; response: StatsResponse };
  [ENDPOINTS.HEALTH]: { request: undefined; response: { status: string; model: string } };
  [ENDPOINTS.HISTORY]: { request: HistoryQueryParams; response: HistoryResponse };
  [ENDPOINTS.LEADERBOARD]: { request: undefined; response: LeaderboardResponse };
}
