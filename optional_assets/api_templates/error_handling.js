/**
 * OPTIONAL TEMPLATE: API Error Normalization & Async State Wrapper
 *
 * NOTE: The main app already includes a lightweight hook at:
 *   frontend/src/hooks/useApi.js
 * Use this helper when you want structured HTTP status classification
 * (timeout, validation 422, not found 404, server 500) outside or inside hooks.
 */

export function normalizeApiError(error) {
  if (!error) {
    return { kind: 'unknown', status: null, message: 'Unknown error occurred.' };
  }

  if (error.code === 'ECONNABORTED' || /timed out/i.test(error.message || '')) {
    return {
      kind: 'timeout',
      status: 408,
      message: 'The request timed out. Please try again.',
    };
  }

  const status = error?.response?.status ?? null;
  const serverMessage = error?.response?.data?.message || error.message;

  if (status === 422) {
    return { kind: 'validation', status, message: serverMessage || 'Invalid input.' };
  }
  if (status === 404) {
    return { kind: 'not_found', status, message: serverMessage || 'Resource not found.' };
  }
  if (status >= 500) {
    return { kind: 'server', status, message: 'Server error. Check backend logs.' };
  }

  return { kind: 'network', status, message: serverMessage || 'Request failed.' };
}

/**
 * Execute an async API call while managing loading and normalized error state.
 */
export async function runWithLoadingState(apiCall, { setLoading, setError }) {
  setLoading(true);
  setError('');
  try {
    return await apiCall();
  } catch (err) {
    const normalized = normalizeApiError(err);
    setError(normalized.message);
    return null;
  } finally {
    setLoading(false);
  }
}
