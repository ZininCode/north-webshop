import type { FormEvent } from 'react';
import { createCategory, deleteCategory, renameCategory } from '../../api/admin';
import { errorText } from '../../api/client';
import { getCategories } from '../../api/products';
import { AdminNav } from '../../components/AdminNav';
import { useAction, useLoad } from '../../hooks';

export function AdminCategoriesPage() {
  const categories = useLoad(getCategories);
  const action = useAction();

  function change(run: () => Promise<void>) {
    void action.run(async () => {
      await run();
      categories.reload();
    });
  }

  function rename(id: number, event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const name = String(new FormData(event.currentTarget).get('name'));
    change(() => renameCategory(id, name));
  }

  function add(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const name = String(new FormData(form).get('name'));
    change(async () => {
      await createCategory(name);
      form.reset();
    });
  }

  return (
    <>
      <h1>Categories</h1>
      <AdminNav />
      <p role="alert">
        {action.error || (categories.error !== undefined ? errorText(categories.error) : '')}
      </p>
      {(categories.data ?? []).map((category) => (
        <form key={category.id} onSubmit={(event) => rename(category.id, event)}>
          <label>
            Category name
            <input name="name" required maxLength={80} defaultValue={category.name} />
          </label>
          <button disabled={action.busy}>Rename</button>
          <button
            type="button"
            disabled={action.busy}
            onClick={() => change(() => deleteCategory(category.id))}
          >
            Delete
          </button>
        </form>
      ))}
      <form onSubmit={add}>
        <label>
          New category
          <input name="name" required maxLength={80} />
        </label>
        <button disabled={action.busy}>Add category</button>
      </form>
    </>
  );
}
