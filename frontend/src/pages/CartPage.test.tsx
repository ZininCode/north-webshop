import { fireEvent, screen, waitFor } from '@testing-library/react';
import { describe, expect, test } from 'vitest';
import type { CheckoutRequest } from '../api/types';
import { mug, placedOrder, signedIn } from '../test/fixtures';
import { fakeBackend, problem } from '../test/fakeBackend';
import { renderApp } from '../test/renderApp';

const bottle = { ...mug, id: 2, name: 'Trail bottle', price: '0.10', stock: 1 };

function storeCart(items: { productId: number; quantity: number }[]) {
  localStorage.setItem('north-cart', JSON.stringify(items));
}

describe('CartPage', () => {
  test('totals the cart in exact cents and warns when stock is too low', async () => {
    storeCart([
      { productId: 1, quantity: 3 },
      { productId: 2, quantity: 2 },
    ]);
    fakeBackend({ 'GET /api/auth/me': signedIn, 'GET /api/products/1': mug, 'GET /api/products/2': bottle });
    renderApp('/cart');
    expect(await screen.findByText('Total: 74.90:- NZD')).toBeDefined();
    expect(screen.getByText('74.70:-')).toBeDefined();
    expect(screen.getByText('Only 1 available.')).toBeDefined();
    expect(screen.getByRole('button', { name: 'Place demonstration order' })).toHaveProperty(
      'disabled',
      true,
    );

    fireEvent.click(screen.getAllByRole('button', { name: 'Remove' })[1]);
    expect(await screen.findByText('Total: 74.70:- NZD')).toBeDefined();
    expect(JSON.parse(localStorage.getItem('north-cart')!)).toEqual([{ productId: 1, quantity: 3 }]);
  });

  test('signed-out visitors are asked to sign in before checkout', async () => {
    storeCart([{ productId: 1, quantity: 1 }]);
    fakeBackend({ 'GET /api/products/1': mug });
    renderApp('/cart');
    fireEvent.click(await screen.findByRole('button', { name: 'Sign in before checkout' }));
    expect(await screen.findByRole('dialog', { name: 'Sign in to North Trade' })).toBeDefined();
  });

  test('a retried checkout reuses its key, so the backend can never create two orders', async () => {
    storeCart([{ productId: 1, quantity: 2 }]);
    let attempts = 0;
    const { calls } = fakeBackend({
      'GET /api/auth/me': signedIn,
      'GET /api/products/1': mug,
      'POST /api/orders': () => (++attempts === 1 ? problem(503, 'Service unavailable.') : placedOrder),
      'GET /api/orders/12': placedOrder,
    });
    renderApp('/cart');
    const placeOrder = await screen.findByRole('button', { name: 'Place demonstration order' });
    await waitFor(() => expect(placeOrder).toHaveProperty('disabled', false));

    fireEvent.click(placeOrder);
    expect(await screen.findByText('Service unavailable.')).toBeDefined();
    fireEvent.click(placeOrder);
    expect(await screen.findByRole('heading', { name: 'Order #12' })).toBeDefined();

    const checkouts = calls
      .filter((call) => call.method === 'POST')
      .map((call) => call.body as CheckoutRequest);
    expect(checkouts).toHaveLength(2);
    expect(checkouts[1].requestKey).toBe(checkouts[0].requestKey);
    expect(checkouts[0]).toMatchObject({
      recipient: 'Synthetic Customer',
      address: '1 Example Street',
      lines: [{ productId: 1, quantity: 2 }],
    });
    expect(localStorage.getItem('north-cart')).toBe('[]');
    expect(localStorage.getItem('north-checkout')).toBeNull();
  });

  test('changing the delivery details after a failed checkout gets a new key', async () => {
    storeCart([{ productId: 1, quantity: 1 }]);
    const { calls } = fakeBackend({
      'GET /api/auth/me': signedIn,
      'GET /api/products/1': mug,
      'POST /api/orders': problem(503, 'Service unavailable.'),
    });
    renderApp('/cart');
    const placeOrder = await screen.findByRole('button', { name: 'Place demonstration order' });
    await waitFor(() => expect(placeOrder).toHaveProperty('disabled', false));
    fireEvent.click(placeOrder);
    await screen.findByText('Service unavailable.');
    fireEvent.change(screen.getByLabelText('Delivery address'), { target: { value: '2 Example Street' } });
    fireEvent.click(placeOrder);
    await waitFor(() => expect(calls.filter((call) => call.method === 'POST')).toHaveLength(2));

    const [first, second] = calls
      .filter((call) => call.method === 'POST')
      .map((call) => call.body as CheckoutRequest);
    expect(second.requestKey).not.toBe(first.requestKey);
    expect(localStorage.getItem('north-checkout')).not.toContain('Example Street');
  });
});
