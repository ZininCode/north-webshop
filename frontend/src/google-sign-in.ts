export const googleLoginUrl = '/oauth2/authorization/google';

// Presentation only: retain the existing same-origin backend OIDC/session flow.
export function startGoogleSignIn({
  host = window,
  loadIdentity,
  onSuccess,
  onError,
}: {
  host?: Window;
  loadIdentity: (signal: AbortSignal) => Promise<{ authenticated: boolean } | undefined>;
  onSuccess: () => void;
  onError: (message: string) => void;
}): () => void {
  const mobile =
    host.matchMedia('(max-width: 760px)').matches ||
    /Android|iPhone|iPad|iPod/i.test(host.navigator.userAgent);
  const safari =
    host.navigator.vendor === 'Apple Computer, Inc.' && !/CriOS|FxiOS|EdgiOS/i.test(host.navigator.userAgent);
  if (mobile || safari) {
    host.location.assign(googleLoginUrl);
    return () => {};
  }
  const left = Math.max(0, host.screenX + (host.outerWidth - 520) / 2);
  const top = Math.max(0, host.screenY + (host.outerHeight - 680) / 2);
  const popup = host.open(
    googleLoginUrl,
    'northtrade-google-signin',
    `popup=yes,width=520,height=680,left=${Math.round(left)},top=${Math.round(top)}`,
  );
  if (!popup) {
    onError('Your browser blocked the sign-in window. Allow pop-ups or continue in this tab.');
    return () => {};
  }
  // No opener messages are needed: authenticate through the existing same-origin session.
  try {
    popup.opener = null;
  } catch {
    /* Provider navigation may already have isolated the window. */
  }
  popup.focus();
  let active = true;
  let timer: number | undefined;
  let controller: AbortController | undefined;
  function cancel() {
    active = false;
    host.clearTimeout(timer);
    host.clearTimeout(deadline);
    controller?.abort();
    // Provider pages may sever opener; session polling does not depend on it.
    try {
      popup?.close();
    } catch {
      /* Same-tab fallback remains available. */
    }
  }
  const deadline = host.setTimeout(() => {
    cancel();
    onError('Sign-in has not completed. Try again or continue in this tab.');
  }, 180_000);
  async function poll() {
    controller = new AbortController();
    const timeout = host.setTimeout(() => controller?.abort(), 5_000);
    try {
      const identity = await loadIdentity(controller.signal);
      if (!active) return;
      if (identity?.authenticated) {
        cancel();
        onSuccess();
        return;
      }
    } catch {
      /* Retry temporary transport errors within the bounded sign-in window. */
    } finally {
      host.clearTimeout(timeout);
    }
    if (active)
      timer = host.setTimeout(() => {
        void poll();
      }, 1_000);
  }
  timer = host.setTimeout(() => {
    void poll();
  }, 1_000);
  return cancel;
}
