import { Link } from 'react-router';
import { cancelOrder } from '../api/orders';
import { setOrderStatus } from '../api/admin';
import type { Order, OrderSummary } from '../api/types';
import { formatPrice } from '../money';
import { AdminNav } from './AdminNav';

export function OrdersIntro({ admin }: { admin: boolean }) {
  return (
    <>
      <h1>{admin ? 'Manage orders' : 'Your orders'}</h1>
      {admin && <AdminNav />}
      <p>Placed orders can be cancelled. Shipped and cancelled orders are final.</p>
    </>
  );
}

interface OrderCardProps {
  order: OrderSummary | Order;
  admin: boolean;
  /** Set in order lists, which link to each order's details. */
  detailsHref?: string;
  busy: boolean;
  /** Runs a status change; the page then reloads its orders. */
  onChange: (change: () => Promise<unknown>) => void;
}

export function OrderCard({ order, admin, detailsHref, busy, onChange }: OrderCardProps) {
  const cancel = () => (admin ? setOrderStatus(order.id, 'CANCELLED') : cancelOrder(order.id));
  return (
    <article>
      <h2>Order #{order.id}</h2>
      <p>
        {order.status} · {formatPrice(order.total)} {order.currency}
      </p>
      <p>{new Date(order.createdAt).toLocaleString()}</p>
      {'lines' in order && (
        <>
          <p>{order.recipient}</p>
          <p className="address">{order.address}</p>
          {order.lines.map((line) => (
            <p key={line.productId}>
              {line.name} × {line.quantity} · {formatPrice(line.unitPrice)} each
            </p>
          ))}
        </>
      )}
      {detailsHref && <Link to={detailsHref}>View details</Link>}
      {order.status === 'PLACED' && (
        <>
          <button type="button" disabled={busy} onClick={() => onChange(cancel)}>
            Cancel order
          </button>
          {admin && (
            <button
              type="button"
              disabled={busy}
              onClick={() => onChange(() => setOrderStatus(order.id, 'SHIPPED'))}
            >
              Mark shipped
            </button>
          )}
        </>
      )}
    </article>
  );
}
