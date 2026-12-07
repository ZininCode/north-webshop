import { useState } from 'react';
import type { FormEvent } from 'react';
import { Link } from 'react-router';
import { createProduct } from '../../api/admin';
import { getCategories } from '../../api/products';
import type { ProductRequest } from '../../api/types';
import { AdminNav } from '../../components/AdminNav';
import { ProductFields } from '../../components/ProductFields';
import { useAction, useLoad } from '../../hooks';

/** categoryId 0 means "not chosen yet": the first category is used. */
const emptyProduct: ProductRequest = {
  name: '',
  description: '',
  price: '0.00',
  stock: 0,
  imagePath: '/assets/mug.svg',
  categoryId: 0,
};

export function AdminNewProductPage() {
  const categories = useLoad(getCategories);
  const action = useAction();
  const [draft, setDraft] = useState(emptyProduct);
  const categoryList = categories.data ?? [];
  const product = { ...draft, categoryId: draft.categoryId || categoryList[0]?.id || 0 };

  function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void action.run(async () => {
      await createProduct(product);
      setDraft(emptyProduct);
    });
  }

  return (
    <>
      <h1>Add product</h1>
      <AdminNav />
      <p role="alert">{action.error}</p>
      <form onSubmit={save}>
        <fieldset className="product-fields" disabled={action.busy}>
          <ProductFields product={product} categories={categoryList} onChange={setDraft} />
        </fieldset>
        <button disabled={action.busy || categoryList.length === 0}>Save product</button>
        <button type="button" disabled={action.busy} onClick={() => setDraft(emptyProduct)}>
          Clear form
        </button>
      </form>
      {categories.data && categoryList.length === 0 && (
        <p>
          <Link to="/admin/categories">Add a category</Link> before creating a product.
        </p>
      )}
    </>
  );
}
