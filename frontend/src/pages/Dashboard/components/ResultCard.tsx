import { useRef } from 'react';
import { Bot, Clock, DollarSign, Route, Sparkles } from '@/components/ui/icons';
import { useTranslation } from 'react-i18next';
import gsap from 'gsap';
import { useGSAP } from '@gsap/react';
import { Badge, Card } from '@/components/ui';
import type { BadgeVariant } from '@/components/ui';
import { DURATION, EASE, prefersReducedMotion } from '@/lib/motion';
import { formatCurrency, formatDifficulty, formatLatency, formatModelName } from '@/utils/formatters';
import type { RouteResponse } from '@/types';

export interface ResultCardProps {
  result: RouteResponse;
}

const toPercent = (value: number): number => Math.round(value * 100);

export function ResultCard({ result }: ResultCardProps) {
  const { t } = useTranslation();
  const cardRef = useRef<HTMLDivElement>(null);
  const tier = formatDifficulty(result.difficulty, t);

  // The backend sends why it picked the model as a code; translate it here.
  // An unknown code (newer backend) falls back to the backend's English text
  // rather than showing a raw key.
  const reason = t(`dashboard.result.reason.${result.reason_code}`, {
    tier,
    count: result.rag_support ?? 0,
    confidence: toPercent(result.rag_confidence ?? 0),
    defaultValue: result.reasoning,
  });

  // 0 is the classifier's fallback value (label not readable from logprobs),
  // not a real "0% sure", so it gets its own wording.
  const confidence =
    result.confidence > 0
      ? t('dashboard.result.confidence', { value: toPercent(result.confidence) })
      : t('dashboard.result.confidenceUnknown');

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
            {tier}
          </Badge>

          <span className="text-caption text-neutral-500">{confidence}</span>

          <div className="flex items-center gap-1.5 text-body-lg font-semibold text-neutral-900">
            <Bot size={18} className="text-neutral-500" />
            {formatModelName(result.recommended_model)}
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

        <p className="mt-3 text-body text-neutral-600">{reason}</p>

        <div className="mt-4 flex flex-wrap gap-6 border-t border-card-border pt-4">
          <div className="flex items-center gap-2">
            <DollarSign size={16} className="text-neutral-400" />
            <div>
              <p className="text-caption text-neutral-500">{t('dashboard.result.cost')}</p>
              <p className="text-body font-semibold text-neutral-900">{formatCurrency(result.estimated_cost)}</p>
            </div>
          </div>
          {/* Two different clocks: the router's own time is measured on this
              request; the answer time is the recommended model's typical speed,
              measured offline, or "not measured" rather than a made-up number. */}
          <div className="flex items-center gap-2">
            <Route size={16} className="text-neutral-400" />
            <div>
              <p className="text-caption text-neutral-500">{t('dashboard.result.routerTime')}</p>
              <p className="text-body font-semibold text-neutral-900">
                {formatLatency(result.classifier_latency_ms)}
              </p>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <Clock size={16} className="text-neutral-400" />
            <div>
              <p className="text-caption text-neutral-500">{t('dashboard.result.answerTime')}</p>
              <p className="text-body font-semibold text-neutral-900">
                {result.estimated_latency_ms === null
                  ? t('dashboard.result.notMeasured')
                  : formatLatency(result.estimated_latency_ms)}
              </p>
            </div>
          </div>
        </div>
      </Card>
    </div>
  );
}
