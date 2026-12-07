import { useEffect, useRef, useState } from 'react';
import { getAuthStatus } from '../api/account';
import { forgetCsrfToken } from '../api/client';
import { googleLoginUrl, startGoogleSignIn } from '../google-sign-in';
import { useSession } from '../session';
import { Modal } from './Modal';

export function SignInDialog() {
  const { status, notice, refreshStatus, closeSignIn } = useSession();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const stopSignIn = useRef<() => void>(() => {});

  useEffect(() => () => stopSignIn.current(), []);

  function signIn() {
    stopSignIn.current();
    setError('');
    setBusy(true);
    stopSignIn.current = startGoogleSignIn({
      loadIdentity: getAuthStatus,
      onSuccess: () => {
        forgetCsrfToken();
        void refreshStatus();
        closeSignIn();
      },
      onError: (message) => {
        setError(message);
        setBusy(false);
      },
    });
  }

  function cancel() {
    stopSignIn.current();
    setBusy(false);
  }

  return (
    <Modal className="sign-in-dialog" labelledBy="sign-in-heading" onClose={closeSignIn}>
      <div className="sign-in-heading">
        <div>
          <p className="eyebrow">Your account</p>
          <h2 id="sign-in-heading">Sign in to North Trade</h2>
        </div>
        <button type="button" className="sign-in-close" aria-label="Close sign in" onClick={closeSignIn}>
          ×
        </button>
      </div>
      <p>Continue with Google to save your profile and view your orders.</p>
      {!status ? (
        <p role="status">{notice || 'Loading sign-in…'}</p>
      ) : status.loginAvailable ? (
        <>
          <button type="button" className="google-sign-in" disabled={busy} onClick={signIn}>
            Continue with Google
          </button>
          {busy && (
            <>
              <p role="status">Complete sign-in in the Google window.</p>
              <button type="button" className="text-button" onClick={cancel}>
                Cancel sign-in
              </button>
            </>
          )}
          {error && <p role="alert">{error}</p>}
          {(busy || error) && (
            <p>
              <a href={googleLoginUrl} onClick={() => stopSignIn.current()}>
                Continue in this tab instead
              </a>
            </p>
          )}
        </>
      ) : (
        <p>Google sign-in is unavailable for this installation.</p>
      )}
    </Modal>
  );
}
