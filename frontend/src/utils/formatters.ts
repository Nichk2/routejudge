import i18n from 'i18next';
import { INTL_LOCALE } from '../i18n/config';
import type { SupportedLanguageCode } from '../i18n/config';
import type { Difficulty } from '../types';

const currentIntlLocale = (): string => INTL_LOCALE[i18n.language as SupportedLanguageCode] ?? INTL_LOCALE.pt;

/** Costs are fractions of a cent (e.g. 0.0001), so use up to 4 significant decimals. */
export const formatCurrency = (value: number): string => {
  if (value === 0) return '$0.00';
  const decimals = Math.abs(value) < 0.01 ? 4 : 2;
  return `$${value.toFixed(decimals)}`;
};

export const formatLatency = (ms: number): string => {
  if (ms < 1000) return `${Math.round(ms)}ms`;
  return `${(ms / 1000).toFixed(2)}s`;
};

export const formatDate = (timestamp: string): string => {
  const date = new Date(timestamp.endsWith('Z') ? timestamp : `${timestamp}Z`);
  if (Number.isNaN(date.getTime())) return timestamp;
  return new Intl.DateTimeFormat(currentIntlLocale(), {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  }).format(date);
};

/**
 * Takes `t` from the caller's useTranslation() rather than reading the
 * i18next singleton directly — `t`'s reference changes when the language
 * does, so it doubles as the correct dependency for a useMemo/useCallback
 * that calls this (the singleton's `i18n.language` isn't visible to those,
 * since nothing in the memo body reads it directly).
 */
export const formatDifficulty = (difficulty: Difficulty, t: (key: string) => string): string =>
  t(`difficulty.${difficulty.toLowerCase()}`);

/** Model ids are proper nouns (brand names) — same across every language, so no i18n needed here. */
const MODEL_DISPLAY_NAMES: Record<string, string> = {
  tinyllama: 'TinyLlama',
  'tinyllama-router-v2': 'TinyLlama Router v2',
  'qwen2.5:3b': 'Qwen 2.5 3B',
  'gpt-3.5-turbo': 'GPT-3.5 Turbo',
  'gpt-4': 'GPT-4',
  mistral: 'Mistral',
};

export const formatModelName = (model: string): string => MODEL_DISPLAY_NAMES[model] ?? model;
