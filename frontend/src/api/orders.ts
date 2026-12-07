import { request } from './client';
import type { CheckoutRequest, Order, OrderSummary } from './types';

/** The backend returns order lists in fixed pages of this size. */
export const ORDERS_PER_PAGE = 25;

export function placeOrder(checkout: CheckoutRequest): Promise<Order> {
  return request('POST', '/api/orders', checkout);
}

export function getOrders(page: number, signal?: AbortSignal): Promise<OrderSummary[]> {
  return request('GET', `/api/orders?page=${page}`, undefined, signal);
}

export function getOrder(id: string, signal?: AbortSignal): Promise<Order> {
  return request('GET', `/api/orders/${encodeURIComponent(id)}`, undefined, signal);
}

export function cancelOrder(id: number): Promise<Order> {
  return request('POST', `/api/orders/${id}/cancel`);
}
