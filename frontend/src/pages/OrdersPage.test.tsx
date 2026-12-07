import { fireEvent, screen, waitFor } from '@testing-library/react';
import { describe, expect, test } from 'vitest';
import type { OrderSummary } from '../api/types';
import { placedOrder, signedIn, signedInAdmin } from '../test/fixtures';
import { fakeBackend } from '../test/fakeBackend';
import { renderApp } from '../test/renderApp';

const summary: OrderSummary = {
  id: 12,
  status: 'PLACED',
  total: '1234.50',
  currency: 'NZD',
  createdAt: '2026-12-07T10:00:00.000000Z',
};

describe('order pages', () => {
  test('a customer can cancel a placed order, and the list then shows its new status', async () => {
    let status: OrderSummary['status'] = 'PLACED';
    const { calls } = fakeBackend({
      'GET /api/auth/me': signedIn,
      'GET /api/orders?page=0': () => [{ ...summary, status }],
      'POST /api/orders/12/cancel': () => {
        status = 'CANCELLED';
        return { ...placedOrder, status };
      },
    });
    renderApp('/orders');
    expect(await screen.findByText('PLACED · 1,234.50:- NZD')).toBeDefined();
    expect(screen.getByRole('link', { name: 'View details' }).getAttribute('href')).toBe('/orders/12');

    fireEvent.click(screen.getByRole('button', { name: 'Cancel order' }));
    expect(await screen.findByText('CANCELLED · 1,234.50:- NZD')).toBeDefined();
    expect(screen.queryByRole('button', { name: 'Cancel order' })).toBeNull();
    expect(calls.some((call) => call.method === 'POST' && call.path === '/api/orders/12/cancel')).toBe(true);
  });

  test('order details show the delivery and line snapshot', async () => {
    fakeBackend({ 'GET /api/auth/me': signedIn, 'GET /api/orders/12': placedOrder });
    renderApp('/orders/12');
    expect(await screen.findByText('Harbour ceramic mug × 2 · 24.90:- each')).toBeDefined();
    expect(screen.getByText('1 Example Street')).toBeDefined();
    expect(screen.queryByRole('link', { name: 'View details' })).toBeNull();
  });

  test('an administrator can mark an order shipped or cancel it', async () => {
    const { calls } = fakeBackend({
      'GET /api/auth/me': signedInAdmin,
      'GET /api/admin/orders?page=0': [summary],
      'PUT /api/admin/orders/12/status': (call) => ({ ...placedOrder, ...(call.body as object) }),
    });
    renderApp('/admin/orders');
    expect(await screen.findByRole('heading', { name: 'Manage orders' })).toBeDefined();
    expect((await screen.findByRole('link', { name: 'View details' })).getAttribute('href')).toBe(
      '/admin/orders/12',
    );

    fireEvent.click(await screen.findByRole('button', { name: 'Mark shipped' }));
    await waitFor(() => expect(calls.filter((call) => call.method === 'PUT')).toHaveLength(1));
    fireEvent.click(await screen.findByRole('button', { name: 'Cancel order' }));
    await waitFor(() => expect(calls.filter((call) => call.method === 'PUT')).toHaveLength(2));
    expect(calls.filter((call) => call.method === 'PUT').map((call) => call.body)).toEqual([
      { status: 'SHIPPED' },
      { status: 'CANCELLED' },
    ]);
  });
});
