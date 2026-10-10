import { useRef } from 'react';
import { PanelLeftClose, PanelLeftOpen, X } from '@/components/ui/icons';
import { NavLink } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import gsap from 'gsap';
import { useGSAP } from '@gsap/react';
import { NAV_ITEMS } from '../../routes/navigation';
import type { NavItem } from '../../routes/navigation';
import { cn } from '../../utils/cn';
import { useInteractiveScale } from '../../hooks/useInteractiveScale';
import { useMediaQuery } from '../../hooks/useMediaQuery';
import { useSettingsStore } from '../../store/useSettingsStore';
import { DURATION, EASE, prefersReducedMotion } from '../../lib/motion';
import { LanguageSwitcher } from './LanguageSwitcher';
import Logo from '../../images/routejudge-gavel-logo 1.png';

export interface SidebarProps {
  isOpen: boolean;
  onClose: () => void;
}

const APP_VERSION = '0.1.0';
const MOBILE_QUERY = '(max-width: 767px)';

const EXPANDED_WIDTH = 288; // w-72
const RAIL_WIDTH = 80; // icon-only rail when collapsed on desktop

function SidebarNavLink({ item, onClose, isRail }: { item: NavItem; onClose: () => void; isRail: boolean }) {
  const { t } = useTranslation();
  const motion = useInteractiveScale<HTMLAnchorElement>({ hoverX: isRail ? 0 : 3 });
  const label = t(item.labelKey);

  return (
    <NavLink
      ref={motion.ref}
      to={item.path}
      end={item.path === '/'}
      onClick={onClose}
      onMouseEnter={motion.onMouseEnter}
      onMouseLeave={motion.onMouseLeave}
      title={isRail ? label : undefined}
      className={({ isActive }) =>
        cn(
          'relative flex items-center gap-3 overflow-hidden rounded-control py-2.5 text-body font-medium transition-colors',
          isRail ? 'justify-center px-0' : 'px-3',
          isActive
            ? 'bg-sidebar-nav-bg-active text-sidebar-nav-text-active'
            : 'text-sidebar-nav-text hover:bg-sidebar-nav-bg-hover hover:text-sidebar-nav-text-hover'
        )
      }
    >
      {({ isActive }) => (
        <>
          <span
            className={cn(
              'absolute -left-4 h-6 w-1 rounded-r-full bg-sidebar-nav-accent-active transition-opacity',
              isActive ? 'opacity-100' : 'opacity-0'
            )}
            aria-hidden="true"
          />
          <item.icon size={18} className="shrink-0" />
          {!isRail && <span className="truncate">{label}</span>}
        </>
      )}
    </NavLink>
  );
}

export function Sidebar({ isOpen, onClose }: SidebarProps) {
  const { t } = useTranslation();
  const asideRef = useRef<HTMLElement>(null);
  const backdropRef = useRef<HTMLDivElement>(null);
  const hasAnimatedRef = useRef(false);
  const hasSizedRef = useRef(false);
  const isMobile = useMediaQuery(MOBILE_QUERY);
  const isCollapsed = useSettingsStore((s) => s.isSidebarCollapsed);
  const toggleSidebarCollapsed = useSettingsStore((s) => s.toggleSidebarCollapsed);

  // Rail mode only applies on desktop — mobile always shows the full drawer.
  const isRail = isCollapsed && !isMobile;

  useGSAP(
    () => {
      if (!asideRef.current) return;

      if (!isMobile) {
        // Desktop: the sidebar is static/in-flow — clear any transform a
        // prior mobile session left behind.
        gsap.set(asideRef.current, { clearProps: 'transform' });
        return;
      }

      const xPercent = isOpen ? 0 : -100;

      if (!hasAnimatedRef.current) {
        // First time this element is mobile: snap instantly, don't animate
        // in on page load / on first crossing into the mobile breakpoint.
        gsap.set(asideRef.current, { xPercent });
        hasAnimatedRef.current = true;
        return;
      }

      gsap.to(asideRef.current, {
        xPercent,
        duration: DURATION.base,
        ease: isOpen ? EASE.enter : EASE.exit,
        overwrite: 'auto',
      });
    },
    { dependencies: [isOpen, isMobile] }
  );

  // Desktop rail collapse — independent of the mobile transform above (a
  // different CSS property, so the two never fight each other).
  useGSAP(
    () => {
      if (!asideRef.current) return;
      const width = isRail ? RAIL_WIDTH : EXPANDED_WIDTH;

      if (!hasSizedRef.current || prefersReducedMotion()) {
        gsap.set(asideRef.current, { width });
        hasSizedRef.current = true;
        return;
      }

      gsap.to(asideRef.current, { width, duration: DURATION.base, ease: EASE.enter, overwrite: 'auto' });
    },
    { dependencies: [isRail] }
  );

  useGSAP(
    () => {
      gsap.to(backdropRef.current, {
        opacity: isOpen ? 1 : 0,
        pointerEvents: isOpen ? 'auto' : 'none',
        duration: DURATION.base,
        ease: isOpen ? EASE.enter : EASE.exit,
        overwrite: 'auto',
      });
    },
    { dependencies: [isOpen] }
  );

  return (
    <>
      {/* Mobile backdrop */}
      <div
        ref={backdropRef}
        aria-hidden={!isOpen}
        onClick={onClose}
        className="pointer-events-none fixed inset-0 z-30 bg-sidebar-backdrop/40 opacity-0 md:hidden"
      />

      <aside
        ref={asideRef}
        className="fixed inset-y-0 left-0 z-40 flex shrink-0 flex-col overflow-hidden border-r border-sidebar-border bg-sidebar-bg md:static"
      >
        <div className="flex flex-col gap-2 px-4 py-6">
          <div className={cn('hidden md:flex', isRail ? 'justify-center' : 'justify-end')}>
            <button
              type="button"
              onClick={toggleSidebarCollapsed}
              aria-label={t(isCollapsed ? 'common.expandSidebar' : 'common.collapseSidebar')}
              className="cursor-pointer rounded-control p-1.5 text-sidebar-nav-text hover:bg-sidebar-nav-bg-hover"
            >
              {isCollapsed ? <PanelLeftOpen size={18} /> : <PanelLeftClose size={18} />}
            </button>
          </div>

          <div className={cn('flex items-center', isRail ? 'justify-center px-0' : 'px-2')}>
            <div className="flex h-10 w-10  shrink-0 items-center  justify-center text-sidebar-logo-text">
              <img src={Logo} alt="logo" />
            </div>
            {!isRail && (
              <div className="min-w-0 flex-1 leading-tight">
                <p className="truncate text-heading-sm font-bold text-sidebar-title-text">{t('common.appName')}</p>
              </div>
            )}
            <button
              type="button"
              onClick={onClose}
              aria-label={t('common.closeMenu')}
              className="shrink-0 rounded-control p-1.5 cursor-pointer text-sidebar-nav-text hover:bg-sidebar-nav-bg-hover md:hidden"
            >
              <X size={20} />
            </button>
          </div>
        </div>

        <nav className="flex-1 space-y-1 overflow-y-auto px-4 py-2">
          {NAV_ITEMS.map((item) => (
            <SidebarNavLink key={item.path} item={item} onClose={onClose} isRail={isRail} />
          ))}
        </nav>

        {!isRail && (
          <div className="flex flex-col gap-3 border-t border-sidebar-footer-border px-6 py-4">
            <LanguageSwitcher />
            <p className="text-caption text-sidebar-footer-text">{t('common.version', { version: APP_VERSION })}</p>
          </div>
        )}
      </aside>
    </>
  );
}
