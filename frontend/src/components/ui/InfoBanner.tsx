import { Info } from './icons';
import type { ReactNode } from 'react';
import { cn } from '../../utils/cn';

export interface InfoBannerProps {
  title?: string;
  children: ReactNode;
  className?: string;
}

export function InfoBanner({ title, children, className }: InfoBannerProps) {
  return (
    <div className={cn('flex gap-3 rounded-surface border border-info-border bg-info-bg p-card', className)}>
      <Info size={18} className="mt-0.5 shrink-0 text-info-icon" aria-hidden="true" />
      <div className="flex flex-col gap-1">
        {title && <p className="text-body font-semibold text-info-title">{title}</p>}
        <div className="text-body text-info-text">{children}</div>
      </div>
    </div>
  );
}
