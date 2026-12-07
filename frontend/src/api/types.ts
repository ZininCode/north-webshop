// JSON shapes sent by the backend, named after its DTOs. Money is a decimal string such as "24.90".

export interface Category {
  id: number;
  name: string;
}

export interface Product {
  id: number;
  name: string;
  description: string;
  price: string;
  currency: string;
  stock: number;
  imagePath: string;
  category: Category;
}

export interface Page<T> {
  items: T[];
  page: number;
  size: number;
  totalItems: number;
  totalPages: number;
}

export type Role = 'CUSTOMER' | 'ADMIN';

export interface Customer {
  id: number;
  email: string;
  displayName: string;
  role: Role;
  recipient: string | null;
  address: string | null;
}

export interface AuthStatus {
  authenticated: boolean;
  loginAvailable: boolean;
  customer?: Customer;
}

export interface ProfileRequest {
  displayName: string;
  recipient: string;
  address: string;
}

export type OrderStatus = 'PLACED' | 'SHIPPED' | 'CANCELLED';

export interface OrderSummary {
  id: number;
  status: OrderStatus;
  total: string;
  currency: string;
  createdAt: string;
}

export interface OrderLine {
  productId: number;
  name: string;
  unitPrice: string;
  quantity: number;
}

export interface Order extends OrderSummary {
  customerId: number;
  recipient: string;
  address: string;
  lines: OrderLine[];
}

export interface CheckoutLine {
  productId: number;
  quantity: number;
}

export interface CheckoutRequest {
  requestKey: string;
  recipient: string;
  address: string;
  lines: CheckoutLine[];
}

export interface AdminProduct {
  id: number;
  name: string;
  description: string;
  price: string;
  stock: number;
  imagePath: string;
  categoryId: number;
}

/** expectedStock is the stock shown when the edit form opened; the backend rejects stale edits. */
export interface ProductRequest {
  name: string;
  description: string;
  price: string;
  stock: number;
  imagePath: string;
  categoryId: number;
  expectedStock?: number;
}
