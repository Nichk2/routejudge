import { getStats } from '../api/client';
import { useQuery } from './useQuery';
import type { UseQueryResult } from './useQuery';
import type { StatsResponse } from '../types';

const STATS_QUERY_KEY = 'stats';
const DEFAULT_REFRESH_INTERVAL_MS = 15_000;

export interface UseStatsOptions {
  /** Auto-refresh interval in ms. Pass `null` to disable polling. */
  refreshInterval?: number | null;
}

/** Stats for the /stats endpoint, kept fresh via polling (default: every 15s). */
export function useStats({ refreshInterval = DEFAULT_REFRESH_INTERVAL_MS }: UseStatsOptions = {}): UseQueryResult<StatsResponse> {
  return useQuery(STATS_QUERY_KEY, getStats, {
    staleTime: 10_000,
    refetchInterval: refreshInterval ?? undefined,
  });
}
