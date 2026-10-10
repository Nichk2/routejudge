import { useCallback, useEffect, useRef, useState } from 'react';
import i18n from 'i18next';
import { ApiError } from '../api/client';

interface CacheEntry<T> {
  data: T;
  timestamp: number;
}

/** Shared across every useQuery instance — two components requesting the same key reuse one cached value. */
const cache = new Map<string, CacheEntry<unknown>>();

export interface UseQueryOptions {
  /** Skip fetching entirely, e.g. while waiting on a dependency. */
  enabled?: boolean;
  /** How long cached data stays "fresh" (ms) before a mount triggers a background revalidation. */
  staleTime?: number;
  /** Poll this often (ms). Omit to disable polling. */
  refetchInterval?: number;
}

export interface UseQueryResult<T> {
  data: T | null;
  /** True only while there's no data at all yet (first load, nothing cached). */
  isLoading: boolean;
  /** True during any fetch, including a background revalidation of stale cache. */
  isValidating: boolean;
  error: string | null;
  refetch: () => Promise<void>;
}

const messageFor = (err: unknown): string => (err instanceof ApiError ? err.message : i18n.t('messages.unknownError'));

/**
 * Minimal stale-while-revalidate data hook: cached data (if any) renders
 * immediately, then revalidates in the background when stale. `key: null`
 * disables the query (same convention as `enabled: false`).
 */
export function useQuery<T>(
  key: string | null,
  fetcher: () => Promise<T>,
  { enabled = true, staleTime = 30_000, refetchInterval }: UseQueryOptions = {}
): UseQueryResult<T> {
  const [data, setData] = useState<T | null>(() => {
    if (!key) return null;
    return (cache.get(key) as CacheEntry<T> | undefined)?.data ?? null;
  });
  const [isValidating, setIsValidating] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const fetcherRef = useRef(fetcher);
  fetcherRef.current = fetcher;

  const run = useCallback(async () => {
    if (!key) return;
    setIsValidating(true);
    setError(null);
    try {
      const result = await fetcherRef.current();
      cache.set(key, { data: result, timestamp: Date.now() });
      setData(result);
    } catch (err) {
      setError(messageFor(err));
    } finally {
      setIsValidating(false);
    }
  }, [key]);

  useEffect(() => {
    if (!key || !enabled) return;

    const entry = cache.get(key) as CacheEntry<T> | undefined;
    setData(entry?.data ?? null);

    const isStale = !entry || Date.now() - entry.timestamp > staleTime;
    if (isStale) void run();
  }, [key, enabled, staleTime, run]);

  useEffect(() => {
    if (!key || !enabled || !refetchInterval) return;
    const id = setInterval(() => void run(), refetchInterval);
    return () => clearInterval(id);
  }, [key, enabled, refetchInterval, run]);

  return {
    data,
    isLoading: data === null && isValidating,
    isValidating,
    error,
    refetch: run,
  };
}
