import { createPixelIcon } from './PixelIcon';
import type { PixelIconProps } from './PixelIcon';

export type { PixelIconProps, PixelIconComponent } from './PixelIcon';

/*
 * Pixel-theme icon set (phase 4). Drop-in replacement for the lucide-react
 * icons this app used — same exported names, so call sites only need to
 * swap their import source, not their JSX. Path data for the 22 direct
 * matches is copied from pixelarticons (MIT, github.com/halfmage/pixelarticons);
 * the 5 without a source-set equivalent (ChevronsLeft/Right, PanelLeftOpen/Close,
 * StarHalf) are hand-composed below in the same 24x24 block-grid style.
 */

export const ArrowDown = createPixelIcon(
  'M13 12h6v2h-2v2h-2v2h-2v2h-2v-2H9v-2H7v-2H5v-2h6V4h2v8Z',
  'ArrowDown'
);

export const ArrowUp = createPixelIcon(
  [
    'M11 20h2V4h-2zm2-12h2V6h-2zm2 2h2V8h-2zm2 2h2v-2h-2zm-6-4H9V6h2z',
    'M15 10H7V8h8zm2 2H5v-2h12z',
  ],
  'ArrowUp'
);

/** Sort indicator — reuses pixelarticons' chevrons-vertical glyph. */
export const ArrowUpDown = createPixelIcon(
  'M13 20h-2v-2h2v2Zm-2-2H9v-2h2v2Zm4 0h-2v-2h2v2Zm-6-2H7v-2h2v2Zm8-2v2h-2v-2h2Zm-8-4H7V8h2v2Zm8 0h-2V8h2v2Zm-6-2H9V6h2v2Zm4 0h-2V6h2v2Zm-2-2h-2V4h2v2Z',
  'ArrowUpDown'
);

export const BarChart3 = createPixelIcon(
  'M4 20h18v2H4zM2 2h2v18H2zm16 11v3h-2v-3zM8 13v3H6v-3zm8-2v2H8v-2zm0 5v2H8v-2zm4-12v3h-2V4zM8 4v3H6V4zm10-2v2H8V2zm0 5v2H8V7z',
  'BarChart3'
);

export const Bot = createPixelIcon(
  'M5 7h14v2H5zm0 12h14v2H5zM3 9h2v10H3zm16 0h2v10h-2zM1 13h2v2H1zm20 0h2v2h-2zM11 5h2v2h-2zM7 3h4v2H7zm1 9h2v4H8zm6 0h2v4h-2z',
  'Bot'
);

export const ChevronDown = createPixelIcon(
  'M13 16h-2v-2h2v2Zm-2-2H9v-2h2v2Zm4 0h-2v-2h2v2Zm-6-2H7v-2h2v2Zm8 0h-2v-2h2v2ZM7 10H5V8h2v2Zm12 0h-2V8h2v2Z',
  'ChevronDown'
);

const CHEVRON_LEFT_D = 'M8 13v-2h2v2H8Zm2-2V9h2v2h-2Zm0 4v-2h2v2h-2Zm2-6V7h2v2h-2Zm0 8v-2h2v2h-2Zm2-10V5h2v2h-2Zm0 12v-2h2v2h-2Z';
const CHEVRON_RIGHT_D = 'M16 13v-2h-2v2h2Zm-2-2V9h-2v2h2Zm0 4v-2h-2v2h2Zm-2-6V7h-2v2h2Zm0 8v-2h-2v2h2ZM10 7V5H8v2h2Zm0 12v-2H8v2h2Z';

export const ChevronLeft = createPixelIcon(CHEVRON_LEFT_D, 'ChevronLeft');
export const ChevronRight = createPixelIcon(CHEVRON_RIGHT_D, 'ChevronRight');

/*
 * ChevronsLeft/Right — pixelarticons has no double-chevron pair, so these
 * render the single chevron twice, offset +/-4 units (two grid steps, so
 * both copies stay on the same pixel lattice as the source glyph).
 */
export function ChevronsLeft({ size = 24, className, ...rest }: PixelIconProps) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="currentColor" aria-hidden="true" className={className} {...rest}>
      <path d={CHEVRON_LEFT_D} transform="translate(-4,0)" />
      <path d={CHEVRON_LEFT_D} transform="translate(4,0)" />
    </svg>
  );
}
ChevronsLeft.displayName = 'ChevronsLeft';

export function ChevronsRight({ size = 24, className, ...rest }: PixelIconProps) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="currentColor" aria-hidden="true" className={className} {...rest}>
      <path d={CHEVRON_RIGHT_D} transform="translate(-4,0)" />
      <path d={CHEVRON_RIGHT_D} transform="translate(4,0)" />
    </svg>
  );
}
ChevronsRight.displayName = 'ChevronsRight';

