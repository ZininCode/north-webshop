import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

const port = Number(process.env.WEBSHOP_FRONTEND_PORT || 3000);
const backendPort = Number(process.env.WEBSHOP_PORT || 8090);
const proxy = Object.fromEntries(
  ['/api', '/oauth2', '/login/oauth2'].map((path) => [
    path,
    { target: `http://127.0.0.1:${backendPort}`, changeOrigin: true },
  ]),
);

export default defineConfig({
  plugins: [react()],
  server: {
    host: '127.0.0.1',
    port,
    strictPort: true,
    proxy,
    headers: {
      'X-Content-Type-Options': 'nosniff',
      'Referrer-Policy': 'same-origin',
      'Content-Security-Policy': `default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; connect-src 'self' ws://127.0.0.1:${port}; img-src 'self' data:; font-src 'self' data:; object-src 'none'; base-uri 'self'; frame-ancestors 'none'`,
    },
  },
  test: { environment: 'jsdom', setupFiles: ['src/test/setup.ts'] },
  preview: { host: '127.0.0.1', port, strictPort: true, proxy },
});
