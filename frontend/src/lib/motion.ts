/**
 * Shared GSAP motion tokens — the animation equivalent of the color tokens
 * in index.css. Components should pull durations/easings from here instead
 * of hardcoding numbers, so the whole app's "feel" changes in one place.
 */

export const EASE = {
  /** Default for hover/press micro-interactions. */
  base: 'power2.out',
  /** Entrances (fades, slides in) — a touch of overshoot-free smoothness. */
  enter: 'power3.out',
  /** Exits — slightly quicker than entrances. */
  exit: 'power2.in',
  /**
   * Pixel theme (phase 7): discrete frame-by-frame motion — GSAP's built-in
   * SteppedEase, registered natively under the "steps" name (no plugin
   * import needed). Reserved for the one interaction the retro identity is
   * actually about — the button press (see Button.tsx) — not applied as
   * the app-wide default. Sidebar/drawer/fade motion stays on `base`/
   * `enter`/`exit`: those are wayfinding, and choppy navigation reads as
   * broken, not charming. Spend the "arcade" feel in one place.
   */
  pixelStep: 'steps(5)',
} as const;

export const DURATION = {
  fast: 0.15,
  base: 0.25,
  slow: 0.4,
} as const;

/** SSR-safe check; also the single place that respects the user's OS motion preference. */
export const prefersReducedMotion = (): boolean =>
  typeof window !== 'undefined' && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
