import { googleLoginUrl, startGoogleSignIn } from './google-sign-in';
import { adminSection, navigate } from './navigation';
import type { AdminSection } from './navigation';
import { createContext, useContext, useEffect, useState, useCallback, useRef } from 'react';
import type { FormEvent, ReactNode } from 'react';
import type { Product } from './catalogue';
import { money } from './catalogue';

type Item = { productId: number; quantity: number };
type Customer = {
  id: number;
  displayName: string;
  email: string;
  role: string;
  recipient: string;
  address: string;
};
type Identity = { authenticated: boolean; loginAvailable: boolean; customer?: Customer };
type Order = {
  id: number;
  status: string;
  total: string;
  currency: string;
  recipient?: string;
  address?: string;
  createdAt: string;
  lines?: { productId: number; name: string; quantity: number; unitPrice: string }[];
};
export async function request<T>(
  path: string,
  method = 'GET',
  body?: unknown,
  signal?: AbortSignal,
): Promise<T> {
  const headers: Record<string, string> = { 'Content-Type': 'application/json' };
  if (method !== 'GET') {
    const result = await fetch('/api/auth/csrf', { credentials: 'same-origin', cache: 'no-store', signal });
    if (!result.ok) throw new Error('Could not establish a secure session. Reload and try again.');
    const csrf = await result.json();
    headers[csrf.headerName] = csrf.token;
  }
  const response = await fetch(path, {
    method,
    headers,
    credentials: 'same-origin',
    cache: 'no-store',
    signal,
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  if (!response.ok) {
    const error = await response.json().catch(() => null);
    throw new Error(
      error?.detail ||
        ([401, 403].includes(response.status)
          ? 'Sign in with the required account, then try again.'
          : 'Request failed. Please try again.'),
    );
  }
  const text = await response.text();
  return text ? (JSON.parse(text) as T) : (undefined as T);
}
export function readCart(): Item[] {
  try {
    const value: unknown = JSON.parse(localStorage.getItem('north-cart') || '[]');
    if (!Array.isArray(value)) return [];
    const seen = new Set<number>();
    return value
      .filter(
        (line): line is Item =>
          line &&
          Number.isSafeInteger(line.productId) &&
          line.productId > 0 &&
          Number.isInteger(line.quantity) &&
          line.quantity > 0 &&
          line.quantity <= 99 &&
          !seen.has(line.productId) &&
          !!seen.add(line.productId),
      )
      .slice(0, 50);
  } catch {
    return [];
  }
}
export function cents(price: string): bigint {
  if (!/^\d+\.\d{2}$/.test(price)) throw new Error('Invalid price');
  return BigInt(price.replace('.', ''));
}
export function decimal(value: bigint) {
  return `${value / 100n}.${(value % 100n).toString().padStart(2, '0')}`;
}
const ShopContext = createContext<{
  items: Item[];
  setItems: (items: Item[]) => void;
  identity?: Identity;
  refresh: (signal?: AbortSignal) => Promise<Identity | undefined>;
  showSignIn: () => void;
  error: string;
}>({ items: [], setItems: () => {}, refresh: async () => undefined, showSignIn: () => {}, error: '' });
export function ShopProvider({ children }: { children: ReactNode }) {
  const [items, update] = useState<Item[]>(readCart);
  const [identity, setIdentity] = useState<Identity>();
  const [error, setError] = useState('');
  const [signInOpen, setSignInOpen] = useState(false);
  const identityRequest = useRef(0);
  const refresh = useCallback(async (signal?: AbortSignal) => {
    const version = ++identityRequest.current;
    try {
      const value = await request<Identity>('/api/auth/me', 'GET', undefined, signal);
      if (!signal?.aborted && version === identityRequest.current) {
        setIdentity(value);
        setError('');
      }
      return value;
    } catch (e) {
      if (!signal?.aborted && version === identityRequest.current)
        setError(e instanceof Error ? e.message : 'Could not load your account.');
      return undefined;
    }
  }, []);
  useEffect(() => {
    void refresh();
    const focused = () => {
      void refresh();
    };
    window.addEventListener('focus', focused);
    return () => window.removeEventListener('focus', focused);
  }, [refresh]);
  function setItems(next: Item[]) {
    update(next);
    try {
      localStorage.setItem('north-cart', JSON.stringify(next));
      localStorage.removeItem('north-checkout');
    } catch {
      setError('Browser storage is unavailable. Keep this page open to preserve your cart.');
    }
  }
  return (
    <ShopContext.Provider
      value={{ items, setItems, identity, refresh, showSignIn: () => setSignInOpen(true), error }}
    >
      {children}
      {signInOpen && <SignInDialog close={() => setSignInOpen(false)} />}
    </ShopContext.Provider>
  );
}
export function ShopNotice() {
  const { error } = useContext(ShopContext);
  return error ? (
    <p className="wrap error" role="alert">
      {error}
    </p>
  ) : null;
}
export function ShopNav() {
  const { items, identity, showSignIn } = useContext(ShopContext);
  return (
    <div className="shop-nav">
      <a href="/cart">Cart ({items.reduce((n, i) => n + i.quantity, 0)})</a>
      {identity?.authenticated ? (
        <a href="/account">{identity.customer?.displayName || 'Your account'}</a>
      ) : (
        <button type="button" className="nav-sign-in" aria-haspopup="dialog" onClick={showSignIn}>
          Sign in
        </button>
      )}
      {identity?.customer?.role === 'ADMIN' && <a href="/admin">Admin</a>}
    </div>
  );
}
function SignInDialog({ close }: { close: () => void }) {
  const { identity, refresh, error } = useContext(ShopContext);
  const dialog = useRef<HTMLDialogElement>(null);
  const stop = useRef<() => void>(() => {});
  const [busy, setBusy] = useState(false);
  const [loginError, setLoginError] = useState('');
  useEffect(() => {
    const element = dialog.current;
    const trigger = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    element?.showModal();
    return () => {
      stop.current();
      element?.close();
      if (trigger?.isConnected) trigger.focus();
    };
  }, []);
  function signIn() {
    stop.current();
    setLoginError('');
    setBusy(true);
    stop.current = startGoogleSignIn({
      loadIdentity: (signal) => request<Identity>('/api/auth/me', 'GET', undefined, signal),
      onSuccess: () => {
        void refresh();
        close();
      },
      onError: (message) => {
        setLoginError(message);
        setBusy(false);
      },
    });
  }
  return (
    <dialog
      className="sign-in-dialog"
      ref={dialog}
      aria-labelledby="sign-in-heading"
      onCancel={close}
      onClick={(event) => {
        if (event.target === dialog.current) {
          const box = event.currentTarget.getBoundingClientRect();
          if (
            event.clientX < box.left ||
            event.clientX > box.right ||
            event.clientY < box.top ||
            event.clientY > box.bottom
          )
            close();
        }
      }}
    >
      <div className="sign-in-heading">
        <div>
          <p className="eyebrow">Your account</p>
          <h2 id="sign-in-heading">Sign in to North Trade</h2>
        </div>
        <button type="button" className="sign-in-close" aria-label="Close sign in" onClick={close}>
          ×
        </button>
      </div>
      <p>Continue with Google to save your profile and view your orders.</p>
      {!identity ? (
        <p role="status">{error || 'Loading sign-in…'}</p>
      ) : identity.loginAvailable ? (
        <>
          <button type="button" className="google-sign-in" disabled={busy} onClick={signIn}>
            Continue with Google
          </button>
          {busy && (
            <>
              <p role="status">Complete sign-in in the Google window.</p>
              <button
                type="button"
                className="text-button"
                onClick={() => {
                  stop.current();
                  setBusy(false);
                }}
              >
                Cancel sign-in
              </button>
            </>
          )}
          {loginError && <p role="alert">{loginError}</p>}
          {(busy || loginError) && (
            <p>
              <a href={googleLoginUrl} onClick={() => stop.current()}>
                Continue in this tab instead
              </a>
            </p>
          )}
        </>
      ) : (
        <p>Google sign-in is unavailable for this installation.</p>
      )}
    </dialog>
  );
}

export function AddToCart({ product }: { product: Product }) {
  const { items, setItems } = useContext(ShopContext);
  const [message, setMessage] = useState('');
  return (
    <>
      <button
        disabled={product.stock === 0}
        onClick={() => {
          const old = items.find((i) => i.productId === product.id);
          if ((old?.quantity || 0) >= Math.min(99, product.stock) || (!old && items.length >= 50)) {
            setMessage('Cart limit or available stock reached.');
            return;
          }
          setItems(
            old
              ? items.map((i) => (i.productId === product.id ? { ...i, quantity: i.quantity + 1 } : i))
              : [...items, { productId: product.id, quantity: 1 }],
          );
          setMessage('Added to cart.');
        }}
      >
        Add to cart
      </button>
      <p role="status">{message}</p>
    </>
  );
}
function useAction() {
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  async function run(action: () => Promise<void>) {
    setError('');
    setBusy(true);
    try {
      await action();
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Request failed.');
    } finally {
      setBusy(false);
    }
  }
  return { error, busy, run, clearError: () => setError('') };
}
function Delivery({ customer }: { customer?: Customer }) {
  return (
    <>
      <label>
        Recipient
        <input
          name="recipient"
          required
          maxLength={120}
          defaultValue={customer?.recipient}
          autoComplete="shipping name"
        />
      </label>
      <label>
        Delivery address
        <textarea
          name="address"
          required
          maxLength={500}
          defaultValue={customer?.address}
          autoComplete="shipping street-address"
        />
      </label>
    </>
  );
}
function Account() {
  const { identity, refresh, error, showSignIn } = useContext(ShopContext);
  const action = useAction();
  if (!identity) return <p role="status">{error || 'Loading account…'}</p>;
  if (!identity.authenticated)
    return (
      <>
        <h1>Your account</h1>
        {new URLSearchParams(location.search).get('login') === 'failed' && (
          <p role="alert">
            Google sign-in failed. Please try again. Error code:{' '}
            {new URLSearchParams(location.search).get('reason') || 'unavailable'}
          </p>
        )}
        {identity.loginAvailable ? (
          <button type="button" aria-haspopup="dialog" onClick={showSignIn}>
            Sign in with Google
          </button>
        ) : (
          <p>Google sign-in needs to be configured for this installation.</p>
        )}
      </>
    );
  return (
    <>
      <h1>Your account</h1>
      <p>{identity.customer?.email}</p>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          const data = new FormData(e.currentTarget);
          void action.run(async () => {
            await request('/api/account', 'PUT', Object.fromEntries(data));
            refresh();
          });
        }}
      >
        <label>
          Display name
          <input name="displayName" required maxLength={120} defaultValue={identity.customer?.displayName} />
        </label>
        <Delivery customer={identity.customer} />
        <button disabled={action.busy}>Save profile</button>
      </form>
      <p role="alert">{action.error}</p>
      <p>
        <a href="/orders">Your orders</a>
      </p>
      <button
        disabled={action.busy}
        onClick={() =>
          void action.run(async () => {
            await request('/api/auth/logout', 'POST');
            refresh();
          })
        }
      >
        Sign out
      </button>
    </>
  );
}
function Cart() {
  const { items, setItems, identity, showSignIn } = useContext(ShopContext);
  const [products, setProducts] = useState<Product[]>([]);
  const [loadError, setLoadError] = useState('');
  const [loaded, setLoaded] = useState(false);
  const action = useAction();
  const signature = items.map((i) => i.productId).join(',');
  useEffect(() => {
    let active = true;
    setLoaded(false);
    setLoadError('');
    void Promise.all(items.map((i) => request<Product>(`/api/products/${i.productId}`)))
      .then((data) => {
        if (active) {
          setProducts(data);
          setLoaded(true);
        }
      })
      .catch((e) => {
        if (active) setLoadError(e.message);
      });
    return () => {
      active = false;
    };
  }, [signature]);
  const available =
    loaded && items.every((i) => products.some((p) => p.id === i.productId && p.stock >= i.quantity));
  const total = products.reduce(
    (n, p) => n + cents(p.price) * BigInt(items.find((i) => i.productId === p.id)?.quantity || 0),
    0n,
  );
  async function checkout(data: FormData) {
    const payload = {
      recipient: String(data.get('recipient')),
      address: String(data.get('address')),
      lines: items,
    };
    const fingerprint = JSON.stringify(payload);
    // Store only a payload hash surrogate (no delivery details) for retry continuity.
    const digest = Array.from(
      new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(fingerprint))),
    )
      .map((v) => v.toString(16).padStart(2, '0'))
      .join('');
    let previous: { digest: string; key: string } | null = null;
    try {
      previous = JSON.parse(localStorage.getItem('north-checkout') || 'null');
    } catch {
      /* fresh */
    }
    const requestKey = previous?.digest === digest ? previous.key : crypto.randomUUID();
    localStorage.setItem('north-checkout', JSON.stringify({ digest, key: requestKey }));
    const order = await request<Order>('/api/orders', 'POST', { ...payload, requestKey });
    setItems([]);
    navigate(`/orders/${order.id}`);
  }
  return (
    <>
      <h1>Your cart</h1>
      <p>Demonstration orders only. No payment is collected.</p>
      {!items.length && (
        <p>
          Your cart is empty. <a href="/">Browse products</a>
        </p>
      )}
      <p role="alert">{loadError}</p>
      {items.map((item) => {
        const product = products.find((p) => p.id === item.productId);
        return (
          <div className="cart-line" key={item.productId}>
            <a href={`/products/${item.productId}`}>{product?.name || `Product ${item.productId}`}</a>
            <label>
              Quantity
              <input
                type="number"
                min="1"
                max="99"
                value={item.quantity}
                onChange={(e) => {
                  const q = Number(e.target.value);
                  if (Number.isInteger(q) && q >= 1 && q <= 99)
                    setItems(items.map((i) => (i.productId === item.productId ? { ...i, quantity: q } : i)));
                }}
              />
            </label>
            <span>{product && money(decimal(cents(product.price) * BigInt(item.quantity)))}</span>
            <button onClick={() => setItems(items.filter((i) => i.productId !== item.productId))}>
              Remove
            </button>
            {product && item.quantity > product.stock && <p role="alert">Only {product.stock} available.</p>}
          </div>
        );
      })}
      {!!items.length && (
        <>
          <p>Total: {loaded ? `${money(decimal(total))} NZD` : 'Loading prices…'}</p>
          {identity?.authenticated ? (
            <form
              onSubmit={(e) => {
                e.preventDefault();
                const data = new FormData(e.currentTarget);
                void action.run(() => checkout(data));
              }}
            >
              <Delivery customer={identity.customer} />
              <button disabled={action.busy || !available}>Place demonstration order</button>
            </form>
          ) : (
            <button type="button" aria-haspopup="dialog" onClick={showSignIn}>
              Sign in before checkout
            </button>
          )}
          <p role="alert">{action.error}</p>
        </>
      )}
    </>
  );
}
function OrderView({ order }: { order: Order }) {
  return (
    <>
      <h2>Order #{order.id}</h2>
      <p>
        {order.status} · {order.total} {order.currency}
      </p>
      <p>{new Date(order.createdAt).toLocaleString()}</p>
      <p>{order.recipient}</p>
      <p className="address">{order.address}</p>
      {order.lines?.map((line) => (
        <p key={line.productId}>
          {line.name} × {line.quantity} · {line.unitPrice} each
        </p>
      ))}
    </>
  );
}
export function AdminNavigation({ path }: { path: string }) {
  return (
    <nav className="admin-navigation" aria-label="Administration">
      {[
        ['/admin', 'Products and stock'],
        ['/admin/products/new', 'Add product'],
        ['/admin/categories', 'Categories'],
        ['/admin/orders', 'Manage orders'],
      ].map(([href, label]) => (
        <a key={href} href={href} aria-current={path.split('?')[0] === href ? 'page' : undefined}>
          {label}
        </a>
      ))}
    </nav>
  );
}
function History({ id, admin = false }: { id?: string; admin?: boolean }) {
  const [orders, setOrders] = useState<Order[]>([]);
  const [page, setPage] = useState(0);
  const [version, setVersion] = useState(0);
  const action = useAction();
  const base = admin ? '/api/admin/orders' : '/api/orders';
  useEffect(() => {
    void action.run(async () => {
      const result = await request<Order | Order[]>(`${base}${id ? `/${id}` : `?page=${page}`}`);
      setOrders(Array.isArray(result) ? result : [result]);
    });
  }, [base, id, page, version]);
  return (
    <>
      <h1>{admin ? 'Manage orders' : 'Your orders'}</h1>
      {admin && <AdminNavigation path={`/admin/orders${id ? `/${id}` : ''}`} />}
      <p>Placed orders can be cancelled. Shipped and cancelled orders are final.</p>
      <p role="alert">{action.error}</p>
      {!action.busy && !orders.length && <p>No orders found.</p>}
      {orders.map((order) => (
        <article key={order.id}>
          <OrderView order={order} />
          {!id && <a href={`/${admin ? 'admin/' : ''}orders/${order.id}`}>View details</a>}
          {order.status === 'PLACED' && (
            <>
              <button
                disabled={action.busy}
                onClick={() =>
                  void action.run(async () => {
                    await request(
                      `${base}/${order.id}${admin ? '/status' : '/cancel'}`,
                      admin ? 'PUT' : 'POST',
                      admin ? { status: 'CANCELLED' } : undefined,
                    );
                    setVersion((v) => v + 1);
                  })
                }
              >
                Cancel order
              </button>
              {admin && (
                <button
                  disabled={action.busy}
                  onClick={() =>
                    void action.run(async () => {
                      await request(`${base}/${order.id}/status`, 'PUT', { status: 'SHIPPED' });
                      setVersion((v) => v + 1);
                    })
                  }
                >
                  Mark shipped
                </button>
              )}
            </>
          )}
        </article>
      ))}
      {!id && (
        <div>
          <button disabled={!page || action.busy} onClick={() => setPage((p) => p - 1)}>
            Previous
          </button>
          <span> Page {page + 1} </span>
          <button disabled={orders.length < 25 || action.busy} onClick={() => setPage((p) => p + 1)}>
            Next
          </button>
        </div>
      )}
    </>
  );
}
type AdminProduct = {
  id?: number;
  name: string;
  description: string;
  price: string;
  stock: number;
  imagePath: string;
  categoryId: number;
  expectedStock?: number;
};
type Category = { id: number; name: string };
const emptyProduct: AdminProduct = {
  name: '',
  description: '',
  price: '0.00',
  stock: 0,
  imagePath: '/assets/mug.svg',
  categoryId: 1,
};
export function ProductFields({
  product,
  categories,
  onChange,
}: {
  product: AdminProduct;
  categories: Category[];
  onChange: (value: AdminProduct) => void;
}) {
  return (
    <>
      <label>
        Name
        <input
          name="name"
          required
          maxLength={120}
          value={product.name}
          onChange={(e) => onChange({ ...product, name: e.target.value })}
        />
      </label>
      <label>
        Description
        <textarea
          required
          maxLength={2000}
          value={product.description}
          onChange={(e) => onChange({ ...product, description: e.target.value })}
        />
      </label>
      <label>
        Price (NZD)
        <input
          required
          type="number"
          min="0"
          max="9999999999.99"
          step="0.01"
          value={product.price}
          onChange={(e) => onChange({ ...product, price: e.target.value })}
        />
      </label>
      <label>
        Available stock
        <input
          required
          type="number"
          min="0"
          max="1000000"
          value={product.stock}
          onChange={(e) => onChange({ ...product, stock: Number(e.target.value) })}
        />
      </label>
      <label>
        Bundled image path
        <input
          required
          maxLength={200}
          pattern="/assets/(?!.*\.\.)[a-zA-Z0-9\/_.\-]+"
          value={product.imagePath}
          onChange={(e) => onChange({ ...product, imagePath: e.target.value })}
        />
      </label>
      <label>
        Category
        <select
          value={product.categoryId}
          onChange={(e) => onChange({ ...product, categoryId: Number(e.target.value) })}
        >
          {categories.map((c) => (
            <option key={c.id} value={c.id}>
              {c.name}
            </option>
          ))}
        </select>
      </label>
    </>
  );
}

