import { request } from './client';
import type { AdminProduct, Order, OrderSummary, ProductRequest } from './types';

export function getAdminProducts(page: number, signal?: AbortSignal): Promise<AdminProduct[]> {
  return request('GET', `/api/admin/products?page=${page}`, undefined, signal);
}

export function createProduct(product: ProductRequest): Promise<void> {
  return request('POST', '/api/admin/products', product);
}

export function updateProduct(id: number, product: ProductRequest): Promise<void> {
  return request('PUT', `/api/admin/products/${id}`, product);
}

export function deleteProduct(id: number): Promise<void> {
  return request('DELETE', `/api/admin/products/${id}`);
}

export function createCategory(name: string): Promise<void> {
  return request('POST', '/api/admin/categories', { name });
}

export function renameCategory(id: number, name: string): Promise<void> {
  return request('PUT', `/api/admin/categories/${id}`, { name });
}

export function deleteCategory(id: number): Promise<void> {
  return request('DELETE', `/api/admin/categories/${id}`);
}

export function getAdminOrders(page: number, signal?: AbortSignal): Promise<OrderSummary[]> {
  return request('GET', `/api/admin/orders?page=${page}`, undefined, signal);
}

export function getAdminOrder(id: string, signal?: AbortSignal): Promise<Order> {
  return request('GET', `/api/admin/orders/${encodeURIComponent(id)}`, undefined, signal);
}

export function setOrderStatus(id: number, status: 'SHIPPED' | 'CANCELLED'): Promise<Order> {
  return request('PUT', `/api/admin/orders/${id}/status`, { status });
}
