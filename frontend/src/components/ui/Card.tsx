import type { HTMLAttributes, ReactNode } from 'react';
import { cn } from '../../utils/cn';
import { composeHandlers } from '../../utils/dom';
import { useInteractiveScale } from '../../hooks/useInteractiveScale';

export interface CardProps extends HTMLAttributes<HTMLDivElement> {
  children: ReactNode;
  className?: string;
  withShadow?: boolean;
  /** Enables a subtle hover lift — use for clickable/selectable cards, not static content blocks. */
  interactive?: boolean;
}

export function Card({
  children,
  className,
  withShadow = true,
  interactive = false,
  onMouseEnter,
  onMouseLeave,
  ...rest
}: CardProps) {
  const motion = useInteractiveScale<HTMLDivElement>({ hoverScale: 1, hoverY: -3, disabled: !interactive });

  return (
    <div
      ref={motion.ref}
      onMouseEnter={composeHandlers(motion.onMouseEnter, onMouseEnter)}
      onMouseLeave={composeHandlers(motion.onMouseLeave, onMouseLeave)}
      className={cn(
        'rounded-surface border-2 border-card-border bg-card-bg p-card',
        withShadow && 'shadow-pixel-sm',
        interactive && 'cursor-pointer hover:shadow-pixel',
        className
      )}
      {...rest}
    >
      {children}
    </div>
  );
}

export function CardHeader({ children, className, ...rest }: HTMLAttributes<HTMLDivElement>) {
  return (
    <div className={cn('mb-4 flex items-center justify-between', className)} {...rest}>
      {children}
    </div>
  );
}

export function CardTitle({ children, className, ...rest }: HTMLAttributes<HTMLHeadingElement>) {
  return (
    <h3 className={cn('text-heading-sm font-semibold text-card-title-text', className)} {...rest}>
      {children}
    </h3>
  );
}
