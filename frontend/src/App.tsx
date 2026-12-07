import { currentPath, navigate as navigateTo, installNavigation } from './navigation';
import { AddToCart, ShopNav, ShopNotice, ShopPage, ShopProvider } from './shop';
import { useEffect, useMemo, useState } from 'react';
import type { FormEvent } from 'react';
import { ApiError, catalogueHref, createApi, createLoader, money, parseRoute } from './catalogue';
import type { CatalogueApi, Category, Filters, LoadState, Product, ProductPage } from './catalogue';

const api = createApi();

function useResource<T>(
  request: (signal: AbortSignal) => Promise<T>,
  errorMessage: (error: unknown) => string,
) {
  const [state, setState] = useState<LoadState<T>>({ loading: true, error: '' });
  const [retry, setRetry] = useState(0);
  const loader = useMemo(() => createLoader<T>(setState), []);
  useEffect(() => {
    void loader.load(request, errorMessage);
    return () => loader.cancel();
  }, [loader, request, errorMessage, retry]);
  return { ...state, reload: () => setRetry((value) => value + 1) };
}

const catalogueError = () => 'We could not load the catalogue. Please try again.';
const productError = (error: unknown) =>
  error instanceof ApiError && [400, 404].includes(error.status)
    ? 'This product could not be found.'
    : 'We could not load this product. Please try again.';

export function Stock({ stock }: { stock: number }) {
  return (
    <p className={'stock' + (stock === 0 ? ' sold-out' : '')}>
      {stock > 0 ? `${stock} in stock` : 'Currently out of stock'}
    </p>
  );
}

export function ProductRow({ product }: { product: Product }) {
  const href = `/products/${product.id}`;
  return (
    <article className="product-row">
      <a className="product-picture" href={href} tabIndex={-1} aria-hidden="true">
        <img src={product.imagePath} alt="" width="260" height="220" loading="lazy" />
      </a>
      <div className="product-info">
        <p className="eyebrow">{product.category.name}</p>
        <h3>
          <a href={href}>{product.name}</a>
        </h3>
        <p className="description">{product.description}</p>
        <Stock stock={product.stock} />
      </div>
      <div className="product-action">
        <p className="price">{money(product.price)}</p>
        <a className="button secondary" href={href}>
          View product
        </a>
      </div>
    </article>
  );
}

interface CatalogueViewProps {
  state: LoadState<{ categories: Category[]; products: ProductPage }>;
  filters: Filters;
  query: string;
  setQuery: (query: string) => void;
  navigate: (filters: Filters) => void;
  retry: () => void;
}

export function CatalogueView({ state, filters, query, setQuery, navigate, retry }: CatalogueViewProps) {
  const page = state.data?.products;
  function submit(event: FormEvent) {
    event.preventDefault();
    navigate({ ...filters, query, page: 0 });
  }
  function clear() {
    setQuery('');
    navigate({ query: '', categoryId: null, page: 0 });
  }
  return (
    <section className="catalogue wrap" aria-label="Product catalogue">
      <p className="eyebrow collection-label">THE COLLECTION</p>
      <form className="filters" onSubmit={submit} aria-label="Filter catalogue">
        <div className="field category-field">
          <label htmlFor="category">Category</label>
          <select
            id="category"
            value={filters.categoryId ?? ''}
            onChange={(event) =>
              navigate({
                query,
                categoryId: event.target.value ? Number(event.target.value) : null,
                page: 0,
              })
            }
          >
            <option value="">All categories</option>
            {(state.data?.categories || []).map((category) => (
              <option key={category.id} value={category.id}>
                {category.name}
              </option>
            ))}
          </select>
        </div>
        <div className="field search-field">
          <div className="search-controls">
            <input
              id="search"
              type="search"
              aria-label="Search products"
              placeholder="Search products…"
              maxLength={120}
              value={query}
              onChange={(event) => setQuery(event.target.value)}
            />
            <button type="submit">Search</button>
          </div>
        </div>
      </form>
      <div className="results-heading">
        <p aria-live="polite">
          {state.loading
            ? 'Loading collection…'
            : page
              ? `${page.totalItems} ${page.totalItems === 1 ? 'product' : 'products'}`
              : ''}
        </p>
        {(query || filters.categoryId || filters.page > 0) && (
          <button className="text-button" type="button" onClick={clear}>
            Clear filters
          </button>
        )}
      </div>
      {state.loading && (
        <div className="state" role="status">
          Finding your everyday favourites…
        </div>
      )}
      {state.error && (
        <div className="state error" role="alert">
          <h3>Something went wrong</h3>
          <p>{state.error}</p>
          <button type="button" onClick={retry}>
            Try again
          </button>
        </div>
      )}
      {!state.loading && !state.error && page && (
        <>
          {!page.items.length && (
            <div className="state">
              <h3>No products here just yet</h3>
              <p>Try another search or browse the full collection.</p>
              <button type="button" onClick={clear}>
                Show all products
              </button>
            </div>
          )}
          {page.items.map((product) => (
            <ProductRow key={product.id} product={product} />
          ))}
          {(page.totalPages > 1 || filters.page > 0) && (
            <nav className="pagination" aria-label="Catalogue pages">
              <button
                type="button"
                disabled={filters.page === 0}
                onClick={() => navigate({ ...filters, page: filters.page - 1 })}
              >
                Previous
              </button>
              <span>
                Page {filters.page + 1}
                {page.totalPages > 0 ? ` of ${page.totalPages}` : ''}
              </span>
              <button
                type="button"
                disabled={filters.page + 1 >= page.totalPages}
                onClick={() => navigate({ ...filters, page: filters.page + 1 })}
              >
                Next
              </button>
            </nav>
          )}
        </>
      )}
    </section>
  );
}

