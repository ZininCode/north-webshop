import { NavLink } from 'react-router';

const pages = [
  ['/admin', 'Products and stock'],
  ['/admin/products/new', 'Add product'],
  ['/admin/categories', 'Categories'],
  ['/admin/orders', 'Manage orders'],
];

export function AdminNav() {
  return (
    <nav className="admin-navigation" aria-label="Administration">
      {pages.map(([href, label]) => (
        <NavLink key={href} to={href} end>
          {label}
        </NavLink>
      ))}
    </nav>
  );
}
