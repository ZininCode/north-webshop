import { fireEvent, screen, within } from '@testing-library/react';
import { describe, expect, test } from 'vitest';
import { signedIn, signedInAdmin } from './test/fixtures';
import { fakeBackend } from './test/fakeBackend';
import { renderApp } from './test/renderApp';

describe('routes', () => {
  test('admin pages are separate, and the navigation marks the current one', async () => {
    fakeBackend({
      'GET /api/auth/me': signedInAdmin,
      'GET /api/categories': [{ id: 1, name: 'Home & living' }],
    });
    renderApp('/admin/categories');
    expect(await screen.findByRole('heading', { name: 'Categories' })).toBeDefined();
    expect(screen.getByLabelText('New category')).toBeDefined();
    expect(screen.queryByLabelText('Name')).toBeNull();
    const nav = screen.getByRole('navigation', { name: 'Administration' });
    expect(within(nav).getByRole('link', { name: 'Categories' }).getAttribute('aria-current')).toBe('page');
    expect(within(nav).getByRole('link', { name: 'Add product' }).getAttribute('href')).toBe(
      '/admin/products/new',
    );
    expect(within(nav).getByRole('link', { name: 'Manage orders' }).getAttribute('href')).toBe(
      '/admin/orders',
    );
  });

  test('admin links change the page inside the app, and the add page has the form', async () => {
    fakeBackend({
      'GET /api/auth/me': signedInAdmin,
      'GET /api/admin/products?page=0': [],
      'GET /api/categories': [{ id: 1, name: 'Home & living' }],
    });
    renderApp('/admin');
    expect(await screen.findByRole('heading', { name: 'Products and stock' })).toBeDefined();
    expect(document.querySelector('form')).toBeNull();
    fireEvent.click(screen.getByRole('link', { name: 'Add product' }));
    expect(await screen.findByRole('heading', { name: 'Add product' })).toBeDefined();
    expect(screen.getByLabelText('Name')).toBeDefined();
    expect(screen.queryByLabelText('New category')).toBeNull();
  });

  test('customers cannot open admin pages, and signed-out visitors are asked to sign in', async () => {
    fakeBackend({ 'GET /api/auth/me': signedIn });
    renderApp('/admin');
    expect(await screen.findByText('Administrator access required.')).toBeDefined();

    document.body.innerHTML = '';
    fakeBackend();
    renderApp('/orders');
    expect(await screen.findByText(/to view this page/)).toBeDefined();
  });

  test('unknown addresses show a not-found page', async () => {
    fakeBackend();
    renderApp('/no-such-page');
    expect(await screen.findByText(/Page not found/)).toBeDefined();
  });
});
