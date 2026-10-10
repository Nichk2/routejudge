import { create } from 'zustand';
import { devtools } from 'zustand/middleware';
import i18n from 'i18next';
import { ApiError, routeQuery, submitFeedback } from '../api/client';
import type { HistoryItem, RouteResponse } from '../types';

/**
 * Central app state (replaces the earlier AppState/AppAction reducer plan).
 * Zustand instead of Context+useReducer: no provider wrapping needed, and
 * components subscribe to just the slice they read, so a Sidebar re-render
 * doesn't happen when `isLoading` flips during a query submit.
 */
interface AppData {
  currentQuery: string;
  isLoading: boolean;
  error: string | null;
  lastRoute: RouteResponse | null;
  lastQueryId: number | null;
  history: HistoryItem[];
}

interface AppActions {
  setQuery: (query: string) => void;
  /** Classifies + routes a query (defaults to `currentQuery`) and stores the recommendation. */
  submitQuery: (query?: string) => Promise<void>;
  /** Rates the most recently routed query. No-ops with an error if there's nothing to rate yet. */
  rateLastQuery: (rating: number, comment?: string) => Promise<void>;
  clearError: () => void;
  reset: () => void;
}

export type AppStore = AppData & AppActions;

const initialData: AppData = {
  currentQuery: '',
  isLoading: false,
  error: null,
  lastRoute: null,
  lastQueryId: null,
  history: [],
};

const messageFor = (err: unknown): string =>
  err instanceof ApiError ? err.message : i18n.t('messages.unknownError');

export const useAppStore = create<AppStore>()(
  devtools(
    (set, get) => ({
      ...initialData,

      setQuery: (query) => set({ currentQuery: query }, false, 'setQuery'),

      submitQuery: async (query) => {
        const trimmed = (query ?? get().currentQuery).trim();
        if (!trimmed) {
          set({ error: i18n.t('messages.emptyQuery') }, false, 'submitQuery/empty');
          return;
        }

        set({ isLoading: true, error: null }, false, 'submitQuery/start');
        try {
          const route = await routeQuery(trimmed);
          set(
            { lastRoute: route, lastQueryId: route.query_id, isLoading: false, currentQuery: '' },
            false,
            'submitQuery/success'
          );
        } catch (err) {
          set({ isLoading: false, error: messageFor(err) }, false, 'submitQuery/error');
        }
      },

      rateLastQuery: async (rating, comment) => {
        const queryId = get().lastQueryId;
        if (queryId == null) {
          set({ error: i18n.t('messages.noRecentQuery') }, false, 'rateLastQuery/missing-id');
          return;
        }
        try {
          await submitFeedback({ query_id: queryId, rating, comment });
        } catch (err) {
          set({ error: messageFor(err) }, false, 'rateLastQuery/error');
        }
      },

      clearError: () => set({ error: null }, false, 'clearError'),

      reset: () => set(initialData, false, 'reset'),
    }),
    { name: 'routejudge-app-store' }
  )
);
