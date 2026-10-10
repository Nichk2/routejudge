import type { SVGProps } from 'react';

export interface PixelIconProps extends Omit<SVGProps<SVGSVGElement>, 'children'> {
  size?: number | string;
}

/**
 * Builds a 24x24 solid-fill pixel icon component from one or more path `d`
 * strings — the shape used by pixelarticons.com (MIT), values hand-copied
 * in rather than pulled in as a dependency so the bundle only ever carries
 * the ~25 icons this app actually uses, not the full 1000+ icon set.
 *
 * These are filled shapes, not strokes, so unlike lucide-react there's no
 * `strokeWidth` prop — fill comes from `currentColor` same as before.
 */
export function createPixelIcon(paths: string | string[], displayName: string) {
  const d = Array.isArray(paths) ? paths : [paths];

  function PixelIconComponent({ size = 24, className, ...rest }: PixelIconProps) {
    return (
      <svg
        width={size}
        height={size}
        viewBox="0 0 24 24"
        fill="currentColor"
        aria-hidden="true"
        className={className}
        {...rest}
      >
        {d.map((path, i) => (
          <path key={i} d={path} />
        ))}
      </svg>
    );
  }

  PixelIconComponent.displayName = displayName;
  return PixelIconComponent;
}

export type PixelIconComponent = ReturnType<typeof createPixelIcon>;
