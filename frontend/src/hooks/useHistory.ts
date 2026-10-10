import { useMemo } from 'react';
import { getHistory } from '../api/client';
import { useQuery } from './useQuery';
import type { UseQueryResult } from './useQuery';
import type { HistoryQueryParams, HistoryResponse } from '../types';

/** One query per distinct filter/sort/page combination — each gets its own cache entry. */
const cacheKeyFor = (params: HistoryQueryParams): string =>
  [
    'history',
    params.page,
    params.pageSize,
    params.search ?? '',
    params.difficulty ?? '',
    params.sortBy ?? '',
    params.sortOrder ?? '',
  ].join(':');

export function useHistory(params: HistoryQueryParams): UseQueryResult<HistoryResponse> {
  const key = useMemo(() => cacheKeyFor(params), [params]);
  return useQuery(key, () => getHistory(params), { staleTime: 15_000 });
}
