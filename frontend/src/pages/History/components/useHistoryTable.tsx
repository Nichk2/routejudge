import { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Badge } from '@/components/ui';
import type { BadgeVariant, TableColumn } from '@/components/ui';
import { useDebounce } from '@/hooks/useDebounce';
import { useHistory } from '@/hooks/useHistory';
import { PAGINATION } from '@/utils/constants';
import { formatDate, formatDifficulty, formatModelName } from '@/utils/formatters';
import type { Difficulty, HistoryItem, HistorySortField, SortOrder } from '@/types';

const DIFFICULTY_FILTER_ALL = 'ALL' as const;
type DifficultyFilter = Difficulty | typeof DIFFICULTY_FILTER_ALL;

/** The spec calls for a fixed 4-decimal USD format here, unlike the app-wide formatCurrency (2 or 4, value-dependent). */
const formatCostPrecise = (value: number): string => `$${value.toFixed(4)}`;

export function useHistoryTable() {
  const { t } = useTranslation();

  const [searchInput, setSearchInput] = useState('');
  const debouncedSearch = useDebounce(searchInput, 300);
  const [difficultyFilter, setDifficultyFilter] = useState<DifficultyFilter>(DIFFICULTY_FILTER_ALL);
  const [page, setPage] = useState(1);
  const [sortBy, setSortBy] = useState<HistorySortField>('timestamp');
  const [sortOrder, setSortOrder] = useState<SortOrder>('desc');
  const [selectedItem, setSelectedItem] = useState<HistoryItem | null>(null);

  // Any filter/sort change invalidates the current page.
  useEffect(() => {
    setPage(1);
  }, [debouncedSearch, difficultyFilter, sortBy, sortOrder]);

  const { data, isLoading, error, refetch } = useHistory({
    page,
    pageSize: PAGINATION.DEFAULT_PAGE_SIZE,
    search: debouncedSearch || undefined,
    difficulty: difficultyFilter === DIFFICULTY_FILTER_ALL ? undefined : difficultyFilter,
    sortBy,
    sortOrder,
  });

  const items = data?.items ?? [];
  const total = data?.total ?? 0;
  const totalPages = Math.max(1, Math.ceil(total / PAGINATION.DEFAULT_PAGE_SIZE));

  const handleSortChange = (key: string) => {
    if (key === sortBy) {
      setSortOrder((prev) => (prev === 'asc' ? 'desc' : 'asc'));
    } else {
      setSortBy(key as HistorySortField);
      setSortOrder('asc');
    }
  };

  const columns: TableColumn<HistoryItem>[] = [
    {
      key: 'id',
      header: t('history.columns.id'),
      sortable: true,
      className: 'text-neutral-500',
      render: (row) => row.id,
    },
    {
      key: 'query',
      header: t('history.columns.query'),
      sortable: true,
      className: 'max-w-xs truncate',
      render: (row) => row.query,
    },
    {
      key: 'difficulty',
      header: t('history.columns.difficulty'),
      sortable: true,
      render: (row) => (
        <Badge variant={row.difficulty.toLowerCase() as BadgeVariant}>{formatDifficulty(row.difficulty, t)}</Badge>
      ),
    },
    {
      key: 'model_used',
      header: t('history.columns.model'),
      sortable: true,
      render: (row) => formatModelName(row.model_used),
    },
    {
      key: 'estimated_cost',
      header: t('history.columns.cost'),
      sortable: true,
      render: (row) => formatCostPrecise(row.estimated_cost),
    },
    {
      key: 'timestamp',
      header: t('history.columns.date'),
      sortable: true,
      render: (row) => formatDate(row.timestamp),
    },
  ];

  const difficultyOptions = [
    { value: DIFFICULTY_FILTER_ALL, label: t('history.filter.all') },
    { value: 'EASY', label: t('difficulty.easy') },
    { value: 'MEDIUM', label: t('difficulty.medium') },
    { value: 'HARD', label: t('difficulty.hard') },
  ];

  return {
    searchInput,
    setSearchInput,
    difficultyFilter,
    setDifficultyFilter,
    page,
    setPage,
    sortBy,
    sortOrder,
    data,
    items,
    total,
    totalPages,
    isLoading,
    error,
    refetch,
    handleSortChange,
    columns,
    difficultyOptions,
    pageSize: PAGINATION.DEFAULT_PAGE_SIZE,
    selectedItem,
    setSelectedItem,
    formatCostPrecise,
  };
}
