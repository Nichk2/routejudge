import * as echarts from 'echarts/core';
import { BarChart, PieChart } from 'echarts/charts';
import { GridComponent, LegendComponent, TooltipComponent } from 'echarts/components';
import { CanvasRenderer } from 'echarts/renderers';
import { danger, neutral, success, warning } from '../styles/tokens';
import type { Difficulty } from '../types';

// Tree-shaken registration (~1/3 the size of the full `echarts` bundle) —
// import from this module (not `echarts` directly) anywhere a chart is built.
echarts.use([BarChart, PieChart, GridComponent, LegendComponent, TooltipComponent, CanvasRenderer]);

export { echarts };

/*
 * Pixel theme note: `CHART_INK` below already reflects the retro "console"
 * palette without any edit here — it just reads neutral[...]/success[...]/etc.
 * from src/styles/tokens.ts, which was repointed at the saturated pixel ramps
 * in phase 1. Same font-family string as --font-sans in index.css (kept as
 * a literal, not var(), since ECharts renders to <canvas> and can't resolve
 * CSS custom properties) — Press Start 2P is deliberately NOT used here, it's
 * unreadable at chart label sizes (12-13px).
 */
export const CHART_FONT_FAMILY = '"Pixelify Sans Variable", ui-sans-serif, system-ui, sans-serif';

/**
 * Chart chrome — mirrors the app's neutral design tokens (see index.css)
 * rather than the dataviz skill's generic defaults, so charts sit flush
 * with the rest of the UI. Light-mode only: the app has no dark theme yet.
 */
export const CHART_INK = {
  primary: neutral[900],
  secondary: neutral[600],
  muted: neutral[400],
  grid: neutral[200],
  axisLine: neutral[300],
  // Dracula theme: was a hardcoded '#ffffff' — charts always sit inside a
  // Card, so this now matches --color-card-bg (neutral-100) instead of
  // assuming a light page.
  surface: neutral[100],
};

/**
 * EASY/MEDIUM/HARD chart mark colors. Deliberately a 600-step (darker, more
 * saturated) than the Badge component's 100/300/700 tint — a solid chart
 * mark needs ≥3:1 contrast on white, a badge's light-tint background doesn't.
 *
 * Validated with the dataviz skill's palette checker against a white surface:
 * passes contrast and the normal-vision floor, but the danger↔success pair
 * only clears ΔE 5.8 for CVD (deuteranopia) — below the 6 floor, an inherent
 * red/green confusion no re-step fixes. Mitigated here by never relying on
 * hue alone: every chart using these colors also direct-labels each segment
 * with its category name (see DistributionChart / BarChart usage).
 */
export const DIFFICULTY_CHART_COLORS: Record<Difficulty, string> = {
  EASY: success[600],
  MEDIUM: warning[600],
  HARD: danger[600],
};

/*
 * Pixel theme: hard dark outline + flat offset shadow (no blur, no radius),
 * matching Card/Button's shadow-pixel-sm language — a soft drop shadow here
 * would read as the one un-pixelated surface left in the app.
 */
export function baseTooltip() {
  return {
    backgroundColor: CHART_INK.surface,
    borderColor: CHART_INK.primary,
    borderWidth: 2,
    padding: 10,
    textStyle: { color: CHART_INK.primary, fontFamily: CHART_FONT_FAMILY, fontSize: 12 },
    extraCssText: `box-shadow: 3px 3px 0 0 ${CHART_INK.primary}; border-radius: 0;`,
  };
}
