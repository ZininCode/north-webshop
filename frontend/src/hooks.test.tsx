import { act, renderHook, waitFor } from '@testing-library/react';
import { describe, expect, test } from 'vitest';
import { useLoad } from './hooks';

/** A request the test answers by hand. */
function pending<T>() {
  let resolve!: (value: T) => void;
  let reject!: (error: unknown) => void;
  let signal!: AbortSignal;
  const load = (value: AbortSignal) => {
    signal = value;
    return new Promise<T>((done, fail) => {
      resolve = done;
      reject = fail;
    });
  };
  return {
    load,
    resolve: (value: T) => resolve(value),
    reject: (error: unknown) => reject(error),
    signal: () => signal,
  };
}

describe('useLoad', () => {
  test('reports loading, then the data', async () => {
    const request = pending<string>();
    const { result } = renderHook(() => useLoad(request.load));
    expect(result.current).toMatchObject({ loading: true, data: undefined, error: undefined });
    await act(async () => request.resolve('mug'));
    expect(result.current).toMatchObject({ loading: false, data: 'mug', error: undefined });
  });

  test('reload recovers after a failure', async () => {
    let attempt = 0;
    const load = async () => {
      attempt++;
      if (attempt === 1) throw new Error('unavailable');
      return 'mug';
    };
    const { result } = renderHook(() => useLoad(load));
    await waitFor(() => expect(result.current.error).toBeInstanceOf(Error));
    act(() => result.current.reload());
    await waitFor(() => expect(result.current.data).toBe('mug'));
    expect(result.current.error).toBeUndefined();
  });

  test('a late answer to an older request cannot replace a newer one, even if it ignores the abort', async () => {
    const first = pending<string>();
    const second = pending<string>();
    const { result, rerender } = renderHook(({ load }) => useLoad(load), {
      initialProps: { load: first.load },
    });
    rerender({ load: second.load });
    expect(first.signal().aborted).toBe(true);
    await act(async () => second.resolve('new'));
    await act(async () => first.resolve('old'));
    expect(result.current.data).toBe('new');
  });

  test('an answer after the page closed changes nothing', async () => {
    const request = pending<string>();
    const { result, unmount } = renderHook(() => useLoad(request.load));
    unmount();
    expect(request.signal().aborted).toBe(true);
    await act(async () => request.resolve('late'));
    expect(result.current.data).toBeUndefined();
  });
});
