// Prices arrive as decimal strings ("24.90"). Sums use integer cents, so nothing is rounded.

const PRICE = /^\d+\.\d{2}$/;

export function toCents(price: string): bigint {
  if (!PRICE.test(price)) {
    throw new Error(`Invalid price: ${price}`);
  }
  return BigInt(price.replace('.', ''));
}

export function fromCents(cents: bigint): string {
  return `${cents / 100n}.${(cents % 100n).toString().padStart(2, '0')}`;
}

/** North Trade shows prices as 1,234.90:- */
export function formatPrice(price: string): string {
  if (typeof price !== 'string' || !PRICE.test(price)) {
    return '';
  }
  const [whole, cents] = price.split('.');
  return `${whole.replace(/\B(?=(\d{3})+(?!\d))/g, ',')}.${cents}:-`;
}
