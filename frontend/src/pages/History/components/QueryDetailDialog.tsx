import { useEffect, useRef, useState } from 'react';
import type { ReactNode } from 'react';
import { useTranslation } from 'react-i18next';
import gsap from 'gsap';
import { useGSAP } from '@gsap/react';
import { Badge, Button, Card, StarRating } from '@/components/ui';
import type { BadgeVariant } from '@/components/ui';
import { Check, X } from '@/components/ui/icons';
import { DURATION, EASE, prefersReducedMotion } from '@/lib/motion';
import { formatDate, formatDifficulty, formatLatency, formatModelName } from '@/utils/formatters';
import type { HistoryItem } from '@/types';

const COPIED_RESET_MS = 2000;

export interface QueryDetailDialogProps {
  item: HistoryItem | null;
  onClose: () => void;
  formatCost: (value: number) => string;
}

function DetailField({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div className="flex flex-col gap-1">
      <dt className="text-caption text-dialog-label-text">{label}</dt>
      <dd className="text-body text-dialog-value-text">{children}</dd>
    </div>
  );
}

export function QueryDetailDialog({ item, onClose, formatCost }: QueryDetailDialogProps) {
  const { t } = useTranslation();
  const dialogRef = useRef<HTMLDialogElement>(null);
  const panelRef = useRef<HTMLDivElement>(null);
  const promptRef = useRef<HTMLParagraphElement>(null);
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) return;
    if (item && !dialog.open) dialog.showModal();
    if (!item && dialog.open) dialog.close();
  }, [item]);

  useEffect(() => {
    if (!copied) return;
    const timeout = window.setTimeout(() => setCopied(false), COPIED_RESET_MS);
    return () => window.clearTimeout(timeout);
  }, [copied]);

  useGSAP(
    () => {
      if (!item || !panelRef.current || prefersReducedMotion()) return;
      gsap.fromTo(
        panelRef.current,
        { opacity: 0, y: 12 },
        { opacity: 1, y: 0, duration: DURATION.base, ease: EASE.enter, overwrite: 'auto' }
      );
    },
    { dependencies: [item?.id] }
  );

  const handleCopy = async () => {
    if (!item) return;
    try {
      await navigator.clipboard.writeText(item.query);
      setCopied(true);
    } catch {
      // Clipboard API can be blocked (insecure origin, permissions) — select the text so a manual copy is one keystroke away.
      const selection = window.getSelection();
      if (promptRef.current && selection) selection.selectAllChildren(promptRef.current);
    }
  };

  return (
    <dialog
      ref={dialogRef}
      aria-labelledby="query-detail-title"
      onClose={() => {
        setCopied(false);
        onClose();
      }}
      // A click landing on the <dialog> itself (not its content) is a click on the backdrop.
      onClick={(event) => {
        if (event.target === dialogRef.current) dialogRef.current.close();
      }}
      className="m-auto w-[calc(100%-2rem)] max-w-2xl bg-transparent p-0 backdrop:bg-dialog-backdrop/70"
    >
      {item && (
        <div ref={panelRef}>
          <Card className="flex flex-col gap-section">
            <div className="flex items-start justify-between gap-4">
              <div className="flex flex-col gap-2">
                <h2 id="query-detail-title" className="font-display text-heading-sm text-card-title-text">
                  {t('history.detail.title', { id: item.id })}
                </h2>
                <div className="flex flex-wrap items-center gap-tight">
                  <Badge variant={item.difficulty.toLowerCase() as BadgeVariant} size="sm">
                    {formatDifficulty(item.difficulty, t)}
                  </Badge>
                  <span className="text-caption text-dialog-label-text">{formatDate(item.timestamp)}</span>
                </div>
              </div>
              <Button variant="ghost" size="sm" onClick={() => dialogRef.current?.close()} aria-label={t('history.detail.close')}>
                <X size={16} />
              </Button>
            </div>

            <div className="flex flex-col gap-2">
              <div className="flex items-center justify-between gap-4">
                <span className="text-caption text-dialog-label-text">{t('history.detail.prompt')}</span>
                <Button variant="secondary" size="sm" onClick={() => void handleCopy()}>
                  {copied ? (
                    <>
                      <Check size={14} className="text-dialog-copied-text" />
                      {t('history.detail.copied')}
                    </>
                  ) : (
                    t('history.detail.copy')
                  )}
                </Button>
              </div>
              <p
                ref={promptRef}
                className="max-h-72 overflow-auto whitespace-pre-wrap break-words rounded-surface border border-dialog-prompt-border bg-dialog-prompt-bg p-4 text-body-lg text-dialog-prompt-text">
                {item.query}
              </p>
            </div>

            <dl className="grid grid-cols-2 gap-4 sm:grid-cols-4">
              <DetailField label={t('history.columns.model')}>{formatModelName(item.model_used)}</DetailField>
              <DetailField label={t('history.columns.cost')}>{formatCost(item.estimated_cost)}</DetailField>
              <DetailField label={t('history.detail.latency')}>{formatLatency(item.latency_ms)}</DetailField>
              <DetailField label={t('history.detail.rating')}>
                {item.user_rating === null ? (
                  <span className="text-dialog-muted-text">{t('history.detail.noRating')}</span>
                ) : (
                  <StarRating value={item.user_rating} />
                )}
              </DetailField>
            </dl>
          </Card>
        </div>
      )}
    </dialog>
  );
}
