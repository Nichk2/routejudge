import type { ReactNode } from 'react';
import { cn } from '../../utils/cn';

export type BadgeVariant = 'easy' | 'medium' | 'hard';
export type BadgeSize = 'sm' | 'md' | 'lg';

export interface BadgeProps {
  variant: BadgeVariant;
  size?: BadgeSize;
  children: ReactNode;
  className?: string;
}

const VARIANT_STYLES: Record<BadgeVariant, string> = {
  easy: 'bg-badge-easy-bg text-badge-easy-text border-badge-easy-border',
  medium: 'bg-badge-medium-bg text-badge-medium-text border-badge-medium-border',
  hard: 'bg-badge-hard-bg text-badge-hard-text border-badge-hard-border',
};

const SIZE_STYLES: Record<BadgeSize, string> = {
  sm: 'text-caption px-2 py-0.5 gap-1',
  md: 'text-body px-2.5 py-1 gap-tight',
  lg: 'text-body-lg px-3 py-1.5 gap-2',
};

export function Badge({ variant, size = 'md', children, className }: BadgeProps) {
  return (
    <span
      className={cn(
        'inline-flex items-center rounded-full border font-medium leading-none',
        VARIANT_STYLES[variant],
        SIZE_STYLES[size],
        className
      )}
    >
      {children}
    </span>
  );
}
