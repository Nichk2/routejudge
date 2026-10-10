import { useRef } from 'react';
import gsap from 'gsap';
import { useGSAP } from '@gsap/react';
import { DURATION, EASE, prefersReducedMotion } from '@/lib/motion';
import type { StatsResponse } from '@/types';

/**
 * Backend computes `cost_saved` as `(total_queries * GPT4_FLAT_RATE) - actual_cost`
 * (see backend/main.py get_stats) but only returns the difference — the two
 * underlying figures aren't exposed. Reconstructed here from the same flat
 * rate rather than adding a backend field for a display-only breakdown.
 */
const GPT4_FLAT_RATE = 0.03;

export function useCostSavings(stats: StatsResponse | null) {
  const fillRef = useRef<HTMLDivElement>(null);

  const estimatedGpt4Cost = (stats?.total_queries ?? 0) * GPT4_FLAT_RATE;
  const actualCost = Math.max(estimatedGpt4Cost - (stats?.cost_saved ?? 0), 0);
  const savingsPercent =
    stats && estimatedGpt4Cost > 0
      ? Math.min(Math.max((stats.cost_saved / estimatedGpt4Cost) * 100, 0), 100)
      : 0;
  const roundedPercent = Math.round(savingsPercent);

  useGSAP(
    () => {
      if (!fillRef.current || !stats) return;
      if (prefersReducedMotion()) {
        gsap.set(fillRef.current, { width: `${savingsPercent}%` });
        return;
      }
      gsap.to(fillRef.current, {
        width: `${savingsPercent}%`,
        duration: DURATION.slow,
        ease: EASE.enter,
        overwrite: 'auto',
      });
    },
    { dependencies: [savingsPercent, stats] }
  );

  return { fillRef, estimatedGpt4Cost, actualCost, roundedPercent };
}
