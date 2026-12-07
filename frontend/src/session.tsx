import { createContext, useCallback, useContext, useEffect, useRef, useState } from 'react';
import type { ReactNode } from 'react';
import { getAuthStatus } from './api/account';
import { errorText } from './api/client';
import type { AuthStatus } from './api/types';
import { readCart, saveCart } from './cart';
import type { CartItem } from './cart';

// Shared state for the whole shop: who is signed in, the cart and the sign-in dialog.

interface Session {
  /** Undefined until the first answer from the backend. */
  status?: AuthStatus;
  refreshStatus: () => Promise<AuthStatus | undefined>;
  /** A problem with the account or browser storage, shown at the top of every page. */
  notice: string;
  cart: CartItem[];
  setCart: (items: CartItem[]) => void;
  signInOpen: boolean;
  openSignIn: () => void;
  closeSignIn: () => void;
}

const SessionContext = createContext<Session | null>(null);

export function SessionProvider({ children }: { children: ReactNode }) {
  const [status, setStatus] = useState<AuthStatus>();
  const [notice, setNotice] = useState('');
  const [cart, setCartState] = useState<CartItem[]>(readCart);
  const [signInOpen, setSignInOpen] = useState(false);
  const latestRequest = useRef(0);

  // Only the newest answer counts, so a slow older request cannot overwrite it.
  const refreshStatus = useCallback(async () => {
    const requestNumber = ++latestRequest.current;
    try {
      const value = await getAuthStatus();
      if (requestNumber === latestRequest.current) {
        setStatus(value);
        setNotice('');
      }
      return value;
    } catch (error) {
      if (requestNumber === latestRequest.current) {
        setNotice(errorText(error, 'Could not load your account.'));
      }
      return undefined;
    }
  }, []);

  // Check again when the window regains focus: the user may have signed in or out in another tab.
  useEffect(() => {
    const refresh = () => void refreshStatus();
    refresh();
    window.addEventListener('focus', refresh);
    return () => window.removeEventListener('focus', refresh);
  }, [refreshStatus]);

  const setCart = useCallback((items: CartItem[]) => {
    setCartState(items);
    if (!saveCart(items)) {
      setNotice('Browser storage is unavailable. Keep this page open to preserve your cart.');
    }
  }, []);
  const openSignIn = useCallback(() => setSignInOpen(true), []);
  const closeSignIn = useCallback(() => setSignInOpen(false), []);

  return (
    <SessionContext.Provider
      value={{ status, refreshStatus, notice, cart, setCart, signInOpen, openSignIn, closeSignIn }}
    >
      {children}
    </SessionContext.Provider>
  );
}

export function useSession(): Session {
  const session = useContext(SessionContext);
  if (!session) {
    throw new Error('useSession must be used inside SessionProvider');
  }
  return session;
}
