export type AdminSection = 'products' | 'create' | 'categories';

export function adminSection(path: string): AdminSection | null {
  switch (path.split('?')[0]) {
    case '/admin':
      return 'products';
    case '/admin/products/new':
      return 'create';
    case '/admin/categories':
      return 'categories';
    default:
      return null;
  }
}

export function currentPath(): string {
  return window.location.pathname + window.location.search;
}

export function navigate(path: string): void {
  window.history.pushState(null, '', path);
  window.dispatchEvent(new PopStateEvent('popstate'));
}

export function installNavigation(changed: () => void): () => void {
  function migrateBookmark() {
    if (/^#!?\//.test(window.location.hash)) {
      window.history.replaceState(null, '', window.location.hash.replace(/^#!?/, ''));
    }
    changed();
  }
  function click(event: MouseEvent) {
    if (
      event.defaultPrevented ||
      event.button !== 0 ||
      event.metaKey ||
      event.ctrlKey ||
      event.shiftKey ||
      event.altKey
    )
      return;
    const link = event.target instanceof Element ? event.target.closest('a') : null;
    if (!link || link.hasAttribute('download') || (link.target && link.target !== '_self')) return;
    const url = new URL(link.href);
    // Leave OAuth, API, assets and fragment links to the browser.
    if (
      url.origin !== window.location.origin ||
      url.hash ||
      !/^\/(?:$|products\/[^/]+$|cart$|account$|orders(?:\/\d+)?$|admin(?:\/orders(?:\/\d+)?|\/products\/new|\/categories)?$)/.test(
        url.pathname,
      )
    )
      return;
    event.preventDefault();
    navigate(url.pathname + url.search);
  }
  migrateBookmark();
  document.addEventListener('click', click);
  window.addEventListener('popstate', changed);
  window.addEventListener('hashchange', migrateBookmark);
  return () => {
    document.removeEventListener('click', click);
    window.removeEventListener('popstate', changed);
    window.removeEventListener('hashchange', migrateBookmark);
  };
}
