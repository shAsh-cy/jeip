import { useState, useEffect } from "react";

/**
 * Debounces a rapidly-changing value.
 *
 * Returns a stable value that only updates after the caller stops
 * changing the input for `delay` milliseconds. Useful for deferring
 * API calls while the user is still typing.
 *
 * @typeParam T - The type of the value being debounced.
 * @param value - The raw, rapidly-changing input value.
 * @param delay - Milliseconds to wait after the last change before updating.
 * @returns The debounced value of type T.
 */
export function useDebounce<T>(value: T, delay: number): T {
  const [debouncedValue, setDebouncedValue] = useState<T>(value);

  useEffect(() => {
    const timer = setTimeout(() => {
      setDebouncedValue(value);
    }, delay);

    // Cleanup cancels the pending update if value or delay changes
    // before the timeout fires, preventing stale state.
    return () => {
      clearTimeout(timer);
    };
  }, [value, delay]);

  return debouncedValue;
}
