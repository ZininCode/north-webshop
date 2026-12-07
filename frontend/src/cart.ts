import type { CheckoutLine, CheckoutRequest } from './api/types';

// The cart lives in the browser until checkout. The backend checks prices and stock again.

export type CartItem = CheckoutLine;

export const MAX_CART_LINES = 50;
export const MAX_QUANTITY = 99;

const CART_KEY = 'north-cart';
const CHECKOUT_KEY = 'north-checkout';

export function readCart(): CartItem[] {
  try {
    const stored: unknown = JSON.parse(localStorage.getItem(CART_KEY) || '[]');
    if (!Array.isArray(stored)) {
      return [];
    }
    const seen = new Set<number>();
    const items = stored.filter((line): line is CartItem => {
      const keep = isCartItem(line) && !seen.has(line.productId);
      if (keep) {
        seen.add(line.productId);
      }
      return keep;
    });
    return items.slice(0, MAX_CART_LINES);
  } catch {
    return [];
  }
}

/** Returns false when browser storage is unavailable. */
export function saveCart(items: CartItem[]): boolean {
  try {
    localStorage.setItem(CART_KEY, JSON.stringify(items));
    localStorage.removeItem(CHECKOUT_KEY);
    return true;
  } catch {
    return false;
  }
}

/**
 * The backend treats checkouts with the same key as one order, so a retry after a lost response
 * cannot order twice. Retrying the same cart and delivery details reuses the key; any change gets a
 * new key. Only a hash of the order is stored, not the delivery details.
 */
export async function checkoutKey(order: Omit<CheckoutRequest, 'requestKey'>): Promise<string> {
  const bytes = new TextEncoder().encode(JSON.stringify(order));
  const digest = Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', bytes)))
    .map((value) => value.toString(16).padStart(2, '0'))
    .join('');
  try {
    const previous = JSON.parse(localStorage.getItem(CHECKOUT_KEY) || 'null');
    if (previous?.digest === digest && typeof previous.key === 'string') {
      return previous.key;
    }
    const key = crypto.randomUUID();
    localStorage.setItem(CHECKOUT_KEY, JSON.stringify({ digest, key }));
    return key;
  } catch {
    return crypto.randomUUID();
  }
}

function isCartItem(value: unknown): value is CartItem {
  if (typeof value !== 'object' || value === null) {
    return false;
  }
  const { productId, quantity } = value as Record<string, unknown>;
  return (
    Number.isSafeInteger(productId) &&
    (productId as number) > 0 &&
    Number.isInteger(quantity) &&
    (quantity as number) >= 1 &&
    (quantity as number) <= MAX_QUANTITY
  );
}
