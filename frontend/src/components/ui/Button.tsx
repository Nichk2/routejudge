import { forwardRef } from 'react';
import type { ButtonHTMLAttributes, ReactNode } from 'react';
import { cn } from '../../utils/cn';
import { composeHandlers, mergeRefs } from '../../utils/dom';
import { useInteractiveScale } from '../../hooks/useInteractiveScale';
import { EASE } from '../../lib/motion';
import { Spinner } from './Spinner';
import type { SpinnerColor } from './Spinner';

export type ButtonVariant = 'primary' | 'secondary' | 'ghost' | 'success' | 'danger';
export type ButtonSize = 'sm' | 'md' | 'lg';

export interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: ButtonVariant;
  size?: ButtonSize;
  isLoading?: boolean;
  children: ReactNode;
}

/*
 * Pixel bevel: every non-ghost variant gets a drawn dark outline + a hard
 * offset shadow (shadow-pixel-sm) that disappears on press while the button
 * nudges toward the shadow's corner — the classic arcade "button sinks into
 * the panel" read. Ghost stays flat/borderless on purpose: it's the "not a
 * button" button (nav rows, inline actions) and a bevel there would compete
 * with real buttons for attention.
 */
const VARIANT_STYLES: Record<ButtonVariant, string> = {
  primary:
    'bg-button-primary-bg text-button-primary-text border-2 border-button-border shadow-pixel-sm hover:bg-button-primary-bg-hover active:bg-button-primary-bg-active active:shadow-none focus-visible:ring-button-primary-ring',
  secondary:
    'bg-button-secondary-bg text-button-secondary-text border-2 border-button-secondary-border shadow-pixel-sm hover:bg-button-secondary-bg-hover active:bg-button-secondary-bg-active active:shadow-none focus-visible:ring-button-secondary-ring',
  ghost:
    'bg-transparent text-button-ghost-text border-2 border-transparent hover:bg-button-ghost-bg-hover active:bg-button-ghost-bg-active focus-visible:ring-button-ghost-ring',
  success:
    'bg-button-success-bg text-button-success-text border-2 border-button-border shadow-pixel-sm hover:bg-button-success-bg-hover active:bg-button-success-bg-active active:shadow-none focus-visible:ring-button-success-ring',
  danger:
    'bg-button-danger-bg text-button-danger-text border-2 border-button-border shadow-pixel-sm hover:bg-button-danger-bg-hover active:bg-button-danger-bg-active active:shadow-none focus-visible:ring-button-danger-ring',
};

const SPINNER_COLOR: Record<ButtonVariant, SpinnerColor> = {
  primary: 'white',
  secondary: 'current',
  ghost: 'current',
  success: 'white',
  danger: 'white',
};

const SIZE_STYLES: Record<ButtonSize, string> = {
  sm: 'text-body px-3 py-1.5 gap-tight rounded-compact',
  md: 'text-body px-4 py-2 gap-2 rounded-control',
  lg: 'text-body-lg px-5 py-2.5 gap-2 rounded-control',
};

export const Button = forwardRef<HTMLButtonElement, ButtonProps>(
  (
    {
      variant = 'primary',
      size = 'md',
      isLoading = false,
      disabled,
      className,
      children,
      onMouseEnter,
      onMouseLeave,
      onMouseDown,
      onMouseUp,
      onTouchStart,
      onTouchEnd,
      ...rest
    },
    ref
  ) => {
    const isDisabled = disabled || isLoading;
    /*
     * No scale on press (pressScale: 1) — scaling a hard-edged, zero-radius
     * button softens/blurs its corners under sub-pixel rendering, which
     * fights the crisp pixel look. Instead the button nudges by pressX/Y,
     * matching shadow-pixel-sm's 2px offset, so the shadow "closes" as the
     * button visually sinks — see active:shadow-none in VARIANT_STYLES.
     */
    const motion = useInteractiveScale<HTMLButtonElement>({
      hoverScale: 1.02,
      pressScale: 1,
      pressX: 2,
      pressY: 2,
      ease: EASE.pixelStep,
      disabled: isDisabled,
    });

    return (
      <button
        ref={mergeRefs(ref, motion.ref)}
        disabled={isDisabled}
        aria-busy={isLoading}
        onMouseEnter={composeHandlers(motion.onMouseEnter, onMouseEnter)}
        onMouseLeave={composeHandlers(motion.onMouseLeave, onMouseLeave)}
        onMouseDown={composeHandlers(motion.onMouseDown, onMouseDown)}
        onMouseUp={composeHandlers(motion.onMouseUp, onMouseUp)}
        onTouchStart={composeHandlers(motion.onTouchStart, onTouchStart)}
        onTouchEnd={composeHandlers(motion.onTouchEnd, onTouchEnd)}
        className={cn(
          'inline-flex items-center justify-center font-medium transition-colors',
          'focus-visible:outline-none  focus-visible:ring-2 focus-visible:ring-offset-2',
          'disabled:opacity-50 disabled:cursor-not-allowed disabled:pointer-events-none cursor-pointer',
          VARIANT_STYLES[variant],
          SIZE_STYLES[size],
          className
        )}
        {...rest}
      >
        {isLoading && <Spinner size={size === 'lg' ? 'md' : 'sm'} color={SPINNER_COLOR[variant]} />}
        {children}
      </button>
    );
  }
);

Button.displayName = 'Button';
