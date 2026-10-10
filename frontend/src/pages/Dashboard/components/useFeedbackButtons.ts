import { useState } from 'react';
import { useAppStore } from '@/store/useAppStore';

export type FeedbackChoice = 'yes' | 'no' | 'skip';

/** 1–5 scale expected by the backend — Yes/No map to the extremes rather than exposing a star rating in this flow. */
const POSITIVE_RATING = 5;
const NEGATIVE_RATING = 1;

export function useFeedbackButtons() {
  const lastQueryId = useAppStore((s) => s.lastQueryId);
  const rateLastQuery = useAppStore((s) => s.rateLastQuery);

  const [choice, setChoice] = useState<FeedbackChoice | null>(null);
  const [comment, setComment] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isDone, setIsDone] = useState(false);

  const isLocked = isSubmitting || isDone;

  const submit = async (rating: number, withComment?: string) => {
    setIsSubmitting(true);
    await rateLastQuery(rating, withComment);
    setIsSubmitting(false);
    setIsDone(true);
  };

  const handleYes = () => {
    setChoice('yes');
    void submit(POSITIVE_RATING);
  };

  const handleNo = () => setChoice('no');
  const handleSkip = () => setChoice('skip');

  const handleSendNegative = () => {
    void submit(NEGATIVE_RATING, comment.trim() || undefined);
  };

  return {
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
  };
}
