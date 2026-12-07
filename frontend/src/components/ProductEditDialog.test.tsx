import { render, screen } from '@testing-library/react';
import { describe, expect, test, vi } from 'vitest';
import type { ProductRequest } from '../api/types';
import { ProductEditDialog } from './ProductEditDialog';

const product: ProductRequest = {
  name: 'Harbour ceramic mug',
  description: 'Deep blue ceramic.',
  price: '24.90',
  stock: 18,
  imagePath: '/assets/mug.svg',
  categoryId: 1,
  expectedStock: 18,
};

const renderDialog = (busy: boolean, error = '') =>
  render(
    <ProductEditDialog
      productId={1}
      product={product}
      categories={[{ id: 1, name: 'Home & living' }]}
      onChange={vi.fn()}
      onSave={vi.fn()}
      onClose={vi.fn()}
      busy={busy}
      error={error}
    />,
  );

describe('ProductEditDialog', () => {
  test('opens with the selected product, a title and a cancel button that does not submit', () => {
    renderDialog(false);
    const dialog = screen.getByRole('dialog', { name: 'Edit product #1' });
    expect(dialog.hasAttribute('open')).toBe(true);
    expect(screen.getByLabelText('Name')).toHaveProperty('value', 'Harbour ceramic mug');
    expect(screen.getByLabelText('Price (NZD)')).toHaveProperty('value', '24.90');
    expect(screen.getByLabelText('Available stock')).toHaveProperty('value', '18');
    expect(screen.getByLabelText('Category')).toHaveProperty('value', '1');
    expect(screen.getByRole('button', { name: 'Save product' }).getAttribute('type')).toBe('submit');
    expect(screen.getByRole('button', { name: 'Cancel' }).getAttribute('type')).toBe('button');
    expect(document.activeElement).toBe(screen.getByLabelText('Name'));
  });

  test('locks the form while saving and shows errors inside the dialog as text', () => {
    renderDialog(true, '<script>stale stock</script>');
    expect(screen.getByRole('group')).toHaveProperty('disabled', true);
    expect(screen.getByRole('button', { name: 'Saving…' })).toHaveProperty('disabled', true);
    expect(screen.getByRole('button', { name: 'Cancel' })).toHaveProperty('disabled', true);
    expect(screen.getByRole('alert').textContent).toBe('<script>stale stock</script>');
    expect(document.querySelector('script')).toBeNull();
  });
});
