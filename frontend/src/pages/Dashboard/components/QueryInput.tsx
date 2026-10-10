import type { KeyboardEvent } from 'react';
import { Send } from '@/components/ui/icons';
import { useTranslation } from 'react-i18next';
import { Button, Card, Textarea } from '@/components/ui';
import { cn } from '@/utils/cn';

export interface QueryInputProps {
  value: string;
  onChange: (value: string) => void;
  onSubmit: () => void;
  isLoading: boolean;
}

const SUGGESTION_KEYS = ['capital', 'python', 'physics'] as const;

export function QueryInput({ value, onChange, onSubmit, isLoading }: QueryInputProps) {
  const { t } = useTranslation();
  const canSubmit = value.trim().length > 0 && !isLoading;

  const handleKeyDown = (event: KeyboardEvent<HTMLTextAreaElement>) => {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault();
      if (canSubmit) onSubmit();
    }
  };

  return (
    <Card>
      <Textarea
        autoResize
        rows={2}
        value={value}
        onChange={onChange}
        onKeyDown={handleKeyDown}
        disabled={isLoading}
        placeholder={t('dashboard.input.placeholder')}
      />

      <div className="mt-3 flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap gap-2">
          {SUGGESTION_KEYS.map((key) => {
            const suggestion = t(`dashboard.suggestions.${key}`);
            return (
              <button
                key={key}
                type="button"
                disabled={isLoading}
                onClick={() => onChange(suggestion)}
                className={cn(
                  'border border-neutral-200 bg-neutral-50 px-3 py-1.5 text-caption text-neutral-600',
                  'cursor-pointer transition-colors hover:bg-neutral-100 hover:text-neutral-900',
                  'disabled:cursor-not-allowed disabled:opacity-50'
                )}
              >
                {suggestion}
              </button>
            );
          })}
        </div>

        <Button
          type="button"
          isLoading={isLoading}
          disabled={!canSubmit}
          onClick={onSubmit}
          aria-label={t('dashboard.input.send')}
        >
          <Send size={16} />
          {t('dashboard.input.send')}
        </Button>
      </div>
    </Card>
  );
}
