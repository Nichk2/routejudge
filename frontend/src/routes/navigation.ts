import { Clock, LayoutDashboard, Settings, Trophy, BarChart3 } from '@/components/ui/icons';
import type { PixelIconComponent } from '@/components/ui/icons';

export interface NavItem {
  path: string;
  /** i18next keys, not display text — resolve with t() at render time so a language switch updates them live. */
  labelKey: string;
  subtitleKey: string;
  icon: PixelIconComponent;
}

/**
 * Single source of truth for routing: Sidebar renders these as links,
 * Layout/Header derive the page title + subtitle from the active path.
 */
export const NAV_ITEMS: NavItem[] = [
  { path: '/', labelKey: 'nav.dashboard.label', subtitleKey: 'nav.dashboard.subtitle', icon: LayoutDashboard },
  { path: '/stats', labelKey: 'nav.stats.label', subtitleKey: 'nav.stats.subtitle', icon: BarChart3 },
  { path: '/history', labelKey: 'nav.history.label', subtitleKey: 'nav.history.subtitle', icon: Clock },
  { path: '/leaderboard', labelKey: 'nav.leaderboard.label', subtitleKey: 'nav.leaderboard.subtitle', icon: Trophy },
  { path: '/settings', labelKey: 'nav.settings.label', subtitleKey: 'nav.settings.subtitle', icon: Settings },
];

export const DEFAULT_PAGE_META = { labelKey: 'common.appName', subtitleKey: '' };
