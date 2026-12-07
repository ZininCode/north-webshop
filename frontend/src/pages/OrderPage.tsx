import { useCallback } from 'react';
import { useParams } from 'react-router';
import { getAdminOrder } from '../api/admin';
import { errorText } from '../api/client';
import { getOrder } from '../api/orders';
import { OrderCard, OrdersIntro } from '../components/OrderCard';
import { useAction, useLoad } from '../hooks';

export function OrderPage({ admin = false }: { admin?: boolean }) {
  const { id = '' } = useParams();
  const load = useCallback(
    (signal: AbortSignal) => (admin ? getAdminOrder(id, signal) : getOrder(id, signal)),
    [admin, id],
  );
  const order = useLoad(load);
  const action = useAction();
  const change = (run: () => Promise<unknown>) =>
    void action.run(async () => {
      await run();
      order.reload();
    });

  return (
    <>
      <OrdersIntro admin={admin} />
      <p role="alert">{action.error || (order.error !== undefined ? errorText(order.error) : '')}</p>
      {order.loading && !order.data && <p role="status">Loading order…</p>}
      {order.data && <OrderCard order={order.data} admin={admin} busy={action.busy} onChange={change} />}
    </>
  );
}
