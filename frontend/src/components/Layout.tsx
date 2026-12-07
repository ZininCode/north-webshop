import { useEffect, useRef } from 'react';
import { Outlet, useLocation } from 'react-router';
import { useSession } from '../session';
import { Header } from './Header';
import { SignInDialog } from './SignInDialog';

/** The frame around every page: skip link, header, notices, footer and the sign-in dialog. */
export function Layout() {
  const { notice, signInOpen } = useSession();
  const main = useRef<HTMLElement>(null);
  const location = useLocation();
  const shownKey = useRef(location.key);

  // After moving to another page, start keyboard and screen-reader users at its content.
  useEffect(() => {
    if (location.key !== shownKey.current) {
      shownKey.current = location.key;
      main.current?.focus();
    }
  }, [location.key]);

  return (
    <>
      <a
        className="skip-link"
        href="#main"
        onClick={(event) => {
          event.preventDefault();
          main.current?.focus();
          main.current?.scrollIntoView();
        }}
      >
        Skip to products
      </a>
      <Header />
      <main id="main" ref={main} tabIndex={-1}>
        {notice && (
          <p className="wrap error" role="alert">
            {notice}
          </p>
        )}
        <Outlet />
      </main>
      <footer>
        <span>NORTH TRADE · Edition 2</span>
        <p>
          Synthetic products for a webshop learning project. Demonstration orders only. No payment is
          collected.
        </p>
      </footer>
      {signInOpen && <SignInDialog />}
    </>
  );
}

/** The plain page frame used by the cart, account, order and admin pages. */
export function ShopSection() {
  return (
    <section className="wrap shop-page">
      <Outlet />
    </section>
  );
}

export function RequireSignIn() {
  const { status, openSignIn } = useSession();
  if (!status) {
    return <p role="status">Loading…</p>;
  }
  if (!status.authenticated) {
    return (
      <p>
        <button type="button" className="text-button" aria-haspopup="dialog" onClick={openSignIn}>
          Sign in
        </button>{' '}
        to view this page.
      </p>
    );
  }
  return <Outlet />;
}

export function RequireAdmin() {
  const { status } = useSession();
  if (status?.customer?.role !== 'ADMIN') {
    return <p>Administrator access required.</p>;
  }
  return <Outlet />;
}