export function ProductEditDialog({
  product,
  categories,
  onChange,
  onSubmit,
  onClose,
  busy,
  error,
}: {
  product: AdminProduct;
  categories: Category[];
  onChange: (value: AdminProduct) => void;
  onSubmit: (event: FormEvent<HTMLFormElement>) => void;
  onClose: () => void;
  busy: boolean;
  error: string;
}) {
  const dialog = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const element = dialog.current;
    const trigger = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    element?.showModal();
    element?.querySelector<HTMLInputElement>('input[name="name"]')?.focus();
    return () => {
      element?.close();
      if (trigger?.isConnected) trigger.focus();
    };
  }, []);
  return (
    <dialog
      ref={dialog}
      id="product-editor"
      className="product-edit-dialog"
      aria-labelledby="product-edit-heading"
      onCancel={(event) => {
        if (busy) event.preventDefault();
        else onClose();
      }}
      onClick={(event) => {
        if (busy || event.target !== dialog.current) return;
        const box = event.currentTarget.getBoundingClientRect();
        if (
          event.clientX < box.left ||
          event.clientX > box.right ||
          event.clientY < box.top ||
          event.clientY > box.bottom
        )
          onClose();
      }}
    >
      <div className="product-edit-heading">
        <h2 id="product-edit-heading">Edit product #{product.id}</h2>
        <button
          type="button"
          className="sign-in-close"
          aria-label="Close product editor"
          disabled={busy}
          onClick={onClose}
        >
          ×
        </button>
      </div>
      <form onSubmit={onSubmit}>
        <fieldset disabled={busy}>
          <ProductFields product={product} categories={categories} onChange={onChange} />
        </fieldset>
        {error && <p role="alert">{error}</p>}
        <div className="product-edit-actions">
          <button type="submit" disabled={busy}>
            {busy ? 'Saving…' : 'Save product'}
          </button>
          <button type="button" disabled={busy} onClick={onClose}>
            Cancel
          </button>
        </div>
      </form>
    </dialog>
  );
}

