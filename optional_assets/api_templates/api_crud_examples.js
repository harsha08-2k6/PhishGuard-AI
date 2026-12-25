/**
 * OPTIONAL TEMPLATE: Generic CRUD Examples (GET, POST, PUT, DELETE)
 *
 * NOTE: The main app already implements Records CRUD at:
 *   frontend/src/services/recordsService.js
 * Adapt RESOURCE_PATH below to match any new FastAPI route (e.g. '/v1/tasks').
 */

import { optionalApiClient } from './axios_client';

const RESOURCE_PATH = '/v1/items';

export const crudApiTemplate = {
  /** GET list with optional query filters and AbortSignal */
  list: (params = {}, signal) =>
    optionalApiClient.get(RESOURCE_PATH, { params, signal }),

  /** GET single item by ID */
  getById: (id, signal) =>
    optionalApiClient.get(`${RESOURCE_PATH}/${id}`, { signal }),

  /** POST create a new item */
  create: (payload) =>
    optionalApiClient.post(RESOURCE_PATH, payload),

  /** PUT full/partial update by ID */
  update: (id, payload) =>
    optionalApiClient.put(`${RESOURCE_PATH}/${id}`, payload),

  /** DELETE item by ID */
  remove: (id) =>
    optionalApiClient.delete(`${RESOURCE_PATH}/${id}`),
};

/*
 * Example usage inside a React component:
 *
 * import { useState } from 'react';
 * import { crudApiTemplate } from './api_crud_examples';
 *
 * const [loading, setLoading] = useState(false);
 * const [error, setError] = useState('');
 *
 * async function loadItems() {
 *   setLoading(true);
 *   setError('');
 *   try {
 *     const res = await crudApiTemplate.list({ status: 'active' });
 *     console.log(res.data);
 *   } catch (err) {
 *     setError(err.message);
 *   } finally {
 *     setLoading(false);
 *   }
 * }
 */
