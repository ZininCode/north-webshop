import { describe, expect, test } from 'vitest';
import { formatPrice, fromCents, toCents } from './money';

describe('money', () => {
  test('formats exact prices, including the largest the backend allows, and rejects anything else', () => {
    expect(formatPrice('24.90')).toBe('24.90:-');
    expect(formatPrice('9999999999.99')).toBe('9,999,999,999.99:-');
    expect(formatPrice('0.10')).toBe('0.10:-');
    expect(formatPrice('<script>')).toBe('');
    expect(formatPrice(24.9 as unknown as string)).toBe('');
  });

  test('adds prices in integer cents, without floating-point rounding', () => {
    expect(fromCents(toCents('24.90') * 3n + toCents('79.00'))).toBe('153.70');
    expect(fromCents(toCents('0.10') * 3n)).toBe('0.30');
    expect(fromCents(toCents('9999999999.99') * 99n)).toBe('989999999999.01');
    expect(() => toCents('1.001')).toThrow();
  });
});
