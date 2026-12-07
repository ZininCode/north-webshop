# Frontend restructure plan

Approved by the user on 7 December 2026. Work happens on local branch `refactor/frontend-structure`,
built on `upgrade/spring-boot-4`. Nothing is pushed, merged or deployed without a new request.

## Goal

Make the React frontend easy to read and explain, with the same layered idea as the backend, and
no "catalogue" grouping. Pages look and behave as before. The only visible change: order pages show
prices in the same `24.90:-` format as the rest of the shop (that format is a deliberate North
Trade branding choice and stays).

Keep: the Google popup/same-tab sign-in design, exact money in integer cents, the checkout retry
key, modal product editing, separate admin pages and the existing accessibility behaviour.

## Target structure

```
src/
  main.tsx, App.tsx        App = header, footer, routes
  api/
    client.ts              one request function: CSRF token, errors use the backend's "detail"
    types.ts               types named like the backend DTOs
  pages/                   one file per page; admin pages in pages/admin/
  components/              reusable parts: header, product row, stock, dialogs, product fields
  session.tsx              signed-in user and cart state
  cart.ts                  read/save the cart, checkout retry key
  money.ts                 cents, totals and 24.90:- display
  google-sign-in.ts        unchanged
  hooks.ts                 useLoad (page data) and useAction (button and form actions)
  styles.css               same rules, readable formatting
```

Pages call `api/`, the same direction as backend controllers calling services.

## Steps

Each step is one commit and leaves the app working.

1. Tooling: Prettier and ESLint (TypeScript and React hooks rules); format all files, including
   CSS; fix lint findings. No behaviour change.
2. Tests: Vitest with React Testing Library and jsdom replace the custom esbuild/`node:test`
   runner. Move the existing 31 tests. `npm test` keeps TAP output, which CI saves.
3. One API client, one types file, one money helper.
4. Split into `pages/` and `components/` with one loading hook.
5. React Router: one route table replaces the four route regexes and most of `navigation.ts`;
   the old `#!/` bookmark conversion is removed.
6. Small fixes: reuse the CSRF token (refresh after sign-in/out or a 403), no hard-coded
   category id, complete effect dependencies, consistent price display on order pages.
7. New tests: cart page, checkout and its retry key, order history with cancel, admin order
   buttons.
8. Documentation: README, architecture (frontend section), status and changelog.

Steps 3–6 were done as one commit, because they rewrote the same code; the existing tests moved to
the new modules in that commit. React 19.2.6 became 19.2.9 (same minor version) because React
Router 8.5.3 needs at least 19.2.7.

## Checks

After every step: `npm run lint` (from step 1), `npm test`, `npm run build`. At the end: a
production build served through the backend and a smoke test of the main URLs. Browser checks of
sign-in, cart, checkout, cancellation and admin pages are for the user.

## Dependencies

- Runtime: `react-router`.
- Development: `prettier`, `eslint`, `typescript-eslint`, `eslint-plugin-react-hooks`, `vitest`,
  `@testing-library/react`, `jsdom`.

The frontend Dockerfile, nginx configuration and CI commands stay the same (`npm ci`, `npm test`,
`npm run build`). Adding `npm run lint` to CI is left for a later explicit request.
