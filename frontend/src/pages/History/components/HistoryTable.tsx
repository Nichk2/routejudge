import { useTranslation } from 'react-i18next';
import { Button, Card, Input, Pagination, Select, Table } from '@/components/ui';
import type { Difficulty } from '@/types';
import { QueryDetailDialog } from './QueryDetailDialog';
import { useHistoryTable } from './useHistoryTable';

const DIFFICULTY_FILTER_ALL = 'ALL' as const;
type DifficultyFilter = Difficulty | typeof DIFFICULTY_FILTER_ALL;

export function HistoryTable() {
  const { t } = useTranslation();
  const {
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
    pageSize,
    selectedItem,
    setSelectedItem,
    formatCostPrecise,
  } = useHistoryTable();

  return (
    <div className="flex flex-col gap-4">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div className="w-full sm:max-w-xs">
          <Input
            placeholder={t('history.search.placeholder')}
            value={searchInput}
            onChange={setSearchInput}
          />
        </div>
        <div className="w-full sm:w-48">
          <Select
            label={t('history.filter.label')}
            options={difficultyOptions}
            value={difficultyFilter}
            onChange={(value) => setDifficultyFilter(value as DifficultyFilter)}
          />
        </div>
      </div>

      {error && !data ? (
        <Card className="flex flex-col items-center gap-3 py-12 text-center">
          <p className="text-body text-danger-600">{error || t('history.error.message')}</p>
          <Button variant="secondary" size="sm" onClick={() => void refetch()}>
            {t('history.error.retry')}
          </Button>
        </Card>
      ) : (
        <>
          <Table
            columns={columns}
            data={items}
            getRowKey={(row) => row.id}
            emptyMessage={t('history.empty')}
            isLoading={isLoading}
            sortKey={sortBy}
            sortDirection={sortOrder}
            onSortChange={handleSortChange}
            onRowClick={setSelectedItem}
            className="max-h-[32rem]"
          />

          <Pagination
            page={page}
            totalPages={totalPages}
            totalItems={total}
            pageSize={pageSize}
            onPageChange={setPage}
          />
        </>
      )}

      <QueryDetailDialog item={selectedItem} onClose={() => setSelectedItem(null)} formatCost={formatCostPrecise} />
    </div>
  );
}
