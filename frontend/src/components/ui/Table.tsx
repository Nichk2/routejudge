import { ArrowDown, ArrowUp, ArrowUpDown } from './icons';
import type { ReactNode } from 'react';
import { cn } from '../../utils/cn';
import { Skeleton } from './Skeleton';

export type SortDirection = 'asc' | 'desc';

export interface TableColumn<T> {
  key: string;
  header: ReactNode;
  render: (row: T) => ReactNode;
  className?: string;
  headerClassName?: string;
  /** Clicking the header toggles sort — requires `sortKey`/`onSortChange` on the Table itself. */
  sortable?: boolean;
}

export interface TableProps<T> {
  columns: TableColumn<T>[];
  data: T[];
  onRowClick?: (row: T) => void;
  getRowKey?: (row: T, index: number) => string | number;
  emptyMessage?: string;
  className?: string;
  /** Renders `skeletonRows` placeholder rows instead of `data` — used while the first page of data is loading. */
  isLoading?: boolean;
  skeletonRows?: number;
  sortKey?: string | null;
  sortDirection?: SortDirection;
  onSortChange?: (key: string) => void;
  /** Extra classes for a specific row (e.g. leaderboard medal highlights) — merged after the base row styles. */
  getRowClassName?: (row: T, index: number) => string | undefined;
}

function SortIcon({ active, direction }: { active: boolean; direction: SortDirection }) {
  if (!active) return <ArrowUpDown size={13} className="text-table-sort-icon" />;
  const Icon = direction === 'asc' ? ArrowUp : ArrowDown;
  return <Icon size={13} className="text-table-sort-icon-active" />;
}

export function Table<T>({
  columns,
  data,
  onRowClick,
  getRowKey,
  emptyMessage = 'Nenhum dado disponível.',
  className,
  isLoading = false,
  skeletonRows = 5,
  sortKey = null,
  sortDirection = 'asc',
  onSortChange,
  getRowClassName,
}: TableProps<T>) {
  return (
    <div className={cn('overflow-auto rounded-surface border border-table-border', className)}>
      <table className="w-full border-collapse text-left text-body">
        <thead className="sticky top-0 z-10 bg-table-header-bg">
          <tr>
            {columns.map((column) => (
              <th
                key={column.key}
                className={cn(
                  'border-b border-table-header-border px-4 py-3 font-semibold text-table-header-text',
                  column.headerClassName
                )}
              >
                {column.sortable ? (
                  <button
                    type="button"
                    onClick={() => onSortChange?.(column.key)}
                    className="inline-flex items-center gap-1.5 rounded-compact p-2 hover:bg-neutral-200 hover:text-table-sort-icon-active cursor-pointer transition-all"
                  >
                    {column.header}
                    <SortIcon active={sortKey === column.key} direction={sortDirection} />
                  </button>
                ) : (
                  column.header
                )}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {isLoading ? (
            Array.from({ length: skeletonRows }, (_, rowIndex) => (
              <tr key={rowIndex} className="border-b border-table-row-border cursor-pointer last:border-0">
                {columns.map((column) => (
                  <td key={column.key} className="px-4 py-3">
                    <Skeleton variant="text" className="h-4 w-full max-w-40" />
                  </td>
                ))}
              </tr>
            ))
          ) : data.length === 0 ? (
            <tr>
              <td colSpan={columns.length} className="px-4 py-8 text-center text-table-empty-text">
                {emptyMessage}
              </td>
            </tr>
          ) : (
            data.map((row, index) => (
              <tr
                key={getRowKey ? getRowKey(row, index) : index}
                onClick={onRowClick ? () => onRowClick(row) : undefined}
                tabIndex={onRowClick ? 0 : undefined}
                onKeyDown={
                  onRowClick
                    ? (event) => {
                        if (event.key === 'Enter' || event.key === ' ') {
                          event.preventDefault();
                          onRowClick(row);
                        }
                      }
                    : undefined
                }
                className={cn(
                  'border-b border-table-row-border last:border-0',
                  onRowClick &&
                    'cursor-pointer hover:bg-table-row-hover-bg focus-visible:bg-table-row-hover-bg focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-table-row-focus-ring',
                  getRowClassName?.(row, index)
                )}
              >
                {columns.map((column) => (
                  <td key={column.key} className={cn('px-4 py-3 text-table-cell-text', column.className)}>
                    {column.render(row)}
                  </td>
                ))}
              </tr>
            ))
          )}
        </tbody>
      </table>
    </div>
  );
}
