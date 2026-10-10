import i18n from 'i18next';
import { initReactI18next } from 'react-i18next';
import LanguageDetector from 'i18next-browser-languagedetector';
import pt from './locales/pt.json';
import en from './locales/en.json';
import zh from './locales/zh.json';

export const SUPPORTED_LANGUAGES = [
  { code: 'pt', label: 'Português' },
  { code: 'en', label: 'English' },
  { code: 'zh', label: '中文' },
] as const;

export type SupportedLanguageCode = (typeof SUPPORTED_LANGUAGES)[number]['code'];

/** BCP47 tags for Intl.* formatting (Date, Number) — i18next itself only needs the short code. */
export const INTL_LOCALE: Record<SupportedLanguageCode, string> = {
  pt: 'pt-BR',
  en: 'en-US',
  zh: 'zh-CN',
};

const STORAGE_KEY = 'routejudge-language';

void i18n
  .use(LanguageDetector)
  .use(initReactI18next)
  .init({
    resources: {
      pt: { translation: pt },
      en: { translation: en },
      zh: { translation: zh },
    },
    fallbackLng: 'pt',
    supportedLngs: ['pt', 'en', 'zh'],
    load: 'languageOnly',
    detection: {
      order: ['localStorage', 'navigator'],
      caches: ['localStorage'],
      lookupLocalStorage: STORAGE_KEY,
      convertDetectedLanguage: (lng: string) => lng.split('-')[0],
    },
    interpolation: { escapeValue: false },
  });

export default i18n;
