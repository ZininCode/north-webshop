import type { FormEvent } from 'react';
import { Link, useSearchParams } from 'react-router';
import { signOut, updateProfile } from '../api/account';
import { DeliveryFields } from '../components/DeliveryFields';
import { useAction } from '../hooks';
import { useSession } from '../session';

export function AccountPage() {
  const { status, notice, refreshStatus, openSignIn } = useSession();
  const [params] = useSearchParams();
  const action = useAction();

  if (!status) {
    return <p role="status">{notice || 'Loading account…'}</p>;
  }

  if (!status.authenticated) {
    return (
      <>
        <h1>Your account</h1>
        {params.get('login') === 'failed' && (
          <p role="alert">
            Google sign-in failed. Please try again. Error code: {params.get('reason') || 'unavailable'}
          </p>
        )}
        {status.loginAvailable ? (
          <button type="button" aria-haspopup="dialog" onClick={openSignIn}>
            Sign in with Google
          </button>
        ) : (
          <p>Google sign-in needs to be configured for this installation.</p>
        )}
      </>
    );
  }

  function saveProfile(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    void action.run(async () => {
      await updateProfile({
        displayName: String(form.get('displayName')),
        recipient: String(form.get('recipient')),
        address: String(form.get('address')),
      });
      await refreshStatus();
    });
  }

  function leave() {
    void action.run(async () => {
      await signOut();
      await refreshStatus();
    });
  }

  return (
    <>
      <h1>Your account</h1>
      <p>{status.customer?.email}</p>
      <form onSubmit={saveProfile}>
        <label>
          Display name
          <input name="displayName" required maxLength={120} defaultValue={status.customer?.displayName} />
        </label>
        <DeliveryFields customer={status.customer} />
        <button disabled={action.busy}>Save profile</button>
      </form>
      <p role="alert">{action.error}</p>
      <p>
        <Link to="/orders">Your orders</Link>
      </p>
      <button type="button" disabled={action.busy} onClick={leave}>
        Sign out
      </button>
    </>
  );
}
