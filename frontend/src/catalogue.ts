export interface Category {
  id: number;
  name: string;
}
export interface Product {
  id: number;
  name: string;
  description: string;
  price: string;
  currency: string;
  stock: number;
  imagePath: string;
  category: Category;
}
export interface ProductPage {
  items: Product[];
  page: number;
  size: number;
  totalItems: number;
  totalPages: number;
}
export interface Filters {
  query: string;
  categoryId: number | null;
  page: number;
}
export type Route = { kind: 'catalogue'; filters: Filters } | { kind: 'product'; id: string };
export interface CatalogueApi {
  categories(signal: AbortSignal): Promise<Category[]>;
  products(filters: Filters, signal: AbortSignal): Promise<ProductPage>;
  product(id: string, signal: AbortSignal): Promise<Product>;
}

export function money(amount: string): string {
  if (typeof amount !== 'string' || !/^\d+\.\d{2}$/.test(amount)) return '';
  const [whole, cents] = amount.split('.');
  return whole.replace(/\B(?=(\d{3})+(?!\d))/g, ',') + '.' + cents + ':-';
}

export function parseRoute(hash: string): Route {
  // Accept legacy hash bookmarks as well as clean paths.
  const url = new URL(hash.replace(/^#!?/, '') || '/', 'https://local.invalid');
  const match = /^\/products\/([^/]+)$/.exec(url.pathname);
  if (match) return { kind: 'product', id: match[1] };
  const category = Number(url.searchParams.get('categoryId'));
  const page = Number(url.searchParams.get('page'));
  return {
    kind: 'catalogue',
    filters: {
      query: (url.searchParams.get('q') || '').slice(0, 120),
      categoryId: Number.isSafeInteger(category) && category > 0 ? category : null,
      page: Number.isSafeInteger(page) && page >= 0 && page <= 10000 ? page : 0,
    },
  };
}

export function catalogueHref(filters: Filters): string {
  const params = new URLSearchParams();
  if (filters.query.trim()) params.set('q', filters.query.trim().slice(0, 120));
  if (filters.categoryId) params.set('categoryId', String(filters.categoryId));
  if (filters.page) params.set('page', String(filters.page));
  return '/' + (params.size ? '?' + params : '');
}

export class ApiError extends Error {
  constructor(public status: number) {
    super(`Catalogue request failed (${status})`);
  }
}

export function createApi(fetcher: typeof fetch = fetch): CatalogueApi {
  async function get<T>(url: string, signal: AbortSignal): Promise<T> {
    const response = await fetcher(url, {
      signal,
      credentials: 'same-origin',
      headers: { Accept: 'application/json' },
    });
    if (!response.ok) throw new ApiError(response.status);
    return response.json() as Promise<T>;
  }
  return {
    categories: (signal) => get<Category[]>('/api/categories', signal),
    products: (filters, signal) => {
      const params = new URLSearchParams({ q: filters.query, page: String(filters.page), size: '6' });
      if (filters.categoryId) params.set('categoryId', String(filters.categoryId));
      return get<ProductPage>('/api/products?' + params, signal);
    },
    product: (id, signal) => get<Product>('/api/products/' + encodeURIComponent(id), signal),
  };
}

export interface LoadState<T> {
  loading: boolean;
  data?: T;
  error: string;
}
// Shared by React views. Cancellation and the generation check also cover late mock/server responses.
export function createLoader<T>(changed: (state: LoadState<T>) => void) {
  let generation = 0;
  let active: AbortController | undefined;
  return {
    async load(request: (signal: AbortSignal) => Promise<T>, errorMessage: (error: unknown) => string) {
      const current = ++generation;
      active?.abort();
      active = new AbortController();
      changed({ loading: true, error: '' });
      try {
        const data = await request(active.signal);
        if (current === generation) changed({ loading: false, data, error: '' });
      } catch (error) {
        if (current === generation) changed({ loading: false, error: errorMessage(error) });
      }
    },
    cancel() {
      generation++;
      active?.abort();
    },
  };
}
