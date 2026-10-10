import { cn } from '../../utils/cn';

export interface SkeletonProps {
  className?: string;
  /** 'circle' for avatars/donuts, 'text' for a small rounded bar, 'rect' (default) for anything else. */
  variant?: 'text' | 'circle' | 'rect';
}

/**
 * The one loading placeholder in the app — every skeleton state (table rows,
 * stat tiles, charts) composes this instead of hand-rolling its own pulsing
 * div. Always paired with a layout that matches the real content's shape,
 * never a generic spinner, for anything above the Doherty threshold (~400ms).
 */
export function Skeleton({ className, variant = 'rect' }: SkeletonProps) {
  return (
    <div
      aria-hidden="true"
      className={cn(
        'animate-pulse bg-skeleton-bg',
        variant === 'circle' ? 'rounded-full' : 'rounded-compact',
        className
      )}
    />
  );
}
