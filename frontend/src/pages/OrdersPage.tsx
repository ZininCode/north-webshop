import { useCallback, useState } from 'react';
import { getAdminOrders } from '../api/admin';
import { errorText } from '../api/client';
import { getOrders, ORDERS_PER_PAGE } from '../api/orders';
import { OrderCard, OrdersIntro } from '../components/OrderCard';
import { Pager } from '../components/Pager';
import { useAction, useLoad } from '../hooks';

/** The signed-in customer's orders, or every order for an administrator. */
export function OrdersPage({ admin = false }: { admin?: boolean }) {
  const [page, setPage] = useState(0);
  const load = useCallback(
    (signal: AbortSignal) => (admin ? getAdminOrders(page, signal) : getOrders(page, signal)),
    [admin, page],
  );
  const orders = useLoad(load);
  const action = useAction();
  const change = (run: () => Promise<unknown>) =>
    void action.run(async () => {
      await run();
      orders.reload();
    });
  const list = orders.data ?? [];

  return (
    <>
      <OrdersIntro admin={admin} />
      <p role="alert">{action.error || (orders.error !== undefined ? errorText(orders.error) : '')}</p>
      {orders.loading && !orders.data && <p role="status">Loading orders…</p>}
      {orders.data && list.length === 0 && <p>No orders found.</p>}
      {list.map((order) => (
        <OrderCard
          key={order.id}
          order={order}
          admin={admin}
          detailsHref={`${admin ? '/admin' : ''}/orders/${order.id}`}
          busy={action.busy}
          onChange={change}
        />
      ))}
      <Pager page={page} pageIsFull={list.length === ORDERS_PER_PAGE} busy={action.busy} onChange={setPage} />
    </>
  );
}
