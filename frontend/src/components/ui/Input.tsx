import { forwardRef, useId } from 'react';
import type { InputHTMLAttributes } from 'react';
import { cn } from '../../utils/cn';

export interface InputProps extends Omit<InputHTMLAttributes<HTMLInputElement>, 'onChange'> {
  label?: string;
  error?: string;
  onChange?: (value: string) => void;
}

export const Input = forwardRef<HTMLInputElement, InputProps>(
  ({ label, error, disabled, className, id, onChange, ...rest }, ref) => {
    const generatedId = useId();
    const inputId = id ?? generatedId;
    const errorId = error ? `${inputId}-error` : undefined;

    return (
      <div className="flex flex-col gap-1.5">
        {label && (
          <label htmlFor={inputId} className="text-body font-medium text-input-label-text">
            {label}
          </label>
        )}
        <input
          ref={ref}
          id={inputId}
          disabled={disabled}
          aria-invalid={Boolean(error)}
          aria-describedby={errorId}
          onChange={(event) => onChange?.(event.target.value)}
          className={cn(
            'rounded-control border-2 bg-input-bg px-3 py-2 text-body text-input-text placeholder:text-input-placeholder',
            'transition-colors focus:outline-none focus:ring-2 focus:ring-offset-1',
            'disabled:cursor-not-allowed disabled:bg-input-bg-disabled disabled:text-input-text-disabled',
            error
              ? 'border-input-border-error focus:border-input-border-error-focus focus:ring-input-ring-error'
              : 'border-input-border focus:border-input-border-focus focus:ring-input-ring-focus',
            className
          )}
          {...rest}
        />
        {error && (
          <p id={errorId} className="text-sm text-input-error-text">
            {error}
          </p>
        )}
      </div>
    );
  }
);

Input.displayName = 'Input';
