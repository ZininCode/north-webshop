import { useEffect, useRef } from 'react';
import type { FormEvent } from 'react';
import type { Category, ProductRequest } from '../api/types';
import { Modal } from './Modal';
import { ProductFields } from './ProductFields';

interface ProductEditDialogProps {
  productId: number;
  product: ProductRequest;
  categories: Category[];
  onChange: (product: ProductRequest) => void;
  onSave: () => void;
  onClose: () => void;
  busy: boolean;
  error: string;
}

export function ProductEditDialog(props: ProductEditDialogProps) {
  const { productId, product, categories, onChange, onSave, onClose, busy, error } = props;
  const fields = useRef<HTMLFieldSetElement>(null);

  useEffect(() => {
    fields.current?.querySelector<HTMLInputElement>('input[name="name"]')?.focus();
  }, []);

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    onSave();
  }

  return (
    <Modal
      id="product-editor"
      className="product-edit-dialog"
      labelledBy="product-edit-heading"
      onClose={onClose}
      canClose={!busy}
    >
      <div className="product-edit-heading">
        <h2 id="product-edit-heading">Edit product #{productId}</h2>
        <button
          type="button"
          className="sign-in-close"
          aria-label="Close product editor"
          disabled={busy}
          onClick={onClose}
        >
          ×
        </button>
      </div>
      <form onSubmit={submit}>
        <fieldset ref={fields} disabled={busy}>
          <ProductFields product={product} categories={categories} onChange={onChange} />
        </fieldset>
        {error && <p role="alert">{error}</p>}
        <div className="product-edit-actions">
          <button type="submit" disabled={busy}>
            {busy ? 'Saving…' : 'Save product'}
          </button>
          <button type="button" disabled={busy} onClick={onClose}>
            Cancel
          </button>
        </div>
      </form>
    </Modal>
  );
}
