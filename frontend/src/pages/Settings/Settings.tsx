import { useTranslation } from 'react-i18next';
import { Card, CardHeader, CardTitle } from '@/components/ui';
import { LanguageSwitcher } from '@/components/layout/LanguageSwitcher';
import { ProfileSettings } from './components/ProfileSettings';



export function Settings() {
  const { t } = useTranslation();

  return (
    <div className="flex flex-col gap-section">
      <ProfileSettings />

      <Card>
        <CardHeader>
          <CardTitle>{t('settings.language.title')}</CardTitle>
        </CardHeader>
        <p className="mb-3 text-body text-neutral-500">{t('settings.language.description')}</p>
        <div className="max-w-xs">
          <LanguageSwitcher />
        </div>
      </Card>
    </div>
  );
}
