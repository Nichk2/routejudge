import { Trophy } from '@/components/ui/icons';

/* Pixel theme: the trophy glyph tinted per rank instead of an emoji medal — keeps rank #1-3 in the same flat-icon language as the rest of the UI. */
const MEDAL_ICON_CLASS: Record<number, string> = {
  1: 'text-leaderboard-gold-text',
  2: 'text-leaderboard-silver-text',
  3: 'text-leaderboard-bronze-text',
};

export function RankCell({ rank }: { rank: number }) {
  const medalClass = MEDAL_ICON_CLASS[rank];
  return (
    <span className="inline-flex items-center gap-1.5 font-semibold text-neutral-700">
      {medalClass && <Trophy size={16} className={medalClass} />}
      #{rank}
    </span>
  );
}
