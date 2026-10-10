import { Menu } from '@/components/ui/icons';
import { useTranslation } from 'react-i18next';
import { Avatar } from '../ui/Avatar';

export interface HeaderProps {
  title: string;
  subtitle?: string;
  userName: string;
  avatarSrc?: string | null;
  onMenuClick: () => void;
}

export function Header({ title, subtitle, userName, avatarSrc, onMenuClick }: HeaderProps) {
  const { t } = useTranslation();

  return (
    <header className="flex items-center justify-between gap-4 border-b border-header-border bg-header-bg px-4 py-4 md:px-8">
      <div className="flex min-w-0 items-center gap-3">
        <button
          type="button"
          onClick={onMenuClick}
          aria-label={t('common.openMenu')}
          className="shrink-0 rounded-control p-2 text-header-menu-icon hover:bg-header-menu-bg-hover md:hidden"
        >
          <Menu size={22} />
        </button>

        <div className="min-w-0">
          <div className="flex items-center gap-2">
            {/* font-display (Press Start 2P) is a fixed weight-400 face — no font-bold here, it'd just trigger a blurry synthetic-bold fallback */}
            <h1 className="truncate text-heading font-display text-header-title-text md:text-heading-lg">{title}</h1>
          </div>
          {subtitle && <p className="truncate text-body text-header-subtitle-text">{subtitle}</p>}
        </div>
      </div>

      <Avatar name={userName} src={avatarSrc ?? undefined} className="shrink-0" />
    </header>
  );
}
