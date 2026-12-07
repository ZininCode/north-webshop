import type { AuthStatus, Customer, Order, Product } from '../api/types';

// Synthetic data only.

export const mug: Product = {
  id: 1,
  name: 'Harbour ceramic mug',
  description: 'Deep blue ceramic.',
  price: '24.90',
  currency: 'NZD',
  stock: 18,
  imagePath: '/assets/mug.svg',
  category: { id: 1, name: 'Home & living' },
};

export const customer: Customer = {
  id: 7,
  email: 'customer@example.invalid',
  displayName: 'Synthetic Customer',
  role: 'CUSTOMER',
  recipient: 'Synthetic Customer',
  address: '1 Example Street',
};

export const anonymous: AuthStatus = { authenticated: false, loginAvailable: true };
export const signedIn: AuthStatus = { authenticated: true, loginAvailable: true, customer };
export const signedInAdmin: AuthStatus = {
  authenticated: true,
  loginAvailable: true,
  customer: { ...customer, role: 'ADMIN' },
};

export const placedOrder: Order = {
  id: 12,
  customerId: 7,
  status: 'PLACED',
  recipient: 'Synthetic Customer',
  address: '1 Example Street',
  total: '49.80',
  currency: 'NZD',
  createdAt: '2026-12-07T10:00:00.000000Z',
  lines: [{ productId: 1, name: 'Harbour ceramic mug', unitPrice: '24.90', quantity: 2 }],
};
