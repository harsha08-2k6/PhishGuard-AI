import { useCallback, useState } from 'react';

export function useApi(apiFn) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const execute = useCallback(
    async (...args) => {
      setLoading(true);
      setError('');
      try {
        const res = await apiFn(...args);
        setData(res?.data ?? res);
        return res;
      } catch (err) {
        setError(err.message || 'Request failed');
        return null;
      } finally {
        setLoading(false);
      }
    },
    [apiFn]
  );

  return { data, loading, error, execute, setError };
}
