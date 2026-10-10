import { useTranslation } from 'react-i18next';
import { SkipForward, ThumbsDown, ThumbsUp } from '@/components/ui/icons';
import { Button, Card, Textarea } from '@/components/ui';
import { useFeedbackButtons } from './useFeedbackButtons';

export function FeedbackButtons() {
  const { t } = useTranslation();
  const {
    lastQueryId,
    choice,
    comment,
    setComment,
    isSubmitting,
    isDone,
    isLocked,
    handleYes,
    handleNo,
    handleSkip,
    handleSendNegative,
  } = useFeedbackButtons();

  if (lastQueryId == null) return null;

  return (
    <Card>
      <p className="text-body font-medium text-neutral-700">{t('dashboard.feedback.question')}</p>

      <div className="mt-3 flex gap-2">
        <Button
          variant={choice === 'yes' ? 'success' : 'secondary'}
          size="sm"
          onClick={handleYes}
          disabled={isLocked}
        >
          <ThumbsUp size={16} />
          {t('dashboard.feedback.yes')}
        </Button>
        <Button
          variant={choice === 'no' ? 'danger' : 'secondary'}
          size="sm"
          onClick={handleNo}
          disabled={isLocked}
        >
          <ThumbsDown size={16} />
          {t('dashboard.feedback.no')}
        </Button>
        <Button
          variant={choice === 'skip' ? 'primary' : 'ghost'}
          size="sm"
          onClick={handleSkip}
          disabled={isLocked}
        >
          <SkipForward size={16} />
          {t('dashboard.feedback.skip')}
        </Button>
      </div>

      {choice === 'no' && !isDone && (
        <div className="mt-3 flex flex-col items-end gap-2">
          <Textarea
            className="w-full"
            rows={2}
            value={comment}
            onChange={setComment}
            placeholder={t('dashboard.feedback.commentPlaceholder')}
            disabled={isSubmitting}
          />
          <Button variant="secondary" size="sm" isLoading={isSubmitting} onClick={handleSendNegative}>
            {t('dashboard.feedback.send')}
          </Button>
        </div>
      )}

      {isDone && <p className="mt-3 text-caption text-success-700">{t('messages.feedbackSuccess')}</p>}
    </Card>
  );
}
