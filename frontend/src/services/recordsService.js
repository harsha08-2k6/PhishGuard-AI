import apiClient from './apiClient';

export const recordsService = {
  list: (params = {}) => apiClient.get('/v1/records', { params }),
  create: (payload) => apiClient.post('/v1/records', payload),
  update: (id, payload) => apiClient.put(`/v1/records/${id}`, payload),
  remove: (id) => apiClient.delete(`/v1/records/${id}`),
};
