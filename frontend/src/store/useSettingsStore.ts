import { create } from 'zustand';
import { devtools, persist } from 'zustand/middleware';

/**
 * User-editable preferences that should survive a page reload — distinct
 * from useAppStore, which is session-only (current query, last route) and
 * intentionally resets on load. This is also where a future dark/light
 * theme preference belongs.
 */
interface SettingsState {
  displayName: string;
  /** A resized data URL (see utils/image.ts) — never a raw uploaded file. */
  avatarUrl: string | null;
  /** Desktop-only rail collapse — mobile always uses the full-width drawer regardless. */
  isSidebarCollapsed: boolean;
  setDisplayName: (name: string) => void;
  setAvatarUrl: (avatarUrl: string | null) => void;
  toggleSidebarCollapsed: () => void;
}

export const useSettingsStore = create<SettingsState>()(
  devtools(
    persist(
      (set) => ({
        displayName: '',
        avatarUrl: null,
        isSidebarCollapsed: false,
        setDisplayName: (displayName) => set({ displayName }, false, 'setDisplayName'),
        setAvatarUrl: (avatarUrl) => set({ avatarUrl }, false, 'setAvatarUrl'),
        toggleSidebarCollapsed: () =>
          set((state) => ({ isSidebarCollapsed: !state.isSidebarCollapsed }), false, 'toggleSidebarCollapsed'),
      }),
      { name: 'routejudge-settings' }
    ),
    { name: 'routejudge-settings-store' }
  )
);
