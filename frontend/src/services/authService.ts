import { api } from './api';
import { LoginRequest, TokenResponse, User } from '@/types';

export const authService = {
  login: (payload: LoginRequest) =>
    api.post<TokenResponse>('/auth/login', payload),

  refresh: (refreshToken: string) =>
    api.post<TokenResponse>('/auth/refresh', { refresh_token: refreshToken }),

  me: () => api.get<User>('/auth/me'),

  logout: () => api.post('/auth/logout'),

  setupMFA: () => api.post<{ secret: string; qr_uri: string; backup_codes: string[] }>('/auth/mfa/setup'),

  verifyMFA: (code: string) => api.post('/auth/mfa/verify', { code }),
};
