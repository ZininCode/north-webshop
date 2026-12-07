import { vi } from 'vitest';
import { anonymous } from './fixtures';

/** A reply with a status other than 200, such as problem(409, 'Insufficient stock.'). */
export class Reply {
  readonly status: number;
  readonly body: unknown;

  constructor(status: number, body?: unknown) {
    this.status = status;
    this.body = body;
  }
}

export const problem = (status: number, detail: string) => new Reply(status, { status, detail });

export interface Call {
  method: string;
  path: string;
  headers: Record<string, string>;
  body?: unknown;
}

/** JSON to return, a Reply, or a function of the request that returns either. */
type Answer = ((call: Call) => unknown) | Reply | object | string | number | boolean | null;

/**
 * Replaces fetch with answers keyed by "METHOD /path?query". Signed out and a CSRF token are
 * the defaults. Unknown requests get a 404, so a test never reaches a real server.
 */
export function fakeBackend(answers: Record<string, Answer> = {}) {
  const routes: Record<string, Answer> = {
    'GET /api/auth/me': anonymous,
    'GET /api/auth/csrf': { headerName: 'X-CSRF-TOKEN', token: 'synthetic-token' },
    ...answers,
  };
  const calls: Call[] = [];
  const fetch = vi.fn(async (path: string, init: RequestInit = {}) => {
    const call: Call = {
      method: init.method ?? 'GET',
      path,
      headers: (init.headers ?? {}) as Record<string, string>,
      body: init.body ? JSON.parse(String(init.body)) : undefined,
    };
    calls.push(call);
    const key = `${call.method} ${path}`;
    let answer = key in routes ? routes[key] : problem(404, `No fake answer for ${key}`);
    if (typeof answer === 'function') answer = answer(call);
    const reply = answer instanceof Reply ? answer : new Reply(200, answer);
    const text = reply.body === undefined ? '' : JSON.stringify(reply.body);
    return new Response(text, { status: reply.status, headers: { 'Content-Type': 'application/json' } });
  });
  vi.stubGlobal('fetch', fetch);
  return { calls, fetch };
}
