import { useTranslation } from 'react-i18next';
import { Card, CardHeader, CardTitle, Skeleton } from '@/components/ui';
import { formatCurrency } from '@/utils/formatters';
import { useCostSavings } from './useCostSavings';
import type { StatsResponse } from '@/types';

export interface CostSavingsProps {
  /** null while the first load is still in flight — renders a skeleton meter instead. */
  stats: StatsResponse | null;
}

function CostSavingsSkeleton() {
  return (
    <>
      <Skeleton className="h-8 w-16" />
      <Skeleton variant="text" className="mt-2 h-4 w-56" />
      <Skeleton className="mt-4 h-3 w-full rounded-full" />
      <div className="mt-5 grid grid-cols-2 gap-4 border-t border-card-border pt-4">
        <div>
          <Skeleton variant="text" className="h-3 w-20" />
          <Skeleton className="mt-1.5 h-5 w-16" />
        </div>
        <div>
          <Skeleton variant="text" className="h-3 w-20" />
          <Skeleton className="mt-1.5 h-5 w-16" />
        </div>
      </div>
    </>
  );
}

export function CostSavings({ stats }: CostSavingsProps) {
  const { t } = useTranslation();
  const { fillRef, estimatedGpt4Cost, actualCost, roundedPercent } = useCostSavings(stats);

  return (
    <Card>
      <CardHeader>
        <CardTitle>{t('stats.savings.title')}</CardTitle>
      </CardHeader>

      {stats === null ? (
        <CostSavingsSkeleton />
      ) : (
        <>
          {/* font-display (Press Start 2P) is fixed weight-400 — no font-semibold, it'd just trigger a blurry synthetic-bold fallback */}
          <p className="text-stat font-display text-neutral-900">{roundedPercent}%</p>
          <p className="mt-1 text-body text-neutral-500">{t('stats.savings.subtitle')}</p>

          <div
            role="progressbar"
            aria-valuenow={roundedPercent}
            aria-valuemin={0}
            aria-valuemax={100}
            aria-label={t('stats.savings.ariaLabel')}
            className="mt-4 h-3 w-full overflow-hidden rounded-full bg-primary-100"
          >
            <div ref={fillRef} className="h-full w-0 rounded-full bg-primary-600" />
          </div>

          <div className="mt-5 grid grid-cols-2 gap-4 border-t border-card-border pt-4">
            <div>
              <p className="text-caption text-neutral-500">{t('stats.savings.actualCost')}</p>
              <p className="mt-1 text-heading-sm font-semibold text-neutral-900">{formatCurrency(actualCost)}</p>
            </div>
            <div>
              <p className="text-caption text-neutral-500">{t('stats.savings.estimatedGpt4')}</p>
              <p className="mt-1 text-heading-sm font-semibold text-neutral-900">{formatCurrency(estimatedGpt4Cost)}</p>
            </div>
          </div>
        </>
      )}
    </Card>
  );
}