export const Check = createPixelIcon(
  'M10 18H8v-2h2v2Zm-2-2H6v-2h2v2Zm4-2v2h-2v-2h2Zm-6 0H4v-2h2v2Zm8 0h-2v-2h2v2Zm2-2h-2v-2h2v2Zm2-2h-2V8h2v2Zm2-2h-2V6h2v2Z',
  'Check'
);

export const Clock = createPixelIcon(
  'M6 2h12v2H6zM2 6h2v12H2zm18 0h2v12h-2zm-2-2h2v2h-2zM4 4h2v2H4zm2 18h12v-2H6zm12-2h2v-2h-2zM4 20h2v-2H4zm7-14h2v7h-2zm2 7h2v2h-2zm2 2h2v2h-2z',
  'Clock'
);

export const DollarSign = createPixelIcon(
  'M17 18h-4v4h-2v-4H7v-2h10v2Zm2-2h-2v-3h2v3Zm-2-3H7v-2h10v2ZM7 11H5V8h2v3Zm6-5h4v2H7V6h4V2h2v4Z',
  'DollarSign'
);

export const Info = createPixelIcon(
  'M18 22H6V20H18V22ZM6 20H4V18H6V20ZM20 20H18V18H20V20ZM4 18H2V6H4V18ZM22 18H20V6H22V18ZM13 17H11V11H13V17ZM13 9H11V7H13V9ZM6 6H4V4H6V6ZM20 6H18V4H20V6ZM18 4H6V2H18V4Z',
  'Info'
);

export const LayoutDashboard = createPixelIcon(
  'M20 20H4v-2h4v-8H4v8H2V6h2v2h16V6h2v12h-2v-8H10v8h10v2Zm0-14H4V4h16v2Z',
  'LayoutDashboard'
);

export const Menu = createPixelIcon('M20 18H4v-2h16v2Zm0-5H4v-2h16v2Zm0-5H4V6h16v2Z', 'Menu');

/*
 * PanelLeftOpen/Close — the sidebar-toggle icons. Reuses pixelarticons'
 * "layout" frame (an outer window with a left column divider, i.e. exactly
 * a sidebar-plus-content glyph) and adds a small solid triangle inside the
 * left column for direction. The triangle is a plain shape rather than
 * grid-stepped blocks on purpose — at this size a blocky arrow reads as
 * noise, and it's a minor accent next to the frame, not the focal shape.
 */
const PANEL_FRAME_D = 'M20 20H4v-2h4v-8H4v8H2V6h2v2h16V6h2v12h-2v-8H10v8h10v2Zm0-14H4V4h16v2Z';

export function PanelLeftClose({ size = 24, className, ...rest }: PixelIconProps) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="currentColor" aria-hidden="true" className={className} {...rest}>
      <path d={PANEL_FRAME_D} />
      <polygon points="7,9 4,12 7,15" />
    </svg>
  );
}
PanelLeftClose.displayName = 'PanelLeftClose';

export function PanelLeftOpen({ size = 24, className, ...rest }: PixelIconProps) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="currentColor" aria-hidden="true" className={className} {...rest}>
      <path d={PANEL_FRAME_D} />
      <polygon points="4,9 7,12 4,15" />
    </svg>
  );
}
PanelLeftOpen.displayName = 'PanelLeftOpen';

/** Sidebar brand icon — pixelarticons' road-sign glyph, a more literal fit for "RouteJudge" than a generic map pin. */
export const Route = createPixelIcon(
  [
    'M2 10h2v2H2zm0 4h2v-2H2zm20-4h-2v2h2zm0 4h-2v-2h2zM4 8h2v2H4zm0 8h2v-2H4zm16-8h-2v2h2zm0 8h-2v-2h2zM6 6h2v2H6zm0 12h2v-2H6zM18 6h-2v2h2zm0 12h-2v-2h2zM8 4h2v2H8zm0 16h2v-2H8zm8-16h-2v2h2zm0 16h-2v-2h2zM10 2h2v2h-2zm0 20h2v-2h-2zm4-20h-2v2h2zm0 20h-2v-2h2zm2-11h2v2h-2zm-2-2h2v6h-2zm-2-2h2v10h-2zm-4 4h2v4H8z',
    'M10 11h3v2h-3z',
  ],
  'Route'
);

export const Send = createPixelIcon(
  'M4 19h4v2H2v-8h2v6Zm8 0H8v-2h4v2Zm4-2h-4v-2h4v2Zm4-2h-4v-2h4v2Zm-10-2H4v-2h6v2Zm12 0h-2v-2h2v2ZM8 5H4v6H2V3h6v2Zm12 6h-4V9h4v2Zm-4-2h-4V7h4v2Zm-4-2H8V5h4v2Z',
  'Send'
);

