import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router';
import { describe, expect, test } from 'vitest';
import type { Product } from '../api/types';
import { mug } from '../test/fixtures';
import { ProductRow } from './ProductRow';

const renderRow = (product: Product) =>
  render(
    <MemoryRouter>
      <ProductRow product={product} />
    </MemoryRouter>,
  );

describe('ProductRow', () => {
  test('shows the exact price, stock, picture and a link to the product', () => {
    const { container } = renderRow(mug);
    expect(screen.getByText('24.90:-')).toBeDefined();
    expect(screen.getByText('18 in stock')).toBeDefined();
    expect(screen.getByRole('link', { name: 'Harbour ceramic mug' }).getAttribute('href')).toBe(
      '/products/1',
    );
    expect(container.querySelector('img')?.getAttribute('src')).toBe('/assets/mug.svg');
    expect(container.textContent).not.toMatch(/NZD/);
  });

  test('shows product text as text, never as HTML', () => {
    const { container } = renderRow({ ...mug, name: '<script>alert(1)</script>' });
    expect(screen.getByText('<script>alert(1)</script>')).toBeDefined();
    expect(container.querySelector('script')).toBeNull();
  });
});
