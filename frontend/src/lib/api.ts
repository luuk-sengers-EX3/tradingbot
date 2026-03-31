import axios from 'axios';
import type { ApiResponse } from '@/types/api';

const instance = axios.create({ baseURL: '/api' });

instance.interceptors.response.use(
  (response) => response,
  (error: unknown) => {
    if (axios.isAxiosError(error)) {
      const msg =
        (error.response?.data as { error?: string } | undefined)?.error ??
        error.message ??
        'Unknown error';
      return Promise.reject(new Error(msg));
    }
    return Promise.reject(new Error('Unknown error'));
  },
);

export async function apiGet<T>(url: string, params?: Record<string, unknown>): Promise<T> {
  const res = await instance.get<ApiResponse<T>>(url, { params });
  if (!res.data.success || res.data.data === null) {
    throw new Error(res.data.error ?? 'Request failed');
  }
  return res.data.data;
}

export async function apiPost<T>(url: string, data?: unknown): Promise<T> {
  const res = await instance.post<ApiResponse<T>>(url, data);
  if (!res.data.success || res.data.data === null) {
    throw new Error(res.data.error ?? 'Request failed');
  }
  return res.data.data;
}

export async function apiPut<T>(url: string, data: unknown): Promise<T> {
  const res = await instance.put<ApiResponse<T>>(url, data);
  if (!res.data.success || res.data.data === null) {
    throw new Error(res.data.error ?? 'Request failed');
  }
  return res.data.data;
}

export async function apiDelete(url: string): Promise<void> {
  const res = await instance.delete<ApiResponse<null>>(url);
  if (!res.data.success) {
    throw new Error(res.data.error ?? 'Request failed');
  }
}
