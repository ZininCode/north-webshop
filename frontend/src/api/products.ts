import { request } from './client';
import type { Category, Page, Product } from './types';

export interface ProductFilters {
  query: string;
  categoryId: number | null;
  page: number;
}

export const PRODUCTS_PER_PAGE = 6;

export function getProducts(filters: ProductFilters, signal?: AbortSignal): Promise<Page<Product>> {
  const params = new URLSearchParams({
    q: filters.query,
    page: String(filters.page),
    size: String(PRODUCTS_PER_PAGE),
  });
  if (filters.categoryId) {
    params.set('categoryId', String(filters.categoryId));
  }
  return request('GET', `/api/products?${params}`, undefined, signal);
}

export function getProduct(id: number | string, signal?: AbortSignal): Promise<Product> {
  return request('GET', `/api/products/${encodeURIComponent(id)}`, undefined, signal);
}

export function getCategories(signal?: AbortSignal): Promise<Category[]> {
  return request('GET', '/api/categories', undefined, signal);
}
