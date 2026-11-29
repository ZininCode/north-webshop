import { currentPath, installNavigation, navigate } from '../src/navigation.ts';
import test from 'node:test';
import assert from 'node:assert/strict';
import { renderToStaticMarkup } from 'react-dom/server';
import { ApiError, catalogueHref, createApi, createLoader, money, parseRoute } from '../src/catalogue.ts';
import { CatalogueView, ProductRow, ProductView } from '../src/App.tsx';

const product = { id: 1, name: 'Harbour ceramic mug', description: 'Deep blue ceramic.', price: '24.90',
  currency: 'NZD', stock: 18, imagePath: '/assets/mug.svg', category: { id: 1, name: 'Home & living' } };
const filters = { query: '', categoryId: null, page: 0 };
const noop = () => {};
const view = state => <CatalogueView state={state} filters={filters} query="" setQuery={noop} navigate={noop} retry={noop} />;

test('money preserves cents and the largest schema value without floating point', () => {
  assert.equal(money('24.90'), '24.90:-');
  assert.equal(money('9999999999.99'), '9,999,999,999.99:-');
  assert.equal(money('0.10'), '0.10:-');
  assert.equal(money('<script>'), '');
  assert.equal(money(24.9), '');
});

test('clean catalogue links restore search, category and pagination', () => {
  assert.deepEqual(parseRoute('/?q=blue%20mug&categoryId=1&page=2'), {
    kind: 'catalogue', filters: { query: 'blue mug', categoryId: 1, page: 2 }
  });
  assert.deepEqual(parseRoute('#/products/4'), { kind: 'product', id: '4' });
});

test('invalid URL parameters are normalized and long queries bounded', () => {
  assert.deepEqual(parseRoute('/?page=-2&categoryId=invalid').filters, filters);
  assert.equal(parseRoute('/?page=10001').filters.page, 0);
  assert.equal(parseRoute('/?q=' + 'a'.repeat(121)).filters.query.length, 120);
});

test('filter navigation trims and encodes queries and supports clearing/page reset', () => {
  assert.equal(catalogueHref({ query: '  mug & tea  ', categoryId: 1, page: 0 }), '/?q=mug+%26+tea&categoryId=1');
  assert.equal(catalogueHref(filters), '/');
  assert.equal(catalogueHref({ ...filters, page: 1 }), '/?page=1');
});

test('API requests preserve filters, exact price strings and cancellation signal', async () => {
  const signal = new AbortController().signal;
  const calls = [];
  const api = createApi(async (url, options) => {
    calls.push([url, options]); return { ok: true, json: async () => ({ items: [product], totalItems: 1, totalPages: 1 }) };
  });
  const result = await api.products({ query: 'mug & tea', categoryId: 1, page: 2 }, signal);
  assert.equal(result.items[0].price, '24.90');
  assert.equal(calls[0][0], '/api/products?q=mug+%26+tea&page=2&size=6&categoryId=1');
  assert.equal(calls[0][1].signal, signal);
  assert.equal(calls[0][1].credentials, 'same-origin');
});

test('API errors carry HTTP status and product IDs cannot alter the request path', async () => {
  let url;
  const api = createApi(async value => { url = value; return { ok: false, status: 404 }; });
  await assert.rejects(api.product('../admin?x', new AbortController().signal), error => error instanceof ApiError && error.status === 404);
  assert.equal(url, '/api/products/..%2Fadmin%3Fx');
});

test('loader exposes loading then success', async () => {
  const changes = [];
  const loader = createLoader(value => changes.push(value));
  await loader.load(async () => product, () => 'error');
  assert.deepEqual(changes, [{ loading: true, error: '' }, { loading: false, data: product, error: '' }]);
});

test('loader retry recovers from an API failure', async () => {
  const changes = [];
  const loader = createLoader(value => changes.push(value));
  await loader.load(async () => { throw new ApiError(503); }, () => 'Try again');
  assert.equal(changes.at(-1).error, 'Try again');
  await loader.load(async () => product, () => 'Try again');
  assert.equal(changes.at(-1).error, '');
  assert.equal(changes.at(-1).data, product);
});

