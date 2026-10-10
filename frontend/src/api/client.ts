import axios, { AxiosError } from 'axios';
import type { AxiosInstance } from 'axios';
import i18n from 'i18next';
import { ENDPOINTS } from './endpoints';
import type {
  ClassifyResponse,
  FeedbackRequest,
  FeedbackResponse,
  HistoryQueryParams,
  HistoryResponse,
  LeaderboardResponse,
  RouteResponse,
  StatsResponse,
} from '../types';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

/** Normalized error shape every API function throws — never raw AxiosError. */
export class ApiError extends Error {
  status: number | null;
  detail: unknown;

  constructor(message: string, status: number | null, detail?: unknown) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.detail = detail;
  }
}

const api: AxiosInstance = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30_000,
  headers: {
    'Content-Type': 'application/json',
  },
});

api.interceptors.request.use((config) => {
  if (import.meta.env.DEV) {
    console.debug(`[api] ${config.method?.toUpperCase()} ${config.url}`, config.data);
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error: AxiosError<{ detail?: string }>) => {
    if (error.response) {
      const detail = error.response.data?.detail;
      return Promise.reject(
        new ApiError(
          typeof detail === 'string' ? detail : i18n.t('messages.apiError'),
          error.response.status,
          error.response.data
        )
      );
    }
    if (error.request) {
      return Promise.reject(new ApiError(i18n.t('messages.networkError'), null));
    }
    return Promise.reject(new ApiError(error.message || i18n.t('messages.unknownError'), null));
  }
);

export const classifyQuery = async (query: string): Promise<ClassifyResponse> => {
  const response = await api.post<ClassifyResponse>(ENDPOINTS.CLASSIFY, { query });
  return response.data;
};

export const routeQuery = async (query: string): Promise<RouteResponse> => {
  const response = await api.post<RouteResponse>(ENDPOINTS.ROUTE, { query });
  return response.data;
};

export const submitFeedback = async (data: FeedbackRequest): Promise<FeedbackResponse> => {
  const response = await api.post<FeedbackResponse>(ENDPOINTS.FEEDBACK, data);
  return response.data;
};

export const getStats = async (): Promise<StatsResponse> => {
  const response = await api.get<StatsResponse>(ENDPOINTS.STATS);
  return response.data;
};

export const getHistory = async (params: HistoryQueryParams): Promise<HistoryResponse> => {
  const response = await api.get<HistoryResponse>(ENDPOINTS.HISTORY, { params });
  return response.data;
};

export const getLeaderboard = async (): Promise<LeaderboardResponse> => {
  const response = await api.get<LeaderboardResponse>(ENDPOINTS.LEADERBOARD);
  return response.data;
};

export const checkHealth = async (): Promise<{ status: string; model: string }> => {
  const response = await api.get<{ status: string; model: string }>(ENDPOINTS.HEALTH);
  return response.data;
};

export default api;
