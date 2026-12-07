import { useCallback, useState } from 'react';
import { Link, useParams } from 'react-router';
import { ApiError } from '../api/client';
import { getProduct } from '../api/products';
import type { Product } from '../api/types';
import { MAX_CART_LINES, MAX_QUANTITY } from '../cart';
import { Stock } from '../components/Stock';
import { useLoad } from '../hooks';
import { formatPrice } from '../money';
import { useSession } from '../session';

export function ProductPage() {
  const { id = '' } = useParams();
  const load = useCallback((signal: AbortSignal) => getProduct(id, signal), [id]);
  const { loading, data: product, error, reload } = useLoad(load);
  const notFound = error instanceof ApiError && (error.status === 400 || error.status === 404);

  return (
    <section className="wrap detail-wrap">
      <Link className="back-link" to="/">
        Back to catalogue
      </Link>
      {loading && (
        <p className="state" role="status">
          Loading product…
        </p>
      )}
      {error !== undefined && (
        <div className="state error" role="alert">
          <h1>Product unavailable</h1>
          <p>
            {notFound
              ? 'This product could not be found.'
              : 'We could not load this product. Please try again.'}
          </p>
          <button type="button" onClick={reload}>
            Try again
          </button>
        </div>
      )}
      {product && <ProductDetails product={product} />}
    </section>
  );
}

export function ProductDetails({ product }: { product: Product }) {
  return (
    <article className="product-detail">
      <div className="detail-picture">
        <img src={product.imagePath} alt={product.name} width="520" height="440" />
      </div>
      <div className="detail-info">
        <p className="eyebrow">{product.category.name}</p>
        <h1>{product.name}</h1>
        <p className="price">{formatPrice(product.price)}</p>
        <p className="description">{product.description}</p>
        <Stock stock={product.stock} />
        <AddToCart product={product} />
        <div className="preview-note">
          <strong>A first look at the collection</strong>
          <p>
            Synthetic products for a learning project. Demonstration orders only; no payment is collected.
          </p>
        </div>
      </div>
    </article>
  );
}

function AddToCart({ product }: { product: Product }) {
  const { cart, setCart } = useSession();
  const [message, setMessage] = useState('');

  function add() {
    const line = cart.find((item) => item.productId === product.id);
    const quantity = line?.quantity ?? 0;
    if (quantity >= Math.min(MAX_QUANTITY, product.stock) || (!line && cart.length >= MAX_CART_LINES)) {
      setMessage('Cart limit or available stock reached.');
      return;
    }
    setCart(
      line
        ? cart.map((item) => (item.productId === product.id ? { ...item, quantity: quantity + 1 } : item))
        : [...cart, { productId: product.id, quantity: 1 }],
    );
    setMessage('Added to cart.');
  }

  return (
    <>
      <button type="button" disabled={product.stock === 0} onClick={add}>
        Add to cart
      </button>
      <p role="status">{message}</p>
    </>
  );
}
