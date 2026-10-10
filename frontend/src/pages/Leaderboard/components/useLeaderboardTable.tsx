import { useMemo, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { StarRating } from '@/components/ui';
import type { TableColumn } from '@/components/ui';
import { getLeaderboard } from '@/api/client';
import { useQuery } from '@/hooks/useQuery';
import { formatCurrency, formatModelName } from '@/utils/formatters';
import { RankCell } from './RankCell';
import type { LeaderboardModelStats, SortOrder } from '@/types';

type SortField = keyof LeaderboardModelStats;

export interface RankedEntry extends LeaderboardModelStats {
  displayRank: number;
}

/** `message` from the API is a reason code, not display text — map known codes to the translated copy. */
const MESSAGE_CODE_KEYS: Record<string, string> = {
  insufficient_data: 'leaderboard.insufficientData',
};

/** Stable reference so `entries` below doesn't change identity every render when there's no data yet. */
const EMPTY_LEADERBOARD: LeaderboardModelStats[] = [];

export function useLeaderboardTable() {
  const { t, i18n } = useTranslation();
  const [sortBy, setSortBy] = useState<SortField>('precision');
  const [sortOrder, setSortOrder] = useState<SortOrder>('desc');

  const { data, isLoading, error, refetch } = useQuery('leaderboard', getLeaderboard, { staleTime: 60_000 });
  const entries = data?.leaderboard ?? EMPTY_LEADERBOARD;

  // `rank` from the API reflects precision-descending order; re-derive
  // `displayRank` locally so it always matches whatever column is sorted.
  const rankedEntries = useMemo<RankedEntry[]>(() => {
    const sorted = [...entries].sort((a, b) => {
      const aValue = a[sortBy];
      const bValue = b[sortBy];
      const comparison =
        typeof aValue === 'string' && typeof bValue === 'string'
          ? aValue.localeCompare(bValue)
          : (aValue as number) - (bValue as number);
      return sortOrder === 'asc' ? comparison : -comparison;
    });
    return sorted.map((entry, index) => ({ ...entry, displayRank: index + 1 }));
  }, [entries, sortBy, sortOrder]);

  const handleSortChange = (key: string) => {
    if (key === sortBy) {
      setSortOrder((prev) => (prev === 'asc' ? 'desc' : 'asc'));
    } else {
      setSortBy(key as SortField);
      setSortOrder('desc');
    }
  };

  const columns: TableColumn<RankedEntry>[] = [
    {
      key: 'rank',
      header: t('leaderboard.columns.rank'),
      render: (row) => <RankCell rank={row.displayRank} />,
    },
    {
      key: 'model',
      header: t('leaderboard.columns.model'),
      sortable: true,
      render: (row) => <span className="font-medium text-neutral-900">{formatModelName(row.model)}</span>,
    },
    {
      key: 'precision',
      header: t('leaderboard.columns.accuracy'),
      sortable: true,
      render: (row) => `${(row.precision * 100).toFixed(1)}%`,
    },
    {
      key: 'f1_score',
      header: t('leaderboard.columns.f1Score'),
      sortable: true,
      render: (row) => row.f1_score.toFixed(2),
    },
    {
      key: 'total_queries',
      header: t('leaderboard.columns.totalQueries'),
      sortable: true,
      render: (row) => row.total_queries.toLocaleString(i18n.language),
    },
    {
      key: 'avg_rating',
      header: t('leaderboard.columns.avgRating'),
      sortable: true,
      render: (row) => <StarRating value={row.avg_rating} />,
    },
    {
      key: 'avg_cost',
      header: t('leaderboard.columns.avgCost'),
      sortable: true,
      render: (row) => formatCurrency(row.avg_cost),
    },
  ];

  const emptyMessage = data?.message ? t(MESSAGE_CODE_KEYS[data.message] ?? 'leaderboard.empty') : t('leaderboard.empty');

  return {
    data,
    isLoading,
    error,
    refetch,
    rankedEntries,
    sortBy,
    sortOrder,
    handleSortChange,
    columns,
    emptyMessage,
  };
}
