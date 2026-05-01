import { apiFetch } from './client'
import type { TokenResponse, UserInfo } from '../types'

export const authApi = {
  login: (email: string, password: string) =>
    apiFetch<TokenResponse>('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    }),

  me: () => apiFetch<UserInfo>('/auth/me'),

  logout: () => apiFetch<{ message: string }>('/auth/logout', { method: 'POST' }),
}
