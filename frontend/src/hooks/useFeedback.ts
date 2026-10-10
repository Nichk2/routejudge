import { useCallback } from 'react';
import { submitFeedback } from '../api/client';
import { useMutation } from './useMutation';
import type { UseMutationResult } from './useMutation';
import type { FeedbackRequest, FeedbackResponse } from '../types';

export interface SendFeedbackInput {
  queryId: number;
  rating: number;
  comment?: string;
}

export interface UseFeedbackResult extends Omit<UseMutationResult<FeedbackResponse, FeedbackRequest>, 'mutate'> {
  sendFeedback: (input: SendFeedbackInput) => Promise<FeedbackResponse | undefined>;
}

/** Ergonomic wrapper around useMutation for POST /feedback — pass camelCase, it maps to the API's snake_case body. */
export function useFeedback(): UseFeedbackResult {
  const { mutate, ...mutation } = useMutation<FeedbackResponse, FeedbackRequest>(submitFeedback);

  const sendFeedback = useCallback(
    ({ queryId, rating, comment }: SendFeedbackInput) => mutate({ query_id: queryId, rating, comment }),
    [mutate]
  );

  return { ...mutation, sendFeedback };
}
