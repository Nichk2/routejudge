import type { Ref, RefCallback } from 'react';

/** Combines multiple refs (e.g. a forwardRef ref + an internal animation ref) into one callback ref. */
export function mergeRefs<T>(...refs: Array<Ref<T> | undefined>): RefCallback<T> {
  return (node) => {
    for (const ref of refs) {
      if (!ref) continue;
      if (typeof ref === 'function') ref(node);
      else (ref as { current: T | null }).current = node;
    }
  };
}

/** Calls every provided handler in order — lets internal (e.g. GSAP) handlers coexist with a consumer's own. */
export function composeHandlers<E>(...handlers: Array<((event: E) => void) | undefined>) {
  return (event: E) => {
    for (const handler of handlers) handler?.(event);
  };
}
