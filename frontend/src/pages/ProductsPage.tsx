import { useCallback, useState } from 'react';
import type { FormEvent } from 'react';
import { useLocation, useNavigate, useSearchParams } from 'react-router';
import { getCategories, getProducts } from '../api/products';
import type { ProductFilters } from '../api/products';
import type { Category } from '../api/types';
import { ProductRow } from '../components/ProductRow';
import { useLoad } from '../hooks';

const MAX_QUERY = 120;
const MAX_PAGE = 10000;

/** Reads the filters from the address bar; invalid values fall back to the defaults. */
export function readFilters(params: URLSearchParams): ProductFilters {
  const categoryId = Number(params.get('categoryId'));
  const page = Number(params.get('page'));
  return {
    query: (params.get('q') || '').slice(0, MAX_QUERY),
    categoryId: Number.isSafeInteger(categoryId) && categoryId > 0 ? categoryId : null,
    page: Number.isSafeInteger(page) && page >= 0 && page <= MAX_PAGE ? page : 0,
  };
}

/** The shareable address for a set of filters, such as /?q=mug&page=1. */
export function productsHref(filters: ProductFilters): string {
  const params = new URLSearchParams();
  const query = filters.query.trim().slice(0, MAX_QUERY);
  if (query) params.set('q', query);
  if (filters.categoryId) params.set('categoryId', String(filters.categoryId));
  if (filters.page) params.set('page', String(filters.page));
  return params.size ? `/?${params}` : '/';
}

export function ProductsPage() {
  const [params] = useSearchParams();
  const location = useLocation();
  const navigate = useNavigate();
  const filters = readFilters(params);
  const { query, categoryId, page } = filters;

  const load = useCallback(
    async (signal: AbortSignal) => {
      const [categories, products] = await Promise.all([
        getCategories(signal),
        getProducts({ query, categoryId, page }, signal),
      ]);
      return { categories, products };
    },
    [query, categoryId, page],
  );
  const { loading, data, error, reload } = useLoad(load);
  const results = data?.products;

  function show(next: ProductFilters) {
    const href = productsHref(next);
    if (href === location.pathname + location.search) reload();
    else void navigate(href);
  }
  const showAll = () => show({ query: '', categoryId: null, page: 0 });

  return (
    <section className="catalogue wrap" aria-label="Products">
      <p className="eyebrow collection-label">THE COLLECTION</p>
      <FilterForm key={query} filters={filters} categories={data?.categories ?? []} onChange={show} />
      <div className="results-heading">
        <p aria-live="polite">
          {loading
            ? 'Loading collection…'
            : results
              ? `${results.totalItems} ${results.totalItems === 1 ? 'product' : 'products'}`
              : ''}
        </p>
        {(query || categoryId || page > 0) && (
          <button className="text-button" type="button" onClick={showAll}>
            Clear filters
          </button>
        )}
      </div>
      {loading && (
        <div className="state" role="status">
          Finding your everyday favourites…
        </div>
      )}
      {error !== undefined && (
        <div className="state error" role="alert">
          <h3>Something went wrong</h3>
          <p>We could not load the catalogue. Please try again.</p>
          <button type="button" onClick={reload}>
            Try again
          </button>
        </div>
      )}
      {results && (
        <>
          {results.items.length === 0 && (
            <div className="state">
              <h3>No products here just yet</h3>
              <p>Try another search or browse the full collection.</p>
              <button type="button" onClick={showAll}>
                Show all products
              </button>
            </div>
          )}
          {results.items.map((product) => (
            <ProductRow key={product.id} product={product} />
          ))}
          {(results.totalPages > 1 || page > 0) && (
            <nav className="pagination" aria-label="Product pages">
              <button
                type="button"
                disabled={page === 0}
                onClick={() => show({ ...filters, page: page - 1 })}
              >
                Previous
              </button>
              <span>
                Page {page + 1}
                {results.totalPages > 0 ? ` of ${results.totalPages}` : ''}
              </span>
              <button
                type="button"
                disabled={page + 1 >= results.totalPages}
                onClick={() => show({ ...filters, page: page + 1 })}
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

interface FilterFormProps {
  filters: ProductFilters;
  categories: Category[];
  onChange: (filters: ProductFilters) => void;
}

/** Search box and category list. A new search in the address bar remounts it with that text. */
function FilterForm({ filters, categories, onChange }: FilterFormProps) {
  const [query, setQuery] = useState(filters.query);

  function submit(event: FormEvent) {
    event.preventDefault();
    onChange({ ...filters, query, page: 0 });
  }

  return (
    <form className="filters" onSubmit={submit} aria-label="Filter products">
      <div className="field category-field">
        <label htmlFor="category">Category</label>
        <select
          id="category"
          value={filters.categoryId ?? ''}
          onChange={(event) =>
            onChange({ query, categoryId: event.target.value ? Number(event.target.value) : null, page: 0 })
          }
        >
          <option value="">All categories</option>
          {categories.map((category) => (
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
            maxLength={MAX_QUERY}
            value={query}
            onChange={(event) => setQuery(event.target.value)}
          />
          <button type="submit">Search</button>
        </div>
      </div>
    </form>
  );
}
