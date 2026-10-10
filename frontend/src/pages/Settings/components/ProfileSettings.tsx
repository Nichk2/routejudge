import { useTranslation } from 'react-i18next';
import { Avatar, Button, Card, CardHeader, CardTitle, Input } from '@/components/ui';
import { useProfileSettings } from './useProfileSettings';

export function ProfileSettings() {
  const { t } = useTranslation();
  const { displayName, avatarUrl, setDisplayName, setAvatarUrl, fileInputRef, error, handleFileChange } =
    useProfileSettings();

  return (
    <Card>
      <CardHeader>
        <CardTitle>{t('settings.profile.title')}</CardTitle>
      </CardHeader>

      <input
        ref={fileInputRef}
        type="file"
        accept="image/*"
        className="hidden"
        onChange={handleFileChange}
      />

      <div className="flex items-center gap-4">
        <Avatar name={displayName || t('common.userName')} src={avatarUrl ?? undefined} size="lg" />
        <div className="flex flex-col gap-2">
          <div className="flex gap-2">
            <Button variant="secondary" size="sm" onClick={() => fileInputRef.current?.click()}>
              {t('settings.profile.changePhoto')}
            </Button>
            {avatarUrl && (
              <Button variant="ghost" size="sm" onClick={() => setAvatarUrl(null)}>
                {t('settings.profile.removePhoto')}
              </Button>
            )}
          </div>
          <p className="text-caption text-neutral-500">{t('settings.profile.photoHint')}</p>
          {error && <p className="text-caption text-danger-600">{error}</p>}
        </div>
      </div>

      <div className="mt-4 max-w-sm">
        <Input
          label={t('settings.profile.nameLabel')}
          placeholder={t('settings.profile.namePlaceholder')}
          value={displayName}
          onChange={setDisplayName}
        />
      </div>
    </Card>
  );
}
