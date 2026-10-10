import { useEffect, useId, useRef, useState } from 'react';
import { Check, ChevronDown } from './icons';
import { cn } from '../../utils/cn';

export interface SelectOption {
  value: string;
  label: string;
}

export interface SelectProps {
  label?: string;
  options: SelectOption[];
  value: string;
  onChange: (value: string) => void;
  id?: string;
  disabled?: boolean;
  className?: string;
}

/*
 * A custom listbox instead of a native <select> — the native element's
 * open dropdown is rendered by the OS/browser chrome (see the macOS red
 * highlight in the bug report this replaced), which can't be styled to
 * match the rest of the app. This reimplements just enough of the ARIA
 * listbox pattern to stay accessible while staying inside our own pixel
 * theme (hard border, shadow-pixel, primary-colored selected row).
 */
export function Select({ label, options, value, onChange, id, disabled, className }: SelectProps) {
  const generatedId = useId();
  const selectId = id ?? generatedId;
  const [isOpen, setIsOpen] = useState(false);
  const [highlightedIndex, setHighlightedIndex] = useState(0);
  const containerRef = useRef<HTMLDivElement>(null);
  const triggerRef = useRef<HTMLButtonElement>(null);
  const optionRefs = useRef<Array<HTMLDivElement | null>>([]);

  const selectedIndex = options.findIndex((option) => option.value === value);
  const selectedOption = selectedIndex >= 0 ? options[selectedIndex] : undefined;

  const close = () => {
    setIsOpen(false);
    triggerRef.current?.focus();
  };

  useEffect(() => {
    if (!isOpen) return;
    setHighlightedIndex(selectedIndex >= 0 ? selectedIndex : 0);

    const handlePointerDown = (event: PointerEvent) => {
      if (!containerRef.current?.contains(event.target as Node)) setIsOpen(false);
    };
    document.addEventListener('pointerdown', handlePointerDown);
    return () => document.removeEventListener('pointerdown', handlePointerDown);
    // eslint-disable-next-line react-hooks/exhaustive-deps -- only re-sync the highlight when the panel opens, not on every value/selectedIndex change
  }, [isOpen]);

  useEffect(() => {
    if (isOpen) optionRefs.current[highlightedIndex]?.scrollIntoView({ block: 'nearest' });
  }, [isOpen, highlightedIndex]);

  const commitSelection = (index: number) => {
    const option = options[index];
    if (!option) return;
    onChange(option.value);
    close();
  };

  const handleTriggerKeyDown = (event: React.KeyboardEvent) => {
    if (disabled) return;
    if (!isOpen && (event.key === 'ArrowDown' || event.key === 'ArrowUp' || event.key === 'Enter' || event.key === ' ')) {
      event.preventDefault();
      setIsOpen(true);
      return;
    }
    if (!isOpen) return;

    switch (event.key) {
      case 'ArrowDown':
        event.preventDefault();
        setHighlightedIndex((i) => Math.min(i + 1, options.length - 1));
        break;
      case 'ArrowUp':
        event.preventDefault();
        setHighlightedIndex((i) => Math.max(i - 1, 0));
        break;
      case 'Enter':
      case ' ':
        event.preventDefault();
        commitSelection(highlightedIndex);
        break;
      case 'Escape':
        event.preventDefault();
        close();
        break;
      case 'Tab':
        setIsOpen(false);
        break;
    }
  };

  return (
    <div className="flex flex-col gap-1.5" ref={containerRef}>
      {label && (
        <label htmlFor={selectId} className="text-body font-medium text-neutral-700">
          {label}
        </label>
      )}
      <div className="relative">
        <button
          ref={triggerRef}
          type="button"
          id={selectId}
          disabled={disabled}
          role="combobox"
          aria-haspopup="listbox"
          aria-expanded={isOpen}
          aria-controls={`${selectId}-listbox`}
          onClick={() => !disabled && setIsOpen((open) => !open)}
          onKeyDown={handleTriggerKeyDown}
          className={cn(
            'w-full cursor-pointer rounded-control border border-neutral-300 bg-input-bg py-2 pl-3 pr-9 text-left text-body text-neutral-900',
            'transition-colors focus:outline-none focus:ring-2 focus:ring-primary-300 focus:border-primary-500',
            'disabled:cursor-not-allowed disabled:bg-neutral-50 disabled:text-neutral-400',
            className
          )}
        >
          {selectedOption?.label}
        </button>
        <ChevronDown
          size={16}
          className={cn(
            'pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 text-neutral-400 transition-transform',
            isOpen && 'rotate-180'
          )}
        />

        {isOpen && (
          <div
            id={`${selectId}-listbox`}
            role="listbox"
            aria-labelledby={label ? selectId : undefined}
            tabIndex={-1}
            className="absolute left-0 top-full z-20 mt-1 max-h-64 w-full overflow-y-auto rounded-surface border-2 border-neutral-900 bg-card-bg py-1 shadow-pixel"
          >
            {options.map((option, index) => {
              const isSelected = option.value === value;
              const isHighlighted = index === highlightedIndex;
              return (
                <div
                  key={option.value}
                  ref={(el) => {
                    optionRefs.current[index] = el;
                  }}
                  role="option"
                  aria-selected={isSelected}
                  onMouseEnter={() => setHighlightedIndex(index)}
                  onClick={() => commitSelection(index)}
                  className={cn(
                    'flex cursor-pointer items-center gap-2 px-3 py-2 text-body',
                    isSelected
                      ? 'bg-primary-600 text-white'
                      : cn('text-neutral-900', isHighlighted && 'bg-neutral-200')
                  )}
                >
                  <Check size={14} className={cn('shrink-0', !isSelected && 'invisible')} />
                  <span className="truncate">{option.label}</span>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}
