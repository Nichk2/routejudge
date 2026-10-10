import type { HTMLAttributes, Ref } from 'react';
import { cn } from '../../utils/cn';
import { composeHandlers } from '../../utils/dom';
import { useInteractiveScale } from '../../hooks/useInteractiveScale';
import { useNavigate } from 'react-router-dom';

export type AvatarSize = 'sm' | 'md' | 'lg';

export interface AvatarProps extends HTMLAttributes<HTMLDivElement> {
  name: string;
  size?: AvatarSize;
  src?: string;
}

const SIZE_STYLES: Record<AvatarSize, string> = {
  sm: 'h-8 w-8 text-caption',
  md: 'h-10 w-10 text-body',
  lg: 'h-12 w-12 text-body-lg',
};

const getInitials = (name: string): string => {
  const parts = name.trim().split(/\s+/).filter(Boolean);
  if (parts.length === 0) return '?';
  if (parts.length === 1) return parts[0]!.slice(0, 2).toUpperCase();
  return `${parts[0]![0]}${parts[parts.length - 1]![0]}`.toUpperCase();
};

export function Avatar({ name, size = 'md', src, className, onClick, onMouseEnter, onMouseLeave, ...rest }: AvatarProps) {
  const navigate = useNavigate();
  const motion = useInteractiveScale<HTMLElement>({ hoverScale: 1.08 });
  const motionHandlers = {
    onMouseEnter: composeHandlers(motion.onMouseEnter, onMouseEnter),
    onMouseLeave: composeHandlers(motion.onMouseLeave, onMouseLeave),
  };

  // Compose the click handler so both navigation and any external onClick fire
  const handleClick = (e: React.MouseEvent<HTMLDivElement | HTMLImageElement>) => {
    if (onClick) onClick(e);
    // Only navigate if not defaultPrevented
    if (!e.defaultPrevented) {
      navigate('/settings');
    }
  };

  if (src) {
    return (
      <img
        ref={motion.ref as Ref<HTMLImageElement>}
        src={src}
        alt={name}
        className={cn('rounded-full object-cover cursor-pointer', SIZE_STYLES[size], className)}
        onClick={handleClick}
        {...motionHandlers}
      />
    );
  }

  return (
    <div
      ref={motion.ref as Ref<HTMLDivElement>}
      role="img"
      aria-label={name}
      tabIndex={0}
      className={cn(
        'flex select-none items-center justify-center rounded-full bg-avatar-bg font-semibold text-avatar-text cursor-pointer',
        SIZE_STYLES[size],
        className
      )}
      onClick={handleClick}
      {...motionHandlers}
      {...rest}
    >
      {getInitials(name)}
    </div>
  );
}
