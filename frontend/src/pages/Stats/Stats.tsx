import { Card } from '@/components/ui';
import { useStats } from '@/hooks/useStats';
import { StatsCards } from './components/StatsCards';
import { DistributionChart } from './components/DistributionChart';
import { CostSavings } from './components/CostSavings';

export function Stats() {
  const { data: stats, error } = useStats();

  if (error && !stats) {
    return (
      <Card>
        <p className="text-body text-danger-600">{error}</p>
      </Card>
    );
  }

  return (
    <div className="flex flex-col gap-section">
      <StatsCards stats={stats} />

      <div className="grid grid-cols-1 gap-section lg:grid-cols-2">
        <DistributionChart distribution={stats?.route_distribution ?? null} />
        <CostSavings stats={stats} />
      </div>
    </div>
  );
}
