import { useRef } from 'react';
import { Bot, Clock, DollarSign, Sparkles } from '@/components/ui/icons';
import { useTranslation } from 'react-i18next';
import gsap from 'gsap';
import { useGSAP } from '@gsap/react';
import { Badge, Card } from '@/components/ui';
import type { BadgeVariant } from '@/components/ui';
import { DURATION, EASE, prefersReducedMotion } from '@/lib/motion';
import { formatCurrency, formatDifficulty, formatLatency } from '@/utils/formatters';
import type { RouteResponse } from '@/types';

export interface ResultCardProps {
  result: RouteResponse;
}

export function ResultCard({ result }: ResultCardProps) {
  const { t } = useTranslation();
  const cardRef = useRef<HTMLDivElement>(null);

  useGSAP(
    () => {
      if (!cardRef.current || prefersReducedMotion()) return;
      gsap.fromTo(
        cardRef.current,
        { opacity: 0, y: 12 },
        { opacity: 1, y: 0, duration: DURATION.slow, ease: EASE.enter, overwrite: 'auto' }
      );
    },
    { dependencies: [result] }
  );

  return (
    <div ref={cardRef}>
      <Card>
        <div className="flex flex-wrap items-center gap-3">
          <Badge variant={result.difficulty.toLowerCase() as BadgeVariant}>
            {formatDifficulty(result.difficulty, t)}
          </Badge>

          <div className="flex items-center gap-1.5 text-body-lg font-semibold text-neutral-900">
            <Bot size={18} className="text-neutral-500" />
            {result.recommended_model}
          </div>

          {result.rag_used && (
            <div
              className="flex items-center gap-1 text-caption text-cyan-300"
              title={t('dashboard.result.ragUsed')}
            >
              <Sparkles size={14} />
              {t('dashboard.result.ragUsed')}
            </div>
          )}
        </div>


        <p className="mt-3 text-body text-neutral-600">{result.reasoning}</p>

        <div className="mt-4 flex flex-wrap gap-6 border-t border-card-border pt-4">
          <div className="flex items-center gap-2">
            <DollarSign size={16} className="text-neutral-400" />
            <div>
              <p className="text-caption text-neutral-500">{t('dashboard.result.cost')}</p>
              <p className="text-body font-semibold text-neutral-900">{formatCurrency(result.estimated_cost)}</p>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <Clock size={16} className="text-neutral-400" />
            <div>
              <p className="text-caption text-neutral-500">{t('dashboard.result.latency')}</p>
              <p className="text-body font-semibold text-neutral-900">
                {formatLatency(result.estimated_latency_ms)}
              </p>
            </div>
          </div>
        </div>
      </Card>
    </div>
  );
}
