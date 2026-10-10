import { ChevronLeft, ChevronRight, ChevronsLeft, ChevronsRight } from './icons';
import { useTranslation } from 'react-i18next';
import { Button } from './Button';
import { cn } from '../../utils/cn';

export interface PaginationProps {
  /** 1-indexed current page. */
  page: number;
  totalPages: number;
  onPageChange: (page: number) => void;
  /** When given with `pageSize`, renders a "Showing X–Y of Z" range next to the controls. */
  totalItems?: number;
  pageSize?: number;
  /** How many page numbers to show on each side of the current page. */
  siblingCount?: number;
  className?: string;
}

const ELLIPSIS = 'ellipsis' as const;
type PageToken = number | typeof ELLIPSIS;

const range = (start: number, end: number): number[] =>
  Array.from({ length: end - start + 1 }, (_, i) => start + i);

/** Classic truncated pagination range: first, last, current ± siblingCount, with ellipsis gaps. */
function getPaginationRange(page: number, totalPages: number, siblingCount: number): PageToken[] {
  const totalSlots = siblingCount * 2 + 5; // first + last + current + siblings + 2 ellipsis

  if (totalSlots >= totalPages) {
    return range(1, totalPages);
  }

  const leftSibling = Math.max(page - siblingCount, 1);
  const rightSibling = Math.min(page + siblingCount, totalPages);

  const showLeftEllipsis = leftSibling > 2;
  const showRightEllipsis = rightSibling < totalPages - 1;

  if (!showLeftEllipsis && showRightEllipsis) {
    const leftRange = range(1, 3 + siblingCount * 2);
    return [...leftRange, ELLIPSIS, totalPages];
  }

  if (showLeftEllipsis && !showRightEllipsis) {
    const rightRange = range(totalPages - (3 + siblingCount * 2) + 1, totalPages);
    return [1, ELLIPSIS, ...rightRange];
  }

  return [1, ELLIPSIS, ...range(leftSibling, rightSibling), ELLIPSIS, totalPages];
}

export function Pagination({
  page,
  totalPages,
  onPageChange,
  totalItems,
  pageSize,
  siblingCount = 1,
  className,
}: PaginationProps) {
  const { t } = useTranslation();
  const tokens = getPaginationRange(page, totalPages, siblingCount);

  const showingRange =
    totalItems !== undefined && pageSize !== undefined && totalItems > 0
      ? {
          from: (page - 1) * pageSize + 1,
          to: Math.min(page * pageSize, totalItems),
          total: totalItems,
        }
      : null;

  return (
    <div className={cn('flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between', className)}>
      {showingRange && (
        <p className="text-body text-neutral-500">
          {t('pagination.showingRange', showingRange)}
        </p>
      )}

      <nav aria-label={t('pagination.label')} className="flex items-center gap-1">
        <Button
          variant="ghost"
          size="sm"
          aria-label={t('pagination.first')}
          disabled={page <= 1}
          onClick={() => onPageChange(1)}
          className="px-1.5"
        >
          <ChevronsLeft size={16} className='cursor-pointer' />
        </Button>
        <Button
          variant="ghost"
          size="sm"
          aria-label={t('pagination.previous')}
          disabled={page <= 1}
          onClick={() => onPageChange(page - 1)}
          className="px-1.5"
        >
          <ChevronLeft size={16} className='cursor-pointer' />
        </Button>

        {tokens.map((token, index) =>
          token === ELLIPSIS ? (
            <span key={`ellipsis-${index}`} className="px-2 text-body text-neutral-400" aria-hidden="true">
              …
            </span>
          ) : (
            <Button
              key={token}
              variant={token === page ? 'primary' : 'ghost'}
              size="sm"
              aria-label={t('pagination.page', { page: token })}
              aria-current={token === page ? 'page' : undefined}
              onClick={() => onPageChange(token)}
              className="min-w-8 justify-center px-2 cursor-pointer "
            >
              {token}
            </Button>
          )
        )}

        <Button
          variant="ghost"
          size="sm"
          aria-label={t('pagination.next')}
          disabled={page >= totalPages}
          onClick={() => onPageChange(page + 1)}
          className="px-1.5"
        >
          <ChevronRight size={16} className='cursor-pointer' />
        </Button>
        <Button
          variant="ghost"
          size="sm"
          aria-label={t('pagination.last')}
          disabled={page >= totalPages}
          onClick={() => onPageChange(totalPages)}
          className="px-1.5"
        >
          <ChevronsRight size={16} className='cursor-pointer' />
        </Button>
      </nav>
    </div>
  );
}
