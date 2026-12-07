import { useCallback, useState } from 'react';
import { deleteProduct, getAdminProducts, updateProduct } from '../../api/admin';
import { errorText } from '../../api/client';
import { getCategories } from '../../api/products';
import type { AdminProduct, ProductRequest } from '../../api/types';
import { AdminNav } from '../../components/AdminNav';
import { Pager } from '../../components/Pager';
import { ProductEditDialog } from '../../components/ProductEditDialog';
import { useAction, useLoad } from '../../hooks';
import { formatPrice } from '../../money';

/** The admin product list uses the same page size as order lists. */
const PRODUCTS_PER_ADMIN_PAGE = 25;

export function AdminProductsPage() {
  const [page, setPage] = useState(0);
  const [editing, setEditing] = useState<{ id: number; product: ProductRequest } | null>(null);
  const load = useCallback(
    async (signal: AbortSignal) => {
      const [products, categories] = await Promise.all([
        getAdminProducts(page, signal),
        getCategories(signal),
      ]);
      return { products, categories };
    },
    [page],
  );
  const data = useLoad(load);
  const action = useAction();
  const products = data.data?.products ?? [];

  function edit({ id, ...product }: AdminProduct) {
    action.clearError();
    setEditing({ id, product: { ...product, expectedStock: product.stock } });
  }

  function closeEditor() {
    if (!action.busy) {
      setEditing(null);
      action.clearError();
    }
  }

  function save() {
    if (!editing) return;
    void action.run(async () => {
      await updateProduct(editing.id, editing.product);
      setEditing(null);
      data.reload();
    });
  }

  function remove(id: number) {
    void action.run(async () => {
      await deleteProduct(id);
      data.reload();
    });
  }

  return (
    <>
      <h1>Administration</h1>
      <AdminNav />
      <p role="alert">{action.error || (data.error !== undefined ? errorText(data.error) : '')}</p>
      <h2>Products and stock</h2>
      <p>Stock edits set the current available quantity. Products used by orders cannot be deleted.</p>
      {data.loading && !data.data && <p role="status">Loading products…</p>}
      {products.map((product) => (
        <div className="admin-product-row" key={product.id}>
          <span>
            {product.name} · {formatPrice(product.price)} · stock {product.stock}
          </span>
          <button
            type="button"
            aria-controls="product-editor"
            aria-haspopup="dialog"
            disabled={action.busy}
            onClick={() => edit(product)}
          >
            Edit
          </button>
          <button type="button" disabled={action.busy} onClick={() => remove(product.id)}>
            Delete
          </button>
        </div>
      ))}
      <Pager
        page={page}
        pageIsFull={products.length === PRODUCTS_PER_ADMIN_PAGE}
        busy={action.busy}
        onChange={setPage}
      />
      {editing && (
        <ProductEditDialog
          productId={editing.id}
          product={editing.product}
          categories={data.data?.categories ?? []}
          onChange={(product) => setEditing({ ...editing, product })}
          onSave={save}
          onClose={closeEditor}
          busy={action.busy}
          error={action.error}
        />
      )}
    </>
  );
}
