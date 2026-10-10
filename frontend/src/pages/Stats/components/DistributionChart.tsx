import { useTranslation } from 'react-i18next';
import { Card, CardHeader, CardTitle, Skeleton } from '@/components/ui';
import { useECharts } from '@/hooks/useECharts';
import { useDistributionChart } from './useDistributionChart';
import type { RouteDistribution } from '@/types';

export interface DistributionChartProps {
  /** null while the first load is still in flight — renders a skeleton donut instead. */
  distribution: RouteDistribution | null;
}

function DistributionChartSkeleton() {
  return (
    <div className="flex h-72 items-center justify-center gap-8">
      <Skeleton variant="circle" className="h-44 w-44 shrink-0" />
      <div className="flex flex-col gap-3">
        <Skeleton variant="text" className="h-3 w-24" />
        <Skeleton variant="text" className="h-3 w-24" />
        <Skeleton variant="text" className="h-3 w-24" />
      </div>
    </div>
  );
}

export function DistributionChart({ distribution }: DistributionChartProps) {
  const { t } = useTranslation();
  const { option, total, ariaLabel } = useDistributionChart(distribution);
  const containerRef = useECharts(option);

  return (
    <Card>
      <CardHeader>
        <CardTitle>{t('stats.distribution.title')}</CardTitle>
      </CardHeader>

      {distribution === null ? (
        <DistributionChartSkeleton />
      ) : total === 0 ? (
        <p className="py-10 text-center text-body text-neutral-400">{t('stats.distribution.empty')}</p>
      ) : (
        <div ref={containerRef} role="img" aria-label={ariaLabel} className="h-72 w-full" />
      )}
    </Card>
  );
}
