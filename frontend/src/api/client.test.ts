import { describe, expect, test } from 'vitest';
import { fakeBackend, problem, Reply } from '../test/fakeBackend';
import { request } from './client';

describe('request', () => {
  test('changes send the session CSRF token in the header the backend names', async () => {
    const { calls } = fakeBackend({ 'POST /api/orders': { id: 123 } });
    expect(await request('POST', '/api/orders', { lines: [] })).toEqual({ id: 123 });
    expect(calls.map((call) => call.path)).toEqual(['/api/auth/csrf', '/api/orders']);
    expect(calls[1].headers['X-CSRF-TOKEN']).toBe('synthetic-token');
    expect(calls[1].body).toEqual({ lines: [] });
  });

  test('without a CSRF token nothing is sent, and backend explanations reach the user', async () => {
    const { calls } = fakeBackend({ 'GET /api/auth/csrf': new Reply(500) });
    await expect(request('POST', '/api/orders', {})).rejects.toThrow(/secure session/);
    expect(calls).toHaveLength(1);

    fakeBackend({ 'GET /api/orders': problem(409, 'Insufficient stock.') });
    await expect(request('GET', '/api/orders')).rejects.toThrow('Insufficient stock.');
  });

  test('the CSRF token is fetched once, and fetched again when the session has changed', async () => {
    let session = 1;
    const { calls } = fakeBackend({
      'GET /api/auth/csrf': () => ({ headerName: 'X-CSRF-TOKEN', token: `token-${session}` }),
      'PUT /api/account': (call) =>
        call.headers['X-CSRF-TOKEN'] === `token-${session}` ? {} : problem(403, 'Forbidden'),
    });
    await request('PUT', '/api/account', {});
    await request('PUT', '/api/account', {});
    expect(calls.filter((call) => call.path === '/api/auth/csrf')).toHaveLength(1);

    session = 2;
    await request('PUT', '/api/account', {});
    expect(calls.map((call) => call.path).slice(-3)).toEqual([
      '/api/account',
      '/api/auth/csrf',
      '/api/account',
    ]);
  });

  test('a refused change is not retried when the token was just fetched', async () => {
    const { calls } = fakeBackend({
      'DELETE /api/admin/products/1': problem(403, 'Administrator access required.'),
    });
    await expect(request('DELETE', '/api/admin/products/1')).rejects.toThrow(
      'Administrator access required.',
    );
    expect(calls.filter((call) => call.method === 'DELETE')).toHaveLength(1);
  });
});
