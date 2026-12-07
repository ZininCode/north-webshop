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
});
