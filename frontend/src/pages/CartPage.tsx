import { useCallback } from 'react';
import type { FormEvent } from 'react';
import { Link, useNavigate } from 'react-router';
import { errorText } from '../api/client';
import { placeOrder } from '../api/orders';
import { getProduct } from '../api/products';
import { checkoutKey, MAX_QUANTITY } from '../cart';
import type { CartItem } from '../cart';
import { DeliveryFields } from '../components/DeliveryFields';
import { useAction, useLoad } from '../hooks';
import { formatPrice, fromCents, toCents } from '../money';
import { useSession } from '../session';

export function CartPage() {
  const { cart, setCart, status, openSignIn } = useSession();
  const navigate = useNavigate();
  const checkout = useAction();

  // Prices and stock come from the backend; reload them only when the set of products changes.
  const productIds = cart.map((item) => item.productId).join(',');
  const load = useCallback(
    (signal: AbortSignal) =>
      Promise.all(
        productIds
          .split(',')
          .filter(Boolean)
          .map((id) => getProduct(id, signal)),
      ),
    [productIds],
  );
  const products = useLoad(load);
  const productFor = (item: CartItem) => products.data?.find((product) => product.id === item.productId);

  const available = !!products.data && cart.every((item) => (productFor(item)?.stock ?? 0) >= item.quantity);
  const total = cart.reduce((sum, item) => {
    const product = productFor(item);
    return product ? sum + toCents(product.price) * BigInt(item.quantity) : sum;
  }, 0n);

  function setQuantity(item: CartItem, quantity: number) {
    if (Number.isInteger(quantity) && quantity >= 1 && quantity <= MAX_QUANTITY) {
      setCart(cart.map((line) => (line.productId === item.productId ? { ...line, quantity } : line)));
    }
  }

  function placeDemonstrationOrder(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    void checkout.run(async () => {
      const order = {
        recipient: String(form.get('recipient')),
        address: String(form.get('address')),
        lines: cart,
      };
      const placed = await placeOrder({ ...order, requestKey: await checkoutKey(order) });
      setCart([]);
      void navigate(`/orders/${placed.id}`);
    });
  }

  return (
    <>
      <h1>Your cart</h1>
      <p>Demonstration orders only. No payment is collected.</p>
      {cart.length === 0 && (
        <p>
          Your cart is empty. <Link to="/">Browse products</Link>
        </p>
      )}
      <p role="alert">{products.error !== undefined ? errorText(products.error) : ''}</p>
      {cart.map((item) => {
        const product = productFor(item);
        return (
          <div className="cart-line" key={item.productId}>
            <Link to={`/products/${item.productId}`}>{product?.name || `Product ${item.productId}`}</Link>
            <label>
              Quantity
              <input
                type="number"
                min="1"
                max={MAX_QUANTITY}
                value={item.quantity}
                onChange={(event) => setQuantity(item, Number(event.target.value))}
              />
            </label>
            <span>{product && formatPrice(fromCents(toCents(product.price) * BigInt(item.quantity)))}</span>
            <button
              type="button"
              onClick={() => setCart(cart.filter((line) => line.productId !== item.productId))}
            >
              Remove
            </button>
            {product && item.quantity > product.stock && <p role="alert">Only {product.stock} available.</p>}
          </div>
        );
      })}
      {cart.length > 0 && (
        <>
          <p>Total: {products.data ? `${formatPrice(fromCents(total))} NZD` : 'Loading prices…'}</p>
          {status?.authenticated ? (
            <form onSubmit={placeDemonstrationOrder}>
              <DeliveryFields customer={status.customer} />
              <button disabled={checkout.busy || !available}>Place demonstration order</button>
            </form>
          ) : (
            <button type="button" aria-haspopup="dialog" onClick={openSignIn}>
              Sign in before checkout
            </button>
          )}
          <p role="alert">{checkout.error}</p>
        </>
      )}
    </>
  );
}
