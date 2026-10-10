import type { Difficulty } from '../types';
import { danger, success, warning } from '../styles/tokens';

/** Semantic color tokens per difficulty, used for badges, charts, borders. */
export const DIFFICULTY_COLORS: Record<Difficulty, { text: string; bg: string; border: string; hex: string }> = {
  EASY: { text: 'text-success-700', bg: 'bg-success-100', border: 'border-success-300', hex: success[500] },
  MEDIUM: { text: 'text-warning-700', bg: 'bg-warning-100', border: 'border-warning-300', hex: warning[500] },
  HARD: { text: 'text-danger-700', bg: 'bg-danger-100', border: 'border-danger-300', hex: danger[500] },
};

export const DIFFICULTY_ORDER: Difficulty[] = ['EASY', 'MEDIUM', 'HARD'];

export const PAGINATION = {
  DEFAULT_PAGE_SIZE: 10,
  PAGE_SIZE_OPTIONS: [10, 25, 50],
  MAX_HISTORY_ITEMS: 500,
} as const;