export function Admin({ section = 'products' }: { section?: AdminSection }) {
  const [products, setProducts] = useState<AdminProduct[]>([]);
  const [categories, setCategories] = useState<Category[]>([]);
  const [creating, setCreating] = useState<AdminProduct>(emptyProduct);
  const [editing, setEditing] = useState<AdminProduct | null>(null);
  const [page, setPage] = useState(0);
  const [version, setVersion] = useState(0);
  const action = useAction();
  function editProduct(product: AdminProduct) {
    action.clearError();
    setEditing({ ...product, expectedStock: product.stock });
  }
  function closeEditor() {
    if (!action.busy) {
      setEditing(null);
      action.clearError();
    }
  }
  function reload() {
    setVersion((v) => v + 1);
  }
  useEffect(() => {
    void action.run(async () => {
      const [p, c] = await Promise.all([
        section === 'products'
          ? request<AdminProduct[]>(`/api/admin/products?page=${page}`)
          : Promise.resolve([]),
        request<Category[]>('/api/categories'),
      ]);
      setProducts(p);
      setCategories(c);
      if (section === 'create')
        setCreating((value) =>
          c.some((category) => category.id === value.categoryId)
            ? value
            : { ...value, categoryId: c[0]?.id ?? 0 },
        );
    });
  }, [section, page, version]);
  function submit(event: FormEvent<HTMLFormElement>, product: AdminProduct) {
    event.preventDefault();
    void action.run(async () => {
      const { id, ...input } = product;
      await request(`/api/admin/products${id ? `/${id}` : ''}`, id ? 'PUT' : 'POST', input);
      if (id) setEditing(null);
      else setCreating(emptyProduct);
      reload();
    });
  }
  return (
    <>
      <h1>
        {section === 'products' ? 'Administration' : section === 'create' ? 'Add product' : 'Categories'}
      </h1>
      <AdminNavigation
        path={
          section === 'products'
            ? '/admin'
            : section === 'create'
              ? '/admin/products/new'
              : '/admin/categories'
        }
      />
      <p role="alert">{action.error}</p>
      {section === 'products' && (
        <>
          <h2>Products and stock</h2>
          <p>Stock edits set the current available quantity. Products used by orders cannot be deleted.</p>
          {products.map((p) => (
            <div className="admin-product-row" key={p.id}>
              <span>
                {p.name} · {p.price} · stock {p.stock}
              </span>
              <button
                type="button"
                aria-controls="product-editor"
                aria-haspopup="dialog"
                disabled={action.busy}
                onClick={() => editProduct(p)}
              >
                Edit
              </button>
              <button
                disabled={action.busy}
                onClick={() =>
                  void action.run(async () => {
                    await request(`/api/admin/products/${p.id}`, 'DELETE');
                    reload();
                  })
                }
              >
                Delete
              </button>
            </div>
          ))}
          <button disabled={!page || action.busy} onClick={() => setPage((p) => p - 1)}>
            Previous
          </button>
          <span> Page {page + 1} </span>
          <button disabled={products.length < 25 || action.busy} onClick={() => setPage((p) => p + 1)}>
            Next
          </button>
          {editing && (
            <ProductEditDialog
              product={editing}
              categories={categories}
              onChange={setEditing}
              onSubmit={(event) => submit(event, editing)}
              onClose={closeEditor}
              busy={action.busy}
              error={action.error}
            />
          )}
        </>
      )}
      {section === 'create' && (
        <>
          <form onSubmit={(event) => submit(event, creating)}>
            <fieldset className="product-fields" disabled={action.busy}>
              <ProductFields product={creating} categories={categories} onChange={setCreating} />
            </fieldset>
            <button disabled={action.busy || !categories.length}>Save product</button>
            <button
              type="button"
              disabled={action.busy}
              onClick={() => setCreating({ ...emptyProduct, categoryId: categories[0]?.id ?? 0 })}
            >
              Clear form
            </button>
          </form>
          {!action.busy && !categories.length && (
            <p>
              <a href="/admin/categories">Add a category</a> before creating a product.
            </p>
          )}
        </>
      )}
      {section === 'categories' && (
        <>
          {categories.map((category) => (
            <form
              key={category.id}
              onSubmit={(e) => {
                e.preventDefault();
                const name = new FormData(e.currentTarget).get('name');
                void action.run(async () => {
                  await request(`/api/admin/categories/${category.id}`, 'PUT', { name });
                  reload();
                });
              }}
            >
              <label>
                Category name
                <input name="name" required maxLength={80} defaultValue={category.name} />
              </label>
              <button disabled={action.busy}>Rename</button>
              <button
                type="button"
                disabled={action.busy}
                onClick={() =>
                  void action.run(async () => {
                    await request(`/api/admin/categories/${category.id}`, 'DELETE');
                    reload();
                  })
                }
              >
                Delete
              </button>
            </form>
          ))}
          <form
            onSubmit={(e) => {
              e.preventDefault();
              const form = e.currentTarget;
              const name = new FormData(form).get('name');
              void action.run(async () => {
                await request('/api/admin/categories', 'POST', { name });
                form.reset();
                reload();
              });
            }}
          >
            <label>
              New category
              <input name="name" required maxLength={80} />
            </label>
            <button disabled={action.busy}>Add category</button>
          </form>
        </>
      )}
    </>
  );
}
export function ShopPage({ path }: { path: string }) {
  const { identity, showSignIn } = useContext(ShopContext);
  const route = path.replace(/^\//, '').split('?')[0];
  if (route === 'cart')
    return (
      <section className="wrap shop-page">
        <Cart />
      </section>
    );
  if (route === 'account')
    return (
      <section className="wrap shop-page">
        <Account />
      </section>
    );
  if (!identity?.authenticated)
    return (
      <section className="wrap shop-page">
        <p>
          <button type="button" className="text-button" aria-haspopup="dialog" onClick={showSignIn}>
            Sign in
          </button>{' '}
          to view this page.
        </p>
      </section>
    );
  if (route.startsWith('admin') && identity.customer?.role !== 'ADMIN')
    return (
      <section className="wrap shop-page">
        <p>Administrator access required.</p>
      </section>
    );
  const match = /^(admin\/)?orders(?:\/(\d+))?$/.exec(route);
  const section = adminSection(path);
  return (
    <section className="wrap shop-page">
      {match ? (
        <History key={route} id={match[2]} admin={!!match[1]} />
      ) : section ? (
        <Admin key={section} section={section} />
      ) : (
        <p>Page not found.</p>
      )}
    </section>
  );
}
