import type { Category, ProductRequest } from '../api/types';

interface ProductFieldsProps {
  product: ProductRequest;
  categories: Category[];
  onChange: (product: ProductRequest) => void;
}

/** The product form fields, shared by the add page and the edit dialog. */
export function ProductFields({ product, categories, onChange }: ProductFieldsProps) {
  return (
    <>
      <label>
        Name
        <input
          name="name"
          required
          maxLength={120}
          value={product.name}
          onChange={(e) => onChange({ ...product, name: e.target.value })}
        />
      </label>
      <label>
        Description
        <textarea
          required
          maxLength={2000}
          value={product.description}
          onChange={(e) => onChange({ ...product, description: e.target.value })}
        />
      </label>
      <label>
        Price (NZD)
        <input
          required
          type="number"
          min="0"
          max="9999999999.99"
          step="0.01"
          value={product.price}
          onChange={(e) => onChange({ ...product, price: e.target.value })}
        />
      </label>
      <label>
        Available stock
        <input
          required
          type="number"
          min="0"
          max="1000000"
          value={product.stock}
          onChange={(e) => onChange({ ...product, stock: Number(e.target.value) })}
        />
      </label>
      <label>
        Bundled image path
        <input
          required
          maxLength={200}
          pattern="/assets/(?!.*\.\.)[a-zA-Z0-9\/_.\-]+"
          value={product.imagePath}
          onChange={(e) => onChange({ ...product, imagePath: e.target.value })}
        />
      </label>
      <label>
        Category
        <select
          value={product.categoryId}
          onChange={(e) => onChange({ ...product, categoryId: Number(e.target.value) })}
        >
          {categories.map((category) => (
            <option key={category.id} value={category.id}>
              {category.name}
            </option>
          ))}
        </select>
      </label>
    </>
  );
}
