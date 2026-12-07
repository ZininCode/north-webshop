import { Link } from 'react-router';
import type { Product } from '../api/types';
import { formatPrice } from '../money';
import { Stock } from './Stock';

export function ProductRow({ product }: { product: Product }) {
  const href = `/products/${product.id}`;
  return (
    <article className="product-row">
      <Link className="product-picture" to={href} tabIndex={-1} aria-hidden="true">
        <img src={product.imagePath} alt="" width="260" height="220" loading="lazy" />
      </Link>
      <div className="product-info">
        <p className="eyebrow">{product.category.name}</p>
        <h3>
          <Link to={href}>{product.name}</Link>
        </h3>
        <p className="description">{product.description}</p>
        <Stock stock={product.stock} />
      </div>
      <div className="product-action">
        <p className="price">{formatPrice(product.price)}</p>
        <Link className="button secondary" to={href}>
          View product
        </Link>
      </div>
    </article>
  );
}
