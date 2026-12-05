import axios from 'axios';

export const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api';

export const USE_DEMO_FALLBACK =
  import.meta.env.VITE_USE_MOCK === 'true';

export const TOKEN_STORAGE_KEY = 'jansahayak_auth_token';
export const USER_STORAGE_KEY = 'jansahayak_current_user';

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 300000,
  headers: {},
});

apiClient.interceptors.request.use((config) => {
  // FormData must use the browser-generated multipart boundary. Remove the
  // instance-wide JSON content type for multipart requests.
  if (typeof FormData !== 'undefined' && config.data instanceof FormData) {
    config.headers.delete('Content-Type');
    config.headers['Content-Type'] = undefined;
  }
  const token = localStorage.getItem(TOKEN_STORAGE_KEY);
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401 && !/(?:^|\/)auth\/login\/?(?:\?|$)/.test(error.config?.url || '')) {
      localStorage.removeItem(TOKEN_STORAGE_KEY);
      localStorage.removeItem(USER_STORAGE_KEY);
    }
    return Promise.reject(error);
  },
);

export async function withApiFallback<T>(
  apiCall: () => Promise<T>,
  fallbackCall: () => Promise<T> | T,
): Promise<T> {
  if (USE_DEMO_FALLBACK) {
    return await fallbackCall();
  }
  return await apiCall();
}

export function simulateDelay(ms = 260): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, ms));
}
