import { Suspense, useRef, useState } from 'react';
import { Outlet, useLocation } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import gsap from 'gsap';
import { useGSAP } from '@gsap/react';
import { DEFAULT_PAGE_META, NAV_ITEMS } from '../../routes/navigation';
import { DURATION, EASE, prefersReducedMotion } from '../../lib/motion';
import { useSettingsStore } from '../../store/useSettingsStore';
import { Spinner } from '../ui/Spinner';
import { Header } from './Header';
import { Sidebar } from './Sidebar';

export function Layout() {
  const { t } = useTranslation();
  const [isSidebarOpen, setSidebarOpen] = useState(false);
  const { pathname } = useLocation();
  const mainRef = useRef<HTMLElement>(null);
  const displayName = useSettingsStore((s) => s.displayName);
  const avatarUrl = useSettingsStore((s) => s.avatarUrl);

  const activeItem = NAV_ITEMS.find((item) => item.path === pathname);
  const { labelKey, subtitleKey } = activeItem ?? DEFAULT_PAGE_META;
  const title = t(labelKey);
  const subtitle = subtitleKey ? t(subtitleKey) : undefined;

  useGSAP(
    () => {
      if (prefersReducedMotion() || !mainRef.current) return;
      gsap.fromTo(
        mainRef.current,
        { opacity: 0, y: 8 },
        { opacity: 1, y: 0, duration: DURATION.slow, ease: EASE.enter, overwrite: 'auto' }
      );
    },
    { dependencies: [pathname] }
  );

  return (
    <div className="flex min-h-screen bg-neutral-50">
      <Sidebar isOpen={isSidebarOpen} onClose={() => setSidebarOpen(false)} />

      <div className="flex min-w-0 flex-1 flex-col">
        <Header
          title={title}
          subtitle={subtitle}
          userName={displayName || t('common.userName')}
          avatarSrc={avatarUrl}
          onMenuClick={() => setSidebarOpen(true)}
        />

        <main ref={mainRef} className="flex-1 p-4 md:p-8">
          <Suspense fallback={<div className="flex justify-center py-16"><Spinner size="lg" /></div>}>
            <Outlet />
          </Suspense>
        </main>
      </div>
    </div>
  );
}
