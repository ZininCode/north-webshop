import { BrowserRouter, Route, Routes } from 'react-router';
import { Layout, RequireAdmin, RequireSignIn, ShopSection } from './components/Layout';
import { AccountPage } from './pages/AccountPage';
import { AdminCategoriesPage } from './pages/admin/AdminCategoriesPage';
import { AdminNewProductPage } from './pages/admin/AdminNewProductPage';
import { AdminProductsPage } from './pages/admin/AdminProductsPage';
import { CartPage } from './pages/CartPage';
import { NotFoundPage } from './pages/NotFoundPage';
import { OrderPage } from './pages/OrderPage';
import { OrdersPage } from './pages/OrdersPage';
import { ProductPage } from './pages/ProductPage';
import { ProductsPage } from './pages/ProductsPage';
import { SessionProvider } from './session';

/** Every page of the shop. The backend checks access again; these guards only choose what to show. */
export function AppRoutes() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<ProductsPage />} />
        <Route path="products/:id" element={<ProductPage />} />
        <Route element={<ShopSection />}>
          <Route path="cart" element={<CartPage />} />
          <Route path="account" element={<AccountPage />} />
          <Route element={<RequireSignIn />}>
            <Route path="orders" element={<OrdersPage />} />
            <Route path="orders/:id" element={<OrderPage />} />
            <Route path="admin" element={<RequireAdmin />}>
              <Route index element={<AdminProductsPage />} />
              <Route path="products/new" element={<AdminNewProductPage />} />
              <Route path="categories" element={<AdminCategoriesPage />} />
              <Route path="orders" element={<OrdersPage admin />} />
              <Route path="orders/:id" element={<OrderPage admin />} />
            </Route>
          </Route>
          <Route path="*" element={<NotFoundPage />} />
        </Route>
      </Route>
    </Routes>
  );
}

export function App() {
  return (
    <BrowserRouter>
      <SessionProvider>
        <AppRoutes />
      </SessionProvider>
    </BrowserRouter>
  );
}