test('a late response cannot overwrite a newer request, even if it ignores abort', async () => {
  const changes = [];
  const loader = createLoader(value => changes.push(value));
  let resolveFirst;
  let firstSignal;
  const first = loader.load(signal => {
    firstSignal = signal; return new Promise(resolve => { resolveFirst = resolve; });
  }, () => 'error');
  await loader.load(async () => 'new', () => 'error');
  resolveFirst('old'); await first;
  assert.equal(firstSignal.aborted, true);
  assert.equal(changes.at(-1).data, 'new');
});

test('unmount cancellation prevents notifications after the response arrives', async () => {
  const changes = [];
  const loader = createLoader(value => changes.push(value));
  let resolve;
  const pending = loader.load(() => new Promise(done => { resolve = done; }), () => 'error');
  loader.cancel(); resolve(product); await pending;
  assert.equal(changes.length, 1);
});

test('real React product rendering retains exact price, stock, image and links', () => {
  const html = renderToStaticMarkup(<ProductRow product={product} />);
  assert.match(html, /24\.90:-/);
  assert.match(html, /18 in stock/);
  assert.match(html, /href="\/products\/1"/);
  assert.match(html, /src="\/assets\/mug.svg"/);
  assert.doesNotMatch(html, /NZD|ng-/);
});

test('React escapes catalogue text instead of injecting HTML', () => {
  const html = renderToStaticMarkup(<ProductRow product={{ ...product, name: '<script>alert(1)</script>' }} />);
  assert.match(html, /&lt;script&gt;/);
  assert.doesNotMatch(html, /<script>/);
});

test('detail rendering keeps out-of-stock products visible', () => {
  const html = renderToStaticMarkup(<ProductView product={{ ...product, stock: 0 }} />);
  assert.match(html, /Currently out of stock/);
  assert.match(html, /sold-out/);
  assert.match(html, /Harbour ceramic mug/);
});

test('catalogue renders loading and retry states without stale products', () => {
  assert.match(renderToStaticMarkup(view({ loading: true, error: '' })), /role="status"/);
  const html = renderToStaticMarkup(view({ loading: false, error: 'Unavailable' }));
  assert.match(html, /role="alert"/);
  assert.match(html, /Try again/);
  assert.doesNotMatch(html, /product-row/);
});

test('empty results keep accessible search/category controls and a reset action', () => {
  const html = renderToStaticMarkup(view({ loading: false, error: '', data: {
    categories: [product.category], products: { items: [], totalItems: 0, totalPages: 0 }
  } }));
  assert.match(html, /No products here just yet/);
  assert.match(html, /Show all products/);
  assert.match(html, /aria-label="Search products"/);
  assert.match(html, /for="category"/);
  assert.match(html, /THE COLLECTION/);
});

test('pagination disables previous on first page and renders the item count', () => {
  const html = renderToStaticMarkup(view({ loading: false, error: '', data: {
    categories: [], products: { items: [product], totalItems: 7, totalPages: 2 }
  } }));
  assert.match(html, /7 products/);
  assert.match(html, /disabled="">Previous/);
  assert.match(html, /Page 1 of 2/);
});

// These tests cover cart persistence, exact totals and real request/CSRF sequencing.
// They are not browser interaction tests.
import { readCart, cents, decimal, request } from '../src/shop.tsx';

test('cart restoration retains valid quantities and rejects corrupted or duplicated lines', () => {
  const original = globalThis.localStorage;
  try {
    globalThis.localStorage = { getItem: () => JSON.stringify([{ productId: 1, quantity: 2 }, { productId: 1, quantity: 3 }, { productId: 2, quantity: 0 }, { productId: 3, quantity: 100 }, { productId: 4, quantity: 1 }]) };
    assert.deepEqual(readCart(), [{ productId: 1, quantity: 2 }, { productId: 4, quantity: 1 }]);
    globalThis.localStorage.getItem = () => '{bad json';
    assert.deepEqual(readCart(), []);
    globalThis.localStorage.getItem = () => { throw new Error('blocked'); };
    assert.deepEqual(readCart(), []);
  } finally { globalThis.localStorage = original; }
});

