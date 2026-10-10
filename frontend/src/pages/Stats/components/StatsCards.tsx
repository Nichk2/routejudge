import { useTranslation } from 'react-i18next';
import { Card, Skeleton } from '@/components/ui';
import { formatCurrency, formatLatency } from '@/utils/formatters';
import type { StatsResponse } from '@/types';

export interface StatsCardsProps {
  /** null while the first load is still in flight — renders skeleton tiles instead. */
  stats: StatsResponse | null;
}

interface StatTileProps {
  label: string;
  value: string;
}

/** A single KPI figure: label (sentence case) + value (proportional figures, per the stat-tile spec). */
function StatTile({ label, value }: StatTileProps) {
  return (
    <Card>
      <p className="text-body text-neutral-500">{label}</p>
      {/* font-display (Press Start 2P) is fixed weight-400 — no font-semibold, it'd just trigger a blurry synthetic-bold fallback */}
      <p className="mt-2 text-stat font-display text-neutral-900">{value}</p>
    </Card>
  );
}

function StatTileSkeleton() {
  return (
    <Card>
      <Skeleton variant="text" className="h-4 w-24" />
      <Skeleton className="mt-2 h-8 w-20" />
    </Card>
  );
}

/** Ratings come in as 1–5; "satisfaction rate" reframes that as a 0–100% figure. */
const HIT_RATE_MAX_RATING = 5;
const toHitRate = (avgRating: number): string => `${Math.round((avgRating / HIT_RATE_MAX_RATING) * 100)}%`;

export function StatsCards({ stats }: StatsCardsProps) {
  const { t, i18n } = useTranslation();

  if (!stats) {
    return (
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatTileSkeleton />
        <StatTileSkeleton />
        <StatTileSkeleton />
        <StatTileSkeleton />
      </div>
    );
  }

  return (
    <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
      <StatTile
        label={t('stats.cards.totalQueries')}
        value={stats.total_queries.toLocaleString(i18n.language)}
      />
      <StatTile label={t('stats.cards.avgLatency')} value={formatLatency(stats.avg_latency_ms)} />
      <StatTile label={t('stats.cards.costSaved')} value={formatCurrency(stats.cost_saved)} />
      <StatTile
        label={t('stats.cards.hitRate')}
        value={stats.avg_user_rating > 0 ? toHitRate(stats.avg_user_rating) : '—'}
      />
    </div>
  );
}
