import { forwardRef, useEffect, useId, useRef } from 'react';
import type { TextareaHTMLAttributes } from 'react';
import { cn } from '../../utils/cn';
import { mergeRefs } from '../../utils/dom';

export interface TextareaProps extends Omit<TextareaHTMLAttributes<HTMLTextAreaElement>, 'onChange'> {
  label?: string;
  error?: string;
  onChange?: (value: string) => void;
  /** Grows with content instead of scrolling internally — for chat-style inputs. */
  autoResize?: boolean;
}

export const Textarea = forwardRef<HTMLTextAreaElement, TextareaProps>(
  ({ label, error, disabled, className, id, onChange, autoResize = false, value, rows = 3, ...rest }, ref) => {
    const generatedId = useId();
    const textareaId = id ?? generatedId;
    const errorId = error ? `${textareaId}-error` : undefined;
    const innerRef = useRef<HTMLTextAreaElement>(null);

    useEffect(() => {
      if (!autoResize || !innerRef.current) return;
      innerRef.current.style.height = 'auto';
      innerRef.current.style.height = `${innerRef.current.scrollHeight}px`;
    }, [autoResize, value]);

    return (
      <div className="flex flex-col gap-1.5">
        {label && (
          <label htmlFor={textareaId} className="text-body font-medium text-input-label-text">
            {label}
          </label>
        )}
        <textarea
          ref={mergeRefs(ref, innerRef)}
          id={textareaId}
          value={value}
          disabled={disabled}
          rows={rows}
          aria-invalid={Boolean(error)}
          aria-describedby={errorId}
          onChange={(event) => onChange?.(event.target.value)}
          className={cn(
            'rounded-control border bg-input-bg px-3 py-2 text-body-lg text-input-text placeholder:text-input-placeholder',
            'resize-none transition-colors focus:outline-none focus:ring-2 focus:ring-offset-1',
            'disabled:cursor-not-allowed disabled:bg-input-bg-disabled disabled:text-input-text-disabled',
            error
              ? 'border-input-border-error focus:border-input-border-error-focus focus:ring-input-ring-error'
              : 'border-input-border focus:border-input-border-focus focus:ring-input-ring-focus',
            className
          )}
          {...rest}
        />
        {error && (
          <p id={errorId} className="text-body text-input-error-text">
            {error}
          </p>
        )}
      </div>
    );
  }
);

Textarea.displayName = 'Textarea';
