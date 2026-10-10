import { useEffect, useRef } from 'react';
import { useTranslation } from 'react-i18next';
import gsap from 'gsap';
import { useGSAP } from '@gsap/react';
import { SUPPORTED_LANGUAGES } from '../../i18n/config';
import { cn } from '../../utils/cn';
import { DURATION, EASE, prefersReducedMotion } from '../../lib/motion';

const SHORT_LABEL: Record<string, string> = { pt: 'PT', en: 'EN', zh: '中' };

/** How long to keep re-snapping after the last detected resize — comfortably longer than the Sidebar's own ~250ms width tween. */
const SETTLE_WINDOW_MS = 400;

/** Persists via i18next-browser-languagedetector's localStorage cache — no extra wiring needed here. */
export function LanguageSwitcher() {
  const { t, i18n } = useTranslation();
  const containerRef = useRef<HTMLDivElement>(null);
  const pillRef = useRef<HTMLDivElement>(null);
  const buttonRefs = useRef<Record<string, HTMLButtonElement | null>>({});
  const hasPositionedRef = useRef(false);
  // Always current, unlike a value captured in the ResizeObserver's closure below.
  const activeLanguageRef = useRef(i18n.language);
  activeLanguageRef.current = i18n.language;

  const snapToActiveButton = () => {
    const activeButton = buttonRefs.current[activeLanguageRef.current];
    if (!activeButton || !pillRef.current) return;
    gsap.set(pillRef.current, { x: activeButton.offsetLeft, width: activeButton.offsetWidth });
  };

  useGSAP(
    () => {
      const activeButton = buttonRefs.current[i18n.language];
      if (!activeButton || !pillRef.current) return;

      const target = { x: activeButton.offsetLeft, width: activeButton.offsetWidth };

      // First run (mount, or a button's size changing under it): snap into
      // place instead of sliding in from a 0-width pill at the origin.
      if (!hasPositionedRef.current || prefersReducedMotion()) {
        gsap.set(pillRef.current, target);
        hasPositionedRef.current = true;
        return;
      }

      gsap.to(pillRef.current, { ...target, duration: DURATION.base, ease: EASE.enter, overwrite: 'auto' });
    },
    { dependencies: [i18n.language] }
  );

  // The pill's position is measured from the buttons' pixel offsets, which
  // only stay correct while the surrounding layout is static. This switcher
  // lives in the Sidebar's footer, and the Sidebar's own width now animates
  // (collapse/expand rail) — the buttons keep moving under it for the
  // duration of that tween. A single ResizeObserver snap per callback isn't
  // enough: browsers are free to coalesce multiple resizes into fewer
  // notifications (especially under any load), so relying on "one callback
  // == one accurate frame" leaves the pill stranded on a stale mid-tween
  // reading — confirmed by two otherwise-identical test runs converging to
  // different final positions. Instead, once a resize is detected, keep
  // re-snapping on every animation frame for a settle window, not just once.
  useEffect(() => {
    const container = containerRef.current;
    if (!container || typeof ResizeObserver === 'undefined') return;

    let rafId: number | null = null;
    let settleUntil = 0;

    const pump = () => {
      snapToActiveButton();
      if (performance.now() < settleUntil) {
        rafId = requestAnimationFrame(pump);
      } else {
        rafId = null;
      }
    };

    const observer = new ResizeObserver(() => {
      settleUntil = performance.now() + SETTLE_WINDOW_MS;
      if (rafId === null) {
        rafId = requestAnimationFrame(pump);
      }
    });

    observer.observe(container);
    return () => {
      observer.disconnect();
      if (rafId !== null) cancelAnimationFrame(rafId);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps -- snapToActiveButton reads refs only, safe to omit
  }, []);

  return (
    <div
      ref={containerRef}
      role="group"
      aria-label={t('common.language')}
      className="relative flex gap-1 rounded-control bg-neutral-200 p-1"
    >
      {/* Dracula theme: track/pill bumped off neutral-100/white — the sidebar itself sits on neutral-100, and `white` doesn't exist as a dark-mode surface. Pill uses primary so the active language reads as a clear brand-colored indicator. */}
      <div ref={pillRef} className="absolute inset-y-1 left-0 rounded-compact bg-primary-600 shadow-pixel-sm" aria-hidden="true" />

      {SUPPORTED_LANGUAGES.map(({ code, label }) => {
        const isActive = i18n.language === code;
        return (
          <button
            key={code}
            ref={(el) => {
              buttonRefs.current[code] = el;
            }}
            type="button"
            onClick={() => void i18n.changeLanguage(code)}
            aria-pressed={isActive}
            title={label}
            className={cn(
              'relative z-10 flex-1 cursor-pointer rounded-compact px-2 py-1 text-caption font-medium transition-colors',
              isActive ? 'text-neutral-900' : 'text-neutral-500 hover:text-neutral-700'
            )}
          >
            {SHORT_LABEL[code] ?? code.toUpperCase()}
          </button>
        );
      })}
    </div>
  );
}
