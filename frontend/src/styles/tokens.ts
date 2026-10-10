/**
 * JS-side mirror of the semantic color tokens defined in `src/index.css`
 * (@theme block). Tailwind classes (bg-primary-600, text-danger-700, ...)
 * are the source of truth for anything rendered as HTML; this file exists
 * only for consumers that need a raw hex value in JS — chart libraries,
 * canvas, inline SVG fills. Keep the two in sync by hand.
 *
 * Dracula theme: ramps anchored on the Dracula spec's named colors.
 * `neutral` is inverted vs. a typical light-mode ramp — 50 is the darkest
 * step (page background), 900 is the lightest (foreground text). See the
 * longer note in index.css's @theme block.
 */

export type ColorScale = Record<50 | 100 | 200 | 300 | 400 | 500 | 600 | 700 | 800 | 900, string>;

export const primary: ColorScale = {
  50: '#f4eefe',
  100: '#e6d6fd',
  200: '#d0b3fb',
  300: '#bd93f9',
  400: '#a873f0',
  500: '#9257e0',
  600: '#7c3fc9',
  700: '#632fa0',
  800: '#492277',
  900: '#2e1650',
};

export const success: ColorScale = {
  50: '#eafff1',
  100: '#c8ffd9',
  200: '#93feb4',
  300: '#50fa7b',
  400: '#2fe563',
  500: '#1ec74e',
  600: '#16a33e',
  700: '#0f7d30',
  800: '#0a5722',
  900: '#063115',
};

export const warning: ColorScale = {
  50: '#fff6ec',
  100: '#ffe6c7',
  200: '#ffd29a',
  300: '#ffb86c',
  400: '#f89f45',
  500: '#e8822a',
  600: '#c4661a',
  700: '#964e14',
  800: '#67370e',
  900: '#392007',
};

export const danger: ColorScale = {
  50: '#ffefef',
  100: '#ffd2d2',
  200: '#ffa3a3',
  300: '#ff7373',
  400: '#ff5555',
  500: '#f23636',
  600: '#d61f1f',
  700: '#a81616',
  800: '#7a0f0f',
  900: '#4c0808',
};

export const neutral: ColorScale = {
  50: '#282a36',
  100: '#44475a',
  200: '#4d5066',
  300: '#565a72',
  400: '#6272a4',
  500: '#8185a3',
  600: '#a3a6bd',
  700: '#c6c8d6',
  800: '#e2e3ea',
  900: '#f8f8f2',
};

export const tokens = { primary, success, warning, danger, neutral };
