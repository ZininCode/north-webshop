import { Link } from 'react-router';
import { useSession } from '../session';

export function Header() {
  const { cart, status, openSignIn } = useSession();
  const itemCount = cart.reduce((sum, item) => sum + item.quantity, 0);

  return (
    <header className="site-header">
      <nav className="nav-wrap" aria-label="Main navigation">
        <Link className="brand" to="/" aria-label="North Trade home">
          <img
            className="brand-logo"
            src="/assets/shop-emblem.svg?v=bag-solid"
            alt=""
            aria-hidden="true"
            width="84"
            height="84"
          />
          <span className="brand-name" aria-hidden="true">
            North Trade
          </span>
        </Link>
        <div className="shop-nav">
          <Link to="/cart">Cart ({itemCount})</Link>
          {status?.authenticated ? (
            <Link to="/account">{status.customer?.displayName || 'Your account'}</Link>
          ) : (
            <button type="button" className="nav-sign-in" aria-haspopup="dialog" onClick={openSignIn}>
              Sign in
            </button>
          )}
          {status?.customer?.role === 'ADMIN' && <Link to="/admin">Admin</Link>}
        </div>
        <Link className="home-link" to="/" aria-label="Home" title="Home">
          <svg className="home-icon" viewBox="0 0 24 24" aria-hidden="true">
            <path d="M3 10.8 12 3l9 7.8v9.7a.5.5 0 0 1-.5.5H15v-6H9v6H3.5a.5.5 0 0 1-.5-.5v-9.7Z" />
          </svg>
        </Link>
      </nav>
    </header>
  );
}
