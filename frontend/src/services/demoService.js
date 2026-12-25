import apiClient from './apiClient';

export const demoService = {
  checkHealth: () => apiClient.get('/health'),
  getDemoInfo: () => apiClient.get('/v1/demo'),
  runDemo: (payload) => apiClient.post('/v1/demo', payload),
};
