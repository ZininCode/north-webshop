import { fireEvent, screen } from '@testing-library/react';
import { describe, expect, test } from 'vitest';
import { mug } from '../test/fixtures';
import { fakeBackend, Reply } from '../test/fakeBackend';
import { renderApp } from '../test/renderApp';
import { productsHref, readFilters } from './ProductsPage';

const firstPage = 'GET /api/products?q=&page=0&size=6';
const filters = { query: '', categoryId: null, page: 0 };

describe('product filters in the address bar', () => {
  test('restore search, category and page', () => {
    expect(readFilters(new URLSearchParams('q=blue%20mug&categoryId=1&page=2'))).toEqual({
      query: 'blue mug',
      categoryId: 1,
      page: 2,
    });
  });

  test('ignore invalid values and limit long searches', () => {
    expect(readFilters(new URLSearchParams('page=-2&categoryId=invalid'))).toEqual(filters);
    expect(readFilters(new URLSearchParams('page=10001')).page).toBe(0);
    expect(readFilters(new URLSearchParams('q=' + 'a'.repeat(121))).query).toHaveLength(120);
  });

  test('trim and encode the search and leave out defaults', () => {
    expect(productsHref({ query: '  mug & tea  ', categoryId: 1, page: 0 })).toBe(
      '/?q=mug+%26+tea&categoryId=1',
    );
    expect(productsHref(filters)).toBe('/');
    expect(productsHref({ ...filters, page: 1 })).toBe('/?page=1');
  });
});

describe('ProductsPage', () => {
  test('shows loading, then an error with a working retry and no stale products', async () => {
    let attempts = 0;
    fakeBackend({
      'GET /api/categories': [],
      [firstPage]: () => (++attempts === 1 ? new Reply(503) : { items: [mug], totalItems: 1, totalPages: 1 }),
    });
    renderApp('/');
    expect(screen.getByRole('status').textContent).toMatch(/Finding/);
    expect(await screen.findByRole('alert')).toBeDefined();
    expect(screen.queryByText('Harbour ceramic mug')).toBeNull();
    fireEvent.click(screen.getByRole('button', { name: 'Try again' }));
    expect(await screen.findByText('Harbour ceramic mug')).toBeDefined();
  });

  test('empty results keep the search and category controls and offer a reset', async () => {
    fakeBackend({
      'GET /api/categories': [mug.category],
      [firstPage]: { items: [], page: 0, size: 6, totalItems: 0, totalPages: 0 },
    });
    renderApp('/');
    expect(await screen.findByText('No products here just yet')).toBeDefined();
    expect(screen.getByRole('button', { name: 'Show all products' })).toBeDefined();
    expect(screen.getByRole('searchbox', { name: 'Search products' })).toBeDefined();
    expect(screen.getByRole('combobox', { name: 'Category' })).toBeDefined();
    expect(screen.getByText('THE COLLECTION')).toBeDefined();
  });

  test('shows the product count and pages, with Previous disabled on the first page', async () => {
    fakeBackend({
      'GET /api/categories': [],
      [firstPage]: { items: [mug], page: 0, size: 6, totalItems: 7, totalPages: 2 },
    });
    renderApp('/');
    expect(await screen.findByText('7 products')).toBeDefined();
    expect(screen.getByRole('button', { name: 'Previous' })).toHaveProperty('disabled', true);
    expect(screen.getByText('Page 1 of 2')).toBeDefined();
  });
});
