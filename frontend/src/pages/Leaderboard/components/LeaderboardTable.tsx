import { useTranslation } from 'react-i18next';
import { Button, Card, Table } from '@/components/ui';
import { useLeaderboardTable } from './useLeaderboardTable';

export function LeaderboardTable() {
  const { t } = useTranslation();
  const { data, isLoading, error, refetch, rankedEntries, sortBy, sortOrder, handleSortChange, columns, emptyMessage } =
    useLeaderboardTable();

  if (error && !data) {
    return (
      <Card className="flex flex-col items-center gap-3 py-12 text-center">
        <p className="text-body text-danger-600">{error}</p>
        <Button variant="secondary" size="sm" onClick={() => void refetch()}>
          {t('leaderboard.error.retry')}
        </Button>
      </Card>
    );
  }

  return (
    <Table
      columns={columns}
      data={rankedEntries}
      getRowKey={(row) => row.model}
      emptyMessage={emptyMessage}
      isLoading={isLoading}
      sortKey={sortBy}
      sortDirection={sortOrder}
      onSortChange={handleSortChange}
    />
  );
}
