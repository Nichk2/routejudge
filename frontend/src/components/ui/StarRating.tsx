import { Star, StarHalf } from './icons';
import { cn } from '../../utils/cn';

export interface StarRatingProps {
  /** 0..max, half-steps rendered as a half-filled star. */
  value: number;
  max?: number;
  size?: number;
  className?: string;
}

export function StarRating({ value, max = 5, size = 14, className }: StarRatingProps) {
  const clamped = Math.max(0, Math.min(value, max));
  const rounded = Math.round(clamped * 2) / 2;
  const fullStars = Math.floor(rounded);
  const hasHalfStar = rounded % 1 !== 0;
  const emptyStars = max - fullStars - (hasHalfStar ? 1 : 0);

  return (
    <span
      role="img"
      aria-label={`${rounded} / ${max}`}
      className={cn('inline-flex items-center gap-0.5 text-warning-500', className)}
    >
      {Array.from({ length: fullStars }, (_, i) => (
        <Star key={`full-${i}`} size={size} />
      ))}
      {hasHalfStar && <StarHalf size={size} />}
      {Array.from({ length: emptyStars }, (_, i) => (
        <Star key={`empty-${i}`} size={size} className="text-neutral-300" />
      ))}
    </span>
  );
}
