import { useRef, useState } from 'react';
import type { ChangeEvent } from 'react';
import { useTranslation } from 'react-i18next';
import { useSettingsStore } from '@/store/useSettingsStore';
import { MAX_UPLOAD_BYTES, resizeImageToDataUrl } from '@/utils/image';

export function useProfileSettings() {
  const { t } = useTranslation();
  const displayName = useSettingsStore((s) => s.displayName);
  const avatarUrl = useSettingsStore((s) => s.avatarUrl);
  const setDisplayName = useSettingsStore((s) => s.setDisplayName);
  const setAvatarUrl = useSettingsStore((s) => s.setAvatarUrl);

  const fileInputRef = useRef<HTMLInputElement>(null);
  const [error, setError] = useState<string | null>(null);

  const handleFileChange = async (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    event.target.value = ''; // reset so picking the same file twice still fires onChange
    if (!file) return;

    if (!file.type.startsWith('image/') || file.size > MAX_UPLOAD_BYTES) {
      setError(t('settings.profile.photoError'));
      return;
    }

    try {
      const dataUrl = await resizeImageToDataUrl(file);
      setAvatarUrl(dataUrl);
      setError(null);
    } catch {
      setError(t('settings.profile.photoError'));
    }
  };

  return {
    displayName,
    avatarUrl,
    setDisplayName,
    setAvatarUrl,
    fileInputRef,
    error,
    handleFileChange: (event: ChangeEvent<HTMLInputElement>) => void handleFileChange(event),
  };
}
