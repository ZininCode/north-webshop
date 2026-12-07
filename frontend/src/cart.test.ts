import { afterEach, describe, expect, test, vi } from 'vitest';
import { readCart } from './cart';

describe('cart storage', () => {
  afterEach(() => vi.restoreAllMocks());

  test('keeps valid lines and drops corrupted, out-of-range or duplicated ones', () => {
    localStorage.setItem(
      'north-cart',
      JSON.stringify([
        { productId: 1, quantity: 2 },
        { productId: 1, quantity: 3 },
        { productId: 2, quantity: 0 },
        { productId: 3, quantity: 100 },
        { productId: 4, quantity: 1 },
      ]),
    );
    expect(readCart()).toEqual([
      { productId: 1, quantity: 2 },
      { productId: 4, quantity: 1 },
    ]);
    localStorage.setItem('north-cart', '{bad json');
    expect(readCart()).toEqual([]);
    vi.spyOn(Storage.prototype, 'getItem').mockImplementation(() => {
      throw new Error('blocked');
    });
    expect(readCart()).toEqual([]);
  });
});
