import { describe, expect, test } from 'vitest';
import { mug } from '../test/fixtures';
import { fakeBackend, problem } from '../test/fakeBackend';
import { ApiError } from './client';
import { getProduct, getProducts } from './products';

describe('product API', () => {
  test('sends the filters and keeps prices as exact strings', async () => {
    const path = '/api/products?q=mug+%26+tea&page=2&size=6&categoryId=1';
    const { fetch } = fakeBackend({ [`GET ${path}`]: { items: [mug], totalItems: 1, totalPages: 1 } });
    const signal = new AbortController().signal;
    const page = await getProducts({ query: 'mug & tea', categoryId: 1, page: 2 }, signal);
    expect(page.items[0].price).toBe('24.90');
    expect(fetch).toHaveBeenCalledWith(path, expect.objectContaining({ signal, credentials: 'same-origin' }));
  });

  test('a product id cannot change the request path, and errors carry the HTTP status', async () => {
    const { calls } = fakeBackend({ 'GET /api/products/..%2Fadmin%3Fx': problem(404, 'Product not found') });
    const failure = await getProduct('../admin?x').catch((error: unknown) => error);
    expect(failure).toBeInstanceOf(ApiError);
    expect((failure as ApiError).status).toBe(404);
    expect(calls[0].path).toBe('/api/products/..%2Fadmin%3Fx');
  });
});
