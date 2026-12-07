// Every backend call goes through request(): session cookie, CSRF header and readable errors.

export class ApiError extends Error {
  readonly status: number;

  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

type Method = 'GET' | 'POST' | 'PUT' | 'DELETE';

interface CsrfToken {
  headerName: string;
  token: string;
}

let csrfToken: CsrfToken | undefined;

/** The session's CSRF token changes when the user signs in or out. */
export function forgetCsrfToken(): void {
  csrfToken = undefined;
}

export async function request<T>(
  method: Method,
  path: string,
  body?: unknown,
  signal?: AbortSignal,
): Promise<T> {
  const reusedToken = csrfToken !== undefined;
  let response = await send(method, path, body, signal);
  // A remembered token is stale after the session changed (for example it expired): get a new one, retry once.
  if (response.status === 403 && method !== 'GET' && reusedToken) {
    forgetCsrfToken();
    response = await send(method, path, body, signal);
  }
  if (!response.ok) {
    throw new ApiError(response.status, await errorMessage(response));
  }
  const text = await response.text();
  return (text ? JSON.parse(text) : undefined) as T;
}

/** A message for the user: the backend's own explanation when there is one. */
export function errorText(error: unknown, fallback = 'Request failed. Please try again.'): string {
  return error instanceof Error && error.message ? error.message : fallback;
}

async function send(method: Method, path: string, body: unknown, signal?: AbortSignal): Promise<Response> {
  const headers: Record<string, string> = { Accept: 'application/json' };
  if (body !== undefined) {
    headers['Content-Type'] = 'application/json';
  }
  if (method !== 'GET') {
    csrfToken ??= await loadCsrfToken(signal);
    headers[csrfToken.headerName] = csrfToken.token;
  }
  return fetch(path, {
    method,
    headers,
    body: body === undefined ? undefined : JSON.stringify(body),
    credentials: 'same-origin',
    cache: 'no-store',
    signal,
  });
}

async function loadCsrfToken(signal?: AbortSignal): Promise<CsrfToken> {
  const response = await fetch('/api/auth/csrf', { credentials: 'same-origin', cache: 'no-store', signal });
  if (!response.ok) {
    throw new ApiError(response.status, 'Could not establish a secure session. Reload and try again.');
  }
  return response.json();
}

async function errorMessage(response: Response): Promise<string> {
  const problem = await response.json().catch(() => null);
  if (typeof problem?.detail === 'string' && problem.detail) {
    return problem.detail;
  }
  if (response.status === 401 || response.status === 403) {
    return 'Sign in with the required account, then try again.';
  }
  return 'Request failed. Please try again.';
}
