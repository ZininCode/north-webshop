import { describe, expect, test } from 'vitest';
import { googleLoginUrl, startGoogleSignIn } from './google-sign-in';

// A synthetic browser window: no real Google account or popup is involved.
function fakeWindow(overrides: Record<string, unknown> = {}) {
  const timers = new Map<number, { run: () => unknown; delay: number }>();
  const calls: unknown[] = [];
  let lastTimer = 0;
  const popup = {
    focus: () => calls.push('focus'),
    close: () => calls.push('close'),
  };
  const host = {
    navigator: { userAgent: 'Desktop Chrome', vendor: 'Google Inc.' },
    matchMedia: () => ({ matches: false }),
    screenX: 20,
    screenY: 10,
    outerWidth: 1200,
    outerHeight: 900,
    location: { assign: (url: string) => calls.push(['assign', url]) },
    open: (...args: unknown[]) => {
      calls.push(['open', ...args]);
      return popup;
    },
    setTimeout: (run: () => unknown, delay: number) => {
      timers.set(++lastTimer, { run, delay });
      return lastTimer;
    },
    clearTimeout: (id: number) => timers.delete(id),
    ...overrides,
  } as unknown as Window;
  /** Runs the waiting timer with this delay, as if that much time had passed. */
  function wait(delay: number) {
    const [id, timer] = [...timers].find(([, timer]) => timer.delay === delay)!;
    timers.delete(id);
    return timer.run();
  }
  return { host, calls, timers, wait };
}

const settle = () => new Promise((resolve) => setTimeout(resolve));
const ignore = () => {};

describe('Google sign-in', () => {
  test('on desktop, opens the backend sign-in in a centred window and finishes when the session is signed in', async () => {
    const browser = fakeWindow();
    let signedIn = 0;
    startGoogleSignIn({
      host: browser.host,
      loadIdentity: async (signal) => {
        expect(signal.aborted).toBe(false);
        return { authenticated: true };
      },
      onSuccess: () => signedIn++,
      onError: (message) => expect.fail(message),
    });
    const [open] = browser.calls as unknown[][];
    expect(open.slice(0, 3)).toEqual(['open', googleLoginUrl, 'northtrade-google-signin']);
    expect(open[3]).toMatch(/width=520,height=680,left=360,top=120/);
    browser.wait(1000);
    await settle();
    expect(signedIn).toBe(1);
    expect(browser.calls).toContain('close');
    expect(browser.timers.size).toBe(0);
  });

  test('on mobile and Safari, signs in in the same tab without a popup or polling', () => {
    for (const overrides of [
      { matchMedia: () => ({ matches: true }) },
      { navigator: { userAgent: 'Safari', vendor: 'Apple Computer, Inc.' } },
    ]) {
      const browser = fakeWindow(overrides);
      startGoogleSignIn({
        host: browser.host,
        loadIdentity: () => expect.fail('unexpected polling'),
        onSuccess: ignore,
        onError: ignore,
      });
      expect(browser.calls).toEqual([['assign', googleLoginUrl]]);
      expect(browser.timers.size).toBe(0);
    }
  });

  test('a blocked popup explains how to continue, without polling', () => {
    const browser = fakeWindow({ open: () => null });
    let message = '';
    startGoogleSignIn({
      host: browser.host,
      loadIdentity: () => expect.fail('unexpected polling'),
      onSuccess: ignore,
      onError: (value) => (message = value),
    });
    expect(message).toMatch(/blocked.*continue in this tab/);
    expect(browser.timers.size).toBe(0);
  });

  test('cancelling stops the pending check and ignores a late success', async () => {
    const browser = fakeWindow();
    let finish!: (value: { authenticated: boolean }) => void;
    let signal!: AbortSignal;
    let signedIn = 0;
    const cancel = startGoogleSignIn({
      host: browser.host,
      loadIdentity: (value) => {
        signal = value;
        return new Promise((done) => (finish = done));
      },
      onSuccess: () => signedIn++,
      onError: ignore,
    });
    browser.wait(1000);
    cancel();
    expect(signal.aborted).toBe(true);
    finish({ authenticated: true });
    await settle();
    expect(signedIn).toBe(0);
    expect(browser.timers.size).toBe(0);
  });

  test('retries after network errors and gives up after three minutes', async () => {
    const browser = fakeWindow();
    let message = '';
    let attempts = 0;
    startGoogleSignIn({
      host: browser.host,
      loadIdentity: async () => {
        attempts++;
        throw new Error('synthetic network failure');
      },
      onSuccess: ignore,
      onError: (value) => (message = value),
    });
    browser.wait(1000);
    await settle();
    expect(attempts).toBe(1);
    browser.wait(180_000);
    expect(message).toMatch(/not completed/);
    expect(browser.timers.size).toBe(0);
  });
});
