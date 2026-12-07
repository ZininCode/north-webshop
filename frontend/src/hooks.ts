import { useCallback, useEffect, useState } from 'react';
import { errorText } from './api/client';

interface LoadResult<T> {
  load: (signal: AbortSignal) => Promise<T>;
  attempt: number;
  data?: T;
  error?: unknown;
}

/**
 * Loads data for a page. Pass a function wrapped in useCallback: it runs again when it changes, and
 * reload() runs it again on request. An older request is cancelled, and its late answer is ignored.
 */
export function useLoad<T>(load: (signal: AbortSignal) => Promise<T>) {
  const [attempt, setAttempt] = useState(0);
  const [result, setResult] = useState<LoadResult<T>>();

  useEffect(() => {
    const controller = new AbortController();
    load(controller.signal).then(
      (data) => {
        if (!controller.signal.aborted) setResult({ load, attempt, data });
      },
      (error: unknown) => {
        if (!controller.signal.aborted) setResult({ load, attempt, error });
      },
    );
    return () => controller.abort();
  }, [load, attempt]);

  const current = result?.load === load && result.attempt === attempt ? result : undefined;
  // While reloading the same request, keep showing the previous data instead of an empty page.
  const previousData = result?.load === load ? result.data : undefined;
  const reload = useCallback(() => setAttempt((value) => value + 1), []);
  return { loading: !current, data: current ? current.data : previousData, error: current?.error, reload };
}

/** Runs a button or form action, with a busy flag and the error message to show. */
export function useAction() {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  const run = useCallback(async (action: () => Promise<void>) => {
    setError('');
    setBusy(true);
    try {
      await action();
    } catch (failure) {
      setError(errorText(failure));
    } finally {
      setBusy(false);
    }
  }, []);
  const clearError = useCallback(() => setError(''), []);

  return { busy, error, run, clearError };
}
