import { navigate } from './navigation';
import { createContext, useContext, useEffect, useState } from 'react';
import type { FormEvent, ReactNode } from 'react';
import type { Product } from './catalogue';
import { money } from './catalogue';

type Item = { productId: number; quantity: number };
type Customer = { id: number; displayName: string; email: string; role: string; recipient: string; address: string };
type Identity = { authenticated: boolean; loginAvailable: boolean; customer?: Customer };
type Order = { id: number; status: string; total: string; currency: string; recipient?: string; address?: string; createdAt: string; lines?: { productId: number; name: string; quantity: number; unitPrice: string }[] };
export async function request<T>(path: string, method = 'GET', body?: unknown): Promise<T> {
  const headers: Record<string, string> = { 'Content-Type': 'application/json' };
  if (method !== 'GET') {
    const result = await fetch('/api/auth/csrf', { credentials: 'same-origin', cache: 'no-store' });
    if (!result.ok) throw new Error('Could not establish a secure session. Reload and try again.');
    const csrf = await result.json(); headers[csrf.headerName] = csrf.token;
  }
  const response = await fetch(path, { method, headers, credentials: 'same-origin', cache: 'no-store', body: body === undefined ? undefined : JSON.stringify(body) });
  if (!response.ok) {
    const error = await response.json().catch(() => null);
    throw new Error(error?.detail || (response.status === 403 ? 'Sign in with the required account, then try again.' : 'Request failed. Please try again.'));
  }
  const text = await response.text(); return text ? JSON.parse(text) as T : undefined as T;
}
export function readCart(): Item[] {
  try {
    const value: unknown = JSON.parse(localStorage.getItem('north-cart') || '[]');
    if (!Array.isArray(value)) return [];
    const seen = new Set<number>();
    return value.filter((line): line is Item => line && Number.isSafeInteger(line.productId) && line.productId > 0 && Number.isInteger(line.quantity) && line.quantity > 0 && line.quantity <= 99 && !seen.has(line.productId) && !!seen.add(line.productId)).slice(0, 50);
  } catch { return []; }
}
export function cents(price: string): bigint {
  if (!/^\d+\.\d{2}$/.test(price)) throw new Error('Invalid price');
  return BigInt(price.replace('.', ''));
}
export function decimal(value: bigint) { return `${value / 100n}.${(value % 100n).toString().padStart(2, '0')}`; }
const ShopContext = createContext<{ items: Item[]; setItems: (items: Item[]) => void; identity?: Identity; refresh: () => void; error: string }>({ items: [], setItems: () => {}, refresh: () => {}, error: '' });
export function ShopProvider({ children }: { children: ReactNode }) {
  const [items, update] = useState<Item[]>(readCart);
  const [identity, setIdentity] = useState<Identity>();
  const [error, setError] = useState('');
  function refresh() { void request<Identity>('/api/auth/me').then(value => { setIdentity(value); setError(''); }).catch(e => setError(e.message)); }
  useEffect(refresh, []);
  function setItems(next: Item[]) {
    update(next);
    try { localStorage.setItem('north-cart', JSON.stringify(next)); localStorage.removeItem('north-checkout'); } catch { setError('Browser storage is unavailable. Keep this page open to preserve your cart.'); }
  }
  return <ShopContext.Provider value={{ items, setItems, identity, refresh, error }}>{children}</ShopContext.Provider>;
}
export function ShopNotice() {
  const { error } = useContext(ShopContext);
  return error ? <p className="wrap error" role="alert">{error}</p> : null;
}
export function ShopNav() {
  const { items, identity } = useContext(ShopContext);
  return <div className="shop-nav"><a href="/cart">Cart ({items.reduce((n, i) => n + i.quantity, 0)})</a><a href="/account">{identity?.customer?.displayName || 'Sign in'}</a>{identity?.customer?.role === 'ADMIN' && <a href="/admin">Admin</a>}</div>;
}
export function AddToCart({ product }: { product: Product }) {
  const { items, setItems } = useContext(ShopContext);
  const [message, setMessage] = useState('');
  return <><button disabled={product.stock === 0} onClick={() => {
    const old = items.find(i => i.productId === product.id);
    if ((old?.quantity || 0) >= Math.min(99, product.stock) || (!old && items.length >= 50)) { setMessage('Cart limit or available stock reached.'); return; }
    setItems(old ? items.map(i => i.productId === product.id ? { ...i, quantity: i.quantity + 1 } : i) : [...items, { productId: product.id, quantity: 1 }]); setMessage('Added to cart.');
  }}>Add to cart</button><p role="status">{message}</p></>;
}
function useAction() {
  const [error, setError] = useState(''); const [busy, setBusy] = useState(false);
  async function run(action: () => Promise<void>) { setError(''); setBusy(true); try { await action(); } catch (e) { setError(e instanceof Error ? e.message : 'Request failed.'); } finally { setBusy(false); } }
  return { error, busy, run };
}
function Delivery({ customer }: { customer?: Customer }) {
  return <><label>Recipient<input name="recipient" required maxLength={120} defaultValue={customer?.recipient} autoComplete="shipping name" /></label><label>Delivery address<textarea name="address" required maxLength={500} defaultValue={customer?.address} autoComplete="shipping street-address" /></label></>;
}
function Account() {
  const { identity, refresh, error } = useContext(ShopContext); const action = useAction();
  if (!identity) return <p role="status">{error || 'Loading account…'}</p>;
  if (!identity.authenticated) return <><h1>Your account</h1>{new URLSearchParams(location.search).get('login') === 'failed' && <p role="alert">Google sign-in failed. Please try again. Error code: {new URLSearchParams(location.search).get('reason') || 'unavailable'}</p>}{identity.loginAvailable ? <a className="button" href="/oauth2/authorization/google">Continue with Google</a> : <p>Google sign-in needs to be configured for this installation.</p>}</>;
  return <><h1>Your account</h1><p>{identity.customer?.email}</p><form onSubmit={e => { e.preventDefault(); const data = new FormData(e.currentTarget); void action.run(async () => { await request('/api/account', 'PUT', Object.fromEntries(data)); refresh(); }); }}>
    <label>Display name<input name="displayName" required maxLength={120} defaultValue={identity.customer?.displayName} /></label><Delivery customer={identity.customer} /><button disabled={action.busy}>Save profile</button>
  </form><p role="alert">{action.error}</p><a href="/orders">Your orders</a><button disabled={action.busy} onClick={() => void action.run(async () => { await request('/api/auth/logout', 'POST'); refresh(); })}>Sign out</button></>;
}
function Cart() {
  const { items, setItems, identity } = useContext(ShopContext);
  const [products, setProducts] = useState<Product[]>([]); const [loadError, setLoadError] = useState(''); const [loaded, setLoaded] = useState(false);
  const action = useAction(); const signature = items.map(i => i.productId).join(',');
  useEffect(() => { let active = true; setLoaded(false); setLoadError(''); void Promise.all(items.map(i => request<Product>(`/api/products/${i.productId}`))).then(data => { if(active) { setProducts(data); setLoaded(true); } }).catch(e => { if(active) setLoadError(e.message); }); return () => { active = false; }; }, [signature]);
  const available = loaded && items.every(i => products.some(p => p.id === i.productId && p.stock >= i.quantity));
  const total = products.reduce((n, p) => n + cents(p.price) * BigInt(items.find(i => i.productId === p.id)?.quantity || 0), 0n);
  async function checkout(data: FormData) {
    const payload = { recipient: String(data.get('recipient')), address: String(data.get('address')), lines: items };
    const fingerprint = JSON.stringify(payload);
    // Store only a payload hash surrogate (no delivery details) for retry continuity.
    const digest = Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(fingerprint)))).map(v => v.toString(16).padStart(2, '0')).join('');
    let previous: { digest: string; key: string } | null = null;
    try { previous = JSON.parse(localStorage.getItem('north-checkout') || 'null'); } catch { /* fresh */ }
    const requestKey = previous?.digest === digest ? previous.key : crypto.randomUUID();
    localStorage.setItem('north-checkout', JSON.stringify({ digest, key: requestKey }));
    const order = await request<Order>('/api/orders', 'POST', { ...payload, requestKey });
    setItems([]); navigate(`/orders/${order.id}`);
  }
  return <><h1>Your cart</h1><p>Demonstration orders only. No payment is collected.</p>{!items.length && <p>Your cart is empty. <a href="/">Browse products</a></p>}
    <p role="alert">{loadError}</p>{items.map(item => { const product = products.find(p => p.id === item.productId); return <div className="cart-line" key={item.productId}><a href={`/products/${item.productId}`}>{product?.name || `Product ${item.productId}`}</a><label>Quantity<input type="number" min="1" max="99" value={item.quantity} onChange={e => { const q = Number(e.target.value); if(Number.isInteger(q) && q >= 1 && q <= 99) setItems(items.map(i => i.productId === item.productId ? { ...i, quantity: q } : i)); }} /></label><span>{product && money(decimal(cents(product.price) * BigInt(item.quantity)))}</span><button onClick={() => setItems(items.filter(i => i.productId !== item.productId))}>Remove</button>{product && item.quantity > product.stock && <p role="alert">Only {product.stock} available.</p>}</div>; })}
    {!!items.length && <><p>Total: {loaded ? `${money(decimal(total))} NZD` : 'Loading prices…'}</p>{identity?.authenticated ? <form onSubmit={e => { e.preventDefault(); const data = new FormData(e.currentTarget); void action.run(() => checkout(data)); }}><Delivery customer={identity.customer} /><button disabled={action.busy || !available}>Place demonstration order</button></form> : <a href="/account">Sign in before checkout</a>}<p role="alert">{action.error}</p></>}
  </>;
}
function OrderView({ order }: { order: Order }) { return <><h2>Order #{order.id}</h2><p>{order.status} · {order.total} {order.currency}</p><p>{new Date(order.createdAt).toLocaleString()}</p><p>{order.recipient}</p><p className="address">{order.address}</p>{order.lines?.map(line => <p key={line.productId}>{line.name} × {line.quantity} · {line.unitPrice} each</p>)}</>; }
function History({ id, admin = false }: { id?: string; admin?: boolean }) {
  const [orders, setOrders] = useState<Order[]>([]); const [page, setPage] = useState(0); const [version, setVersion] = useState(0); const action = useAction();
  const base = admin ? '/api/admin/orders' : '/api/orders';
  useEffect(() => { void action.run(async () => { const result = await request<Order | Order[]>(`${base}${id ? `/${id}` : `?page=${page}`}`); setOrders(Array.isArray(result) ? result : [result]); }); }, [base, id, page, version]);
  return <><h1>{admin ? 'Manage orders' : 'Your orders'}</h1><p>Placed orders can be cancelled. Shipped and cancelled orders are final.</p><p role="alert">{action.error}</p>{!action.busy && !orders.length && <p>No orders found.</p>}{orders.map(order => <article key={order.id}><OrderView order={order} />{!id && <a href={`/${admin ? 'admin/' : ''}orders/${order.id}`}>View details</a>}{order.status === 'PLACED' && <><button disabled={action.busy} onClick={() => void action.run(async () => { await request(`${base}/${order.id}${admin ? '/status' : '/cancel'}`, admin ? 'PUT' : 'POST', admin ? { status: 'CANCELLED' } : undefined); setVersion(v => v + 1); })}>Cancel order</button>{admin && <button disabled={action.busy} onClick={() => void action.run(async () => { await request(`${base}/${order.id}/status`, 'PUT', { status: 'SHIPPED' }); setVersion(v => v + 1); })}>Mark shipped</button>}</>}</article>)}{!id && <div><button disabled={!page || action.busy} onClick={() => setPage(p => p - 1)}>Previous</button><span> Page {page + 1} </span><button disabled={orders.length < 25 || action.busy} onClick={() => setPage(p => p + 1)}>Next</button></div>}</>;
}
type AdminProduct = { id?: number; name: string; description: string; price: string; stock: number; imagePath: string; categoryId: number; expectedStock?: number };
type Category = { id: number; name: string };
const emptyProduct: AdminProduct = { name: '', description: '', price: '0.00', stock: 0, imagePath: '/assets/mug.svg', categoryId: 1 };
function Admin() {
  const [products, setProducts] = useState<AdminProduct[]>([]); const [categories, setCategories] = useState<Category[]>([]);
  const [editing, setEditing] = useState<AdminProduct>(emptyProduct); const [page, setPage] = useState(0); const [version, setVersion] = useState(0); const action = useAction();
  function reload() { setVersion(v => v + 1); }
  useEffect(() => { void action.run(async () => { const [p, c] = await Promise.all([request<AdminProduct[]>(`/api/admin/products?page=${page}`), request<Category[]>('/api/categories')]); setProducts(p); setCategories(c); }); }, [page, version]);
  function submit(event: FormEvent<HTMLFormElement>) { event.preventDefault(); void action.run(async () => { const { id, ...input } = editing; await request(`/api/admin/products${id ? `/${id}` : ''}`, id ? 'PUT' : 'POST', input); setEditing(emptyProduct); reload(); }); }
  return <><h1>Administration</h1><a href="/admin/orders">Manage orders</a><p role="alert">{action.error}</p>
    <h2>Products and stock</h2><p>Stock edits set the current available quantity. Products used by orders cannot be deleted.</p>
    {products.map(p => <div className="cart-line" key={p.id}><span>{p.name} · {p.price} · stock {p.stock}</span><button onClick={() => setEditing({ ...p, expectedStock: p.stock })}>Edit</button><button disabled={action.busy} onClick={() => void action.run(async () => { await request(`/api/admin/products/${p.id}`, 'DELETE'); reload(); })}>Delete</button></div>)}
    <button disabled={!page || action.busy} onClick={() => setPage(p => p - 1)}>Previous</button><span> Page {page + 1} </span><button disabled={products.length < 25 || action.busy} onClick={() => setPage(p => p + 1)}>Next</button>
    <h2>{editing.id ? `Edit product #${editing.id}` : 'Add product'}</h2><form onSubmit={submit}>
      <label>Name<input required maxLength={120} value={editing.name} onChange={e => setEditing({ ...editing, name: e.target.value })} /></label>
      <label>Description<textarea required maxLength={2000} value={editing.description} onChange={e => setEditing({ ...editing, description: e.target.value })} /></label>
      <label>Price (NZD)<input required type="number" min="0" max="9999999999.99" step="0.01" value={editing.price} onChange={e => setEditing({ ...editing, price: e.target.value })} /></label>
      <label>Available stock<input required type="number" min="0" max="1000000" value={editing.stock} onChange={e => setEditing({ ...editing, stock: Number(e.target.value) })} /></label>
      <label>Bundled image path<input required maxLength={200} pattern="/assets/[a-zA-Z0-9/_.\-]+" value={editing.imagePath} onChange={e => setEditing({ ...editing, imagePath: e.target.value })} /></label>
      <label>Category<select value={editing.categoryId} onChange={e => setEditing({ ...editing, categoryId: Number(e.target.value) })}>{categories.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}</select></label>
      <button disabled={action.busy}>Save product</button><button type="button" onClick={() => setEditing(emptyProduct)}>New product</button>
    </form><h2>Categories</h2>{categories.map(category => <form key={category.id} onSubmit={e => { e.preventDefault(); const name = new FormData(e.currentTarget).get('name'); void action.run(async () => { await request(`/api/admin/categories/${category.id}`, 'PUT', { name }); reload(); }); }}><label>Category name<input name="name" required maxLength={80} defaultValue={category.name} /></label><button disabled={action.busy}>Rename</button><button type="button" disabled={action.busy} onClick={() => void action.run(async () => { await request(`/api/admin/categories/${category.id}`, 'DELETE'); reload(); })}>Delete</button></form>)}
    <form onSubmit={e => { e.preventDefault(); const form = e.currentTarget; const name = new FormData(form).get('name'); void action.run(async () => { await request('/api/admin/categories', 'POST', { name }); form.reset(); reload(); }); }}><label>New category<input name="name" required maxLength={80} /></label><button disabled={action.busy}>Add category</button></form>
  </>;
}
export function ShopPage({ path }: { path: string }) {
  const { identity } = useContext(ShopContext);
  const route = path.replace(/^\//, '').split('?')[0];
  if (route === 'cart') return <section className="wrap shop-page"><Cart /></section>;
  if (route === 'account') return <section className="wrap shop-page"><Account /></section>;
  if (!identity?.authenticated) return <section className="wrap shop-page"><p><a href="/account">Sign in</a> to view this page.</p></section>;
  if (route.startsWith('admin') && identity.customer?.role !== 'ADMIN') return <section className="wrap shop-page"><p>Administrator access required.</p></section>;
  const match = /^(admin\/)?orders(?:\/(\d+))?$/.exec(route);
  return <section className="wrap shop-page">{match ? <History key={route} id={match[2]} admin={!!match[1]} /> : <Admin />}</section>;
}