test('cart totals use integer cents for multiple lines and large amounts', () => {
  assert.equal(decimal(cents('24.90') * 3n + cents('79.00')), '153.70');
  assert.equal(decimal(cents('0.10') * 3n), '0.30');
  assert.equal(decimal(cents('9999999999.99') * 99n), '989999999999.01');
  assert.throws(() => cents('1.001'));
});

test('mutations obtain a fresh session CSRF token and send it in the designated header', async () => {
  const original = globalThis.fetch; const calls = [];
  try {
    globalThis.fetch = async (path, options) => {
      calls.push([path, options]);
      return path === '/api/auth/csrf' ? { ok: true, json: async () => ({ headerName: 'X-CSRF-TOKEN', token: 'masked-token' }) } : { ok: true, text: async () => '{"id":123}' };
    };
    assert.deepEqual(await request('/api/orders', 'POST', { lines: [] }), { id: 123 });
    assert.equal(calls[0][0], '/api/auth/csrf');
    assert.equal(calls[1][1].headers['X-CSRF-TOKEN'], 'masked-token');
    assert.equal(calls[1][1].credentials, 'same-origin');
    assert.equal(calls[1][1].body, '{"lines":[]}');
  } finally { globalThis.fetch = original; }
});

test('failed CSRF establishment does not submit checkout and server stock errors are shown', async () => {
  const original = globalThis.fetch; let calls = 0;
  try {
    globalThis.fetch = async () => { calls++; return { ok: false }; };
    await assert.rejects(request('/api/orders', 'POST', {}), /secure session/);
    assert.equal(calls, 1);
    globalThis.fetch = async () => ({ ok: false, status: 409, json: async () => ({ detail: 'Insufficient stock.' }) });
    await assert.rejects(request('/api/orders'), /Insufficient stock/);
  } finally { globalThis.fetch = original; }
});


test('history navigation migrates bookmarks, preserves queries and handles back/forward events', () => {
  const previousWindow = globalThis.window;
  const previousDocument = globalThis.document;
  const previousPopStateEvent = globalThis.PopStateEvent;
  const events = new EventTarget();
  const documentEvents = new EventTarget();
  let url = new URL('http://127.0.0.1:3000/#!/orders/12');
  const entries = [];
  globalThis.window = {
    get location() { return url; },
    history: {
      replaceState(_state, _title, path) { url = new URL(path, url); },
      pushState(_state, _title, path) { entries.push(path); url = new URL(path, url); }
    },
    addEventListener: events.addEventListener.bind(events),
    removeEventListener: events.removeEventListener.bind(events),
    dispatchEvent: events.dispatchEvent.bind(events)
  };
  globalThis.document = documentEvents;
  globalThis.PopStateEvent = Event;
  let changes = 0;
  try {
    const cleanup = installNavigation(() => changes++);
    assert.equal(currentPath(), '/orders/12');
    assert.equal(url.hash, '');
    navigate('/?q=blue&page=2');
    assert.equal(currentPath(), '/?q=blue&page=2');
    assert.deepEqual(entries, ['/?q=blue&page=2']);
    url = new URL('/cart', url);
    events.dispatchEvent(new Event('popstate'));
    assert.equal(currentPath(), '/cart');
    assert.equal(changes, 3);
    cleanup();
    events.dispatchEvent(new Event('popstate'));
    assert.equal(changes, 3);
  } finally {
    globalThis.window = previousWindow;
    globalThis.document = previousDocument;
    globalThis.PopStateEvent = previousPopStateEvent;
  }
});
