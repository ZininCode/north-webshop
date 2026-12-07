import { forgetCsrfToken, request } from './client';
import type { AuthStatus, Customer, ProfileRequest } from './types';

export function getAuthStatus(signal?: AbortSignal): Promise<AuthStatus> {
  return request('GET', '/api/auth/me', undefined, signal);
}

export function updateProfile(profile: ProfileRequest): Promise<Customer> {
  return request('PUT', '/api/account', profile);
}

export async function signOut(): Promise<void> {
  await request('POST', '/api/auth/logout');
  forgetCsrfToken();
}
