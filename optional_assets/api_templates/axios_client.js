/**
 * OPTIONAL TEMPLATE: Standalone Axios Client with Timeout & Env Base URL
 *
 * NOTE: The main app already includes a working client at:
 *   frontend/src/services/apiClient.js
 * Copy or adapt this template when you need custom auth headers,
 * per-request timeouts, or separate microservice base URLs.
 */

import axios from 'axios';

const API_BASE_URL =
  import.meta?.env?.VITE_API_BASE_URL || 'http://localhost:8000/api';

export const createApiClient = (baseURL = API_BASE_URL, timeoutMs = 15000) => {
  const client = axios.create({
    baseURL,
    timeout: timeoutMs,
    headers: {
      'Content-Type': 'application/json',
    },
  });

  // Request interceptor: attach optional bearer token if present
  client.interceptors.request.use((config) => {
    const token = localStorage.getItem('auth_token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  });

  // Response interceptor: unwrap data or normalize timeout/network errors
  client.interceptors.response.use(
    (response) => response.data,
    (error) => {
      if (error.code === 'ECONNABORTED') {
        return Promise.reject(new Error(`Request timed out after ${timeoutMs}ms`));
      }
      const message =
        error?.response?.data?.message ||
        error?.message ||
        'Network error while contacting API.';
      return Promise.reject(new Error(message));
    }
  );

  return client;
};

export const optionalApiClient = createApiClient();