function Catalogue({ filters, client }: { filters: Filters; client: CatalogueApi }) {
  const [query, setQuery] = useState(filters.query);
  const request = useMemo(
    () => async (signal: AbortSignal) => {
      const [categories, products] = await Promise.all([
        client.categories(signal),
        client.products(filters, signal),
      ]);
      return { categories, products };
    },
    [client, filters.query, filters.categoryId, filters.page],
  );
  const state = useResource(request, catalogueError);
  function navigate(next: Filters) {
    const path = catalogueHref(next);
    if (currentPath() === path) state.reload();
    else navigateTo(path);
  }
  return (
    <CatalogueView
      state={state}
      filters={filters}
      query={query}
      setQuery={setQuery}
      navigate={navigate}
      retry={state.reload}
    />
  );
}

export function ProductView({ product }: { product: Product }) {
  return (
    <article className="product-detail">
      <div className="detail-picture">
        <img src={product.imagePath} alt={product.name} width="520" height="440" />
      </div>
      <div className="detail-info">
        <p className="eyebrow">{product.category.name}</p>
        <h1>{product.name}</h1>
        <p className="price">{money(product.price)}</p>
        <p className="description">{product.description}</p>
        <Stock stock={product.stock} />
        <AddToCart product={product} />
        <div className="preview-note">
          <strong>A first look at the collection</strong>
          <p>
            Synthetic products for a learning project. Demonstration orders only; no payment is collected.
          </p>
        </div>
      </div>
    </article>
  );
}

function ProductDetail({ id, client }: { id: string; client: CatalogueApi }) {
  const request = useMemo(() => (signal: AbortSignal) => client.product(id, signal), [id, client]);
  const state = useResource(request, productError);
  return (
    <section className="wrap detail-wrap">
      <a className="back-link" href="/">
        Back to catalogue
      </a>
      {state.loading && (
        <p className="state" role="status">
          Loading product…
        </p>
      )}
      {state.error && (
        <div className="state error" role="alert">
          <h1>Product unavailable</h1>
          <p>{state.error}</p>
          <button type="button" onClick={state.reload}>
            Try again
          </button>
        </div>
      )}
      {!state.loading && !state.error && state.data && <ProductView product={state.data} />}
    </section>
  );
}

export function App({ client = api }: { client?: CatalogueApi }) {
  const [path, setPath] = useState(currentPath);
  useEffect(
    () =>
      installNavigation(() => {
        setPath(currentPath());
        document.getElementById('main')?.focus();
      }),
    [],
  );
  const route = parseRoute(path);
  return (
    <ShopProvider>
      <a
        className="skip-link"
        href="#main"
        onClick={(event) => {
          event.preventDefault();
          const main = document.getElementById('main');
          main?.focus();
          main?.scrollIntoView();
        }}
      >
        Skip to products
      </a>
      <header className="site-header">
        <nav className="nav-wrap" aria-label="Main navigation">
          <a className="brand" href="/" aria-label="North Trade home">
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
          </a>
          <ShopNav />
          <a className="home-link" href="/" aria-label="Home" title="Home">
            <svg className="home-icon" viewBox="0 0 24 24" aria-hidden="true">
              <path d="M3 10.8 12 3l9 7.8v9.7a.5.5 0 0 1-.5.5H15v-6H9v6H3.5a.5.5 0 0 1-.5-.5v-9.7Z" />
            </svg>
          </a>
        </nav>
      </header>
      <main id="main" tabIndex={-1}>
        <ShopNotice />
        {/^\/(cart|account|orders|admin)(?:[/?]|$)/.test(path) ? (
          <ShopPage path={path} key={path} />
        ) : route.kind === 'product' ? (
          <ProductDetail key={path} id={route.id} client={client} />
        ) : (
          <Catalogue key={path} filters={route.filters} client={client} />
        )}
      </main>
      <footer>
        <span>NORTH TRADE · Edition 2</span>
        <p>
          Synthetic products for a webshop learning project. Demonstration orders only. No payment is
          collected.
        </p>
      </footer>
    </ShopProvider>
  );
}
