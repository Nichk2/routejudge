import { useRef } from 'react';
import gsap from 'gsap';
import { DURATION, EASE, prefersReducedMotion } from '../lib/motion';

export interface InteractiveScaleOptions {
  /** Scale applied on hover. */
  hoverScale?: number;
  /** Vertical lift (px, negative = up) applied on hover. */
  hoverY?: number;
  /** Horizontal nudge (px) applied on hover — useful for list/nav rows. */
  hoverX?: number;
  /** Scale applied while pressed (mouse/touch down). */
  pressScale?: number;
  /** Horizontal nudge (px) applied while pressed — pairs with a hard offset shadow (pixel-bevel buttons) to fake the shadow "closing" as the button sinks. */
  pressX?: number;
  /** Vertical nudge (px) applied while pressed — see pressX. */
  pressY?: number;
  /** Overrides EASE.base for this instance — e.g. EASE.pixelStep for a discrete, arcade-style snap instead of a smooth curve. */
  ease?: string;
  disabled?: boolean;
}

/**
 * Attaches GSAP-driven hover/press feedback to any element. Spread the
 * returned handlers onto the element and set `ref` on it — works with
 * mouse and touch, and no-ops under prefers-reduced-motion.
 */
export function useInteractiveScale<T extends HTMLElement>({
  hoverScale = 1.03,
  hoverY = 0,
  hoverX = 0,
  pressScale = 0.97,
  pressX = 0,
  pressY = 0,
  ease = EASE.base,
  disabled = false,
}: InteractiveScaleOptions = {}) {
  const ref = useRef<T>(null);

  const animate = (vars: gsap.TweenVars) => {
    if (disabled || !ref.current || prefersReducedMotion()) return;
    gsap.to(ref.current, { ...vars, duration: DURATION.fast, ease, overwrite: 'auto' });
  };

  return {
    ref,
    onMouseEnter: () => animate({ scale: hoverScale, y: hoverY, x: hoverX }),
    onMouseLeave: () => animate({ scale: 1, y: 0, x: 0 }),
    onMouseDown: () => animate({ scale: pressScale, x: pressX, y: pressY }),
    onMouseUp: () => animate({ scale: hoverScale, x: hoverX, y: hoverY }),
    onTouchStart: () => animate({ scale: pressScale, x: pressX, y: pressY }),
    onTouchEnd: () => animate({ scale: 1, y: 0, x: 0 }),
  };
}
