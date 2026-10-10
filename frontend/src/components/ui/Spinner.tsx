import { cn } from '../../utils/cn';

export type SpinnerSize = 'sm' | 'md' | 'lg';
export type SpinnerColor = 'primary' | 'white' | 'current';

export interface SpinnerProps {
  size?: SpinnerSize;
  color?: SpinnerColor;
  className?: string;
  label?: string;
}

const SIZE_STYLES: Record<SpinnerSize, string> = {
  sm: 'h-4 w-4 border-2',
  md: 'h-6 w-6 border-2',
  lg: 'h-10 w-10 border-[3px]',
};

const COLOR_STYLES: Record<SpinnerColor, string> = {
  primary: 'border-spinner-primary border-t-transparent',
  white: 'border-white border-t-transparent',
  current: 'border-current border-t-transparent',
};

export function Spinner({ size = 'md', color = 'primary', className, label = 'Carregando...' }: SpinnerProps) {
  return (
    <span
      role="status"
      aria-label={label}
      className={cn('inline-block animate-spin rounded-full', SIZE_STYLES[size], COLOR_STYLES[color], className)}
    >
      <span className="sr-only">{label}</span>
    </span>
  );
}
