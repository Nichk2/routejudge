import { useTranslation } from 'react-i18next';
import { InfoBanner } from '@/components/ui';
import { LeaderboardTable } from './components/LeaderboardTable';

export function Leaderboard() {
  const { t } = useTranslation();

  return (
    <div className="flex flex-col gap-section">
      <InfoBanner title={t('leaderboard.info.title')}>{t('leaderboard.info.body')}</InfoBanner>
      <LeaderboardTable />
    </div>
  );
}
