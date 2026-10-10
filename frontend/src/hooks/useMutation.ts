import { useCallback, useEffect, useRef, useState } from 'react';
import i18n from 'i18next';
import { ApiError } from '../api/client';

export interface UseMutationOptions<TData, TVariables> {
  onSuccess?: (data: TData, variables: TVariables) => void;
  onError?: (error: string, variables: TVariables) => void;
  /** Auto-resets `isSuccess`/`data` back to idle this many ms after success. 0 disables auto-reset. */
  resetDelay?: number;
}

export interface UseMutationResult<TData, TVariables> {
  mutate: (variables: TVariables) => Promise<TData | undefined>;
  data: TData | null;
  error: string | null;
  isLoading: boolean;
  isSuccess: boolean;
  reset: () => void;
}

const messageFor = (err: unknown): string => (err instanceof ApiError ? err.message : i18n.t('messages.unknownError'));

/** Generic write-operation hook (POST/PUT/DELETE-style calls) with loading/success/error state. */
export function useMutation<TData, TVariables = void>(
  mutationFn: (variables: TVariables) => Promise<TData>,
  { onSuccess, onError, resetDelay = 2000 }: UseMutationOptions<TData, TVariables> = {}
): UseMutationResult<TData, TVariables> {
  const [data, setData] = useState<TData | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [isSuccess, setIsSuccess] = useState(false);

  const mutationFnRef = useRef(mutationFn);
  mutationFnRef.current = mutationFn;
  const resetTimer = useRef<ReturnType<typeof setTimeout> | null>(null);

  const clearResetTimer = () => {
    if (resetTimer.current) {
      clearTimeout(resetTimer.current);
      resetTimer.current = null;
    }
  };

  const reset = useCallback(() => {
    clearResetTimer();
    setData(null);
    setError(null);
    setIsLoading(false);
    setIsSuccess(false);
  }, []);

  const mutate = useCallback(
    async (variables: TVariables) => {
      clearResetTimer();
      setIsLoading(true);
      setError(null);
      setIsSuccess(false);
      try {
        const result = await mutationFnRef.current(variables);
        setData(result);
        setIsSuccess(true);
        onSuccess?.(result, variables);
        if (resetDelay > 0) {
          resetTimer.current = setTimeout(() => {
            setIsSuccess(false);
            setData(null);
          }, resetDelay);
        }
        return result;
      } catch (err) {
        const message = messageFor(err);
        setError(message);
        onError?.(message, variables);
        return undefined;
      } finally {
        setIsLoading(false);
      }
    },
    [onSuccess, onError, resetDelay]
  );

  useEffect(() => clearResetTimer, []);

  return { mutate, data, error, isLoading, isSuccess, reset };
}