export const Settings = createPixelIcon(
  'M4 20h3v-2h4v4h2v-4h4v2h-2v4H9v-4H7v2H2v-5h2v3Zm18 2h-5v-2h3v-3h2v5ZM6 11H2v2h4v4H4v-2H0V9h4V7h2v4Zm14-2h4v6h-4v2h-2v-4h4v-2h-4V7h2v2Zm-6 7h-4v-2h4v2Zm-4-2H8v-4h2v4Zm6 0h-2v-4h2v4Zm-2-4h-4V8h4v2ZM7 4H4v3H2V2h5v2Zm8 0h2V2h5v5h-2V4h-3v2h-4V2h-2v4H7V4h2V0h6v4Z',
  'Settings'
);

export const SkipForward = createPixelIcon(
  'M2 11h2v6H2zm2 6h2v2H4zm2-2h4v2H6zm0-8h4v2H6zm4 8h2v6h-2zm0-12h2v6h-2zm2 16h2v2h-2zm2-2h2v2h-2zm2-2h2v2h-2zm2-2h2v2h-2zm2-2h2v2h-2zm-2-2h2v2h-2zm-2-2h2v2h-2zm-2-2h2v2h-2zm-2-2h2v2h-2zM4 9h2v2H4z',
  'SkipForward'
);

export const Sparkles = createPixelIcon(
  [
    'M11 1h2v4h-2zm0 22h2v-4h-2zM9 5h2v4H9zm0 14h2v-4H9zm4-14h2v4h-2zm0 14h2v-4h-2zM5 9h4v2H5zm14 0h-4v2h4zM1 11h4v2H1zm22 0h-4v2h4zM5 13h4v2H5zm14 0h-4v2h4zm0-12h2v6h-2z',
    'M17 3h6v2h-6zM3 17h2v2H3zm-2 2h2v2H1zm2 2h2v2H3zm2-2h2v2H5z',
  ],
  'Sparkles'
);

const STAR_D =
  'M5 20H8V22H3V16H5V20ZM21 22H16V20H19V16H21V22ZM10 20H8V18H10V20ZM16 20H14V18H16V20ZM14 18H10V16H14V18ZM7 16H5V13H7V16ZM19 16H17V13H19V16ZM5 13H3V11H5V13ZM21 13H19V11H21V13ZM9 9H3V11H1V7H9V9ZM23 11H21V9H15V7H23V11ZM11 7H9V3H11V7ZM15 7H13V3H15V7ZM13 3H11V1H13V3Z';

export const Star = createPixelIcon(STAR_D, 'Star');

/** Half-filled star — the full star glyph clipped to its left half; the right half is simply blank, which reads correctly since it's always rendered between a full and an empty star, never stacked on one. */
export function StarHalf({ size = 24, className, ...rest }: PixelIconProps) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="currentColor" aria-hidden="true" className={className} {...rest}>
      <clipPath id="pixel-star-half-clip">
        <rect x="0" y="0" width="12" height="24" />
      </clipPath>
      <path d={STAR_D} clipPath="url(#pixel-star-half-clip)" />
    </svg>
  );
}
StarHalf.displayName = 'StarHalf';

export const ThumbsDown = createPixelIcon(
  'M2 12h2V4H2zm2-8h14V2H4zm14 4h2V4h-2zm2 4h2V8h-2zm-6 2h6v-2h-6zm0 2h2v-2h-2zm2 4h2v-4h-2zm-2 2h2v-2h-2zm-2-2h2v-2h-2zm-2-2h2v-2h-2zm-2-2h2v-2H8zm-4-2h4v-2H4zm2-2h2V4H6z',
  'ThumbsDown'
);

export const ThumbsUp = createPixelIcon(
  'M2 12h2v8H2zm2 8h14v2H4zm14-4h2v4h-2zm2-4h2v4h-2zm-6-2h6v2h-6zm0-2h2v2h-2zm2-4h2v4h-2zm-2-2h2v2h-2zm-2 2h2v2h-2zm-2 2h2v2h-2zM8 8h2v2H8zm-4 2h4v2H4zm2 2h2v8H6z',
  'ThumbsUp'
);

export const Trophy = createPixelIcon(
  'M16 17H13V19H15V21H9V19H11V17H8V15H16V17ZM18 5H22V11H20V7H18V11H20V13H18V15H16V5H8V15H6V13H4V11H6V7H4V11H2V5H6V3H18V5Z',
  'Trophy'
);

export const X = createPixelIcon(
  'M6 20H4v-2h2v2Zm14-2h2v2h-6v-2h2v-2h2v2ZM8 18H6v-2h2v2Zm8 0h-2v-2h2v2Zm-6-2H8v-2h2v2Zm4 0h-2v-2h2v2Zm4 0h-2v-2h2v2Zm-6-2h-2v-2h2v2Zm4 0h-2v-2h2v2Zm-6-2H8v-2h2v2Zm4 0h-2v-2h2v2Zm-6-2H6V8h2v2Zm4 0h-2V8h2v2Zm4 0h-2V8h2v2ZM8 6H6v2H4V6H2V4h6v2Zm2 2H8V6h2v2Zm8 0h-2V6h2v2Zm2-2h-2V4h2v2Z',
  'X'
);

export type PixelIcon = typeof ArrowDown;
