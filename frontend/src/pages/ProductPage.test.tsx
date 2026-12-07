import { screen } from '@testing-library/react';
import { describe, expect, test } from 'vitest';
import { mug } from '../test/fixtures';
import { fakeBackend, problem } from '../test/fakeBackend';
import { renderApp } from '../test/renderApp';

describe('ProductPage', () => {
  test('keeps sold-out products visible but cannot add them to the cart', async () => {
    fakeBackend({ 'GET /api/products/1': { ...mug, stock: 0 } });
    renderApp('/products/1');
    expect(await screen.findByRole('heading', { name: 'Harbour ceramic mug' })).toBeDefined();
    expect(screen.getByText('Currently out of stock').className).toContain('sold-out');
    expect(screen.getByRole('button', { name: 'Add to cart' })).toHaveProperty('disabled', true);
  });

  test('explains when a product does not exist', async () => {
    fakeBackend({ 'GET /api/products/999': problem(404, 'Product not found') });
    renderApp('/products/999');
    expect(await screen.findByText('This product could not be found.')).toBeDefined();
  });
});
