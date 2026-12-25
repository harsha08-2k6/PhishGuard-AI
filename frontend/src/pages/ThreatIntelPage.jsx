import { useEffect, useState } from 'react';
import { Button } from '../components/common/Button';
import { DataTable } from '../components/common/DataTable';
import { ErrorMessage } from '../components/feedback/ErrorMessage';
import { SkeletonTable } from '../components/feedback/Skeleton';
import { SuccessMessage } from '../components/feedback/SuccessMessage';
import { phishingService } from '../services/phishingService';
import { formatDateTime } from '../utils/formatters';

export function ThreatIntelPage() {
  const [sources, setSources] = useState([]);
  const [indicators, setIndicators] = useState([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState('');
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  const loadAll = async () => {
    setLoading(true);
    setError('');
    try {
      const [sRes, iRes] = await Promise.all([
        phishingService.getIntelSources(),
        phishingService.getTopIndicators(25),
      ]);
      setSources(
        (sRes.data || []).filter((s) => s.provider_name?.toLowerCase() === 'openphish')
      );
      setIndicators(iRes.data || []);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAll();
  }, []);

  const handleRefresh = async (providerName) => {
    setRefreshing(providerName);
    setError('');
    setSuccess('');
    try {
      const res = await phishingService.refreshIntelSource(providerName);
      if (res.data?.refreshed) {
        setSuccess(`Refreshed '${providerName}' (${res.data.indicator_count ?? 0} indicators).`);
      } else {
        setError(`Could not refresh '${providerName}': ${res.data?.error || 'Unavailable'}`);
      }
      loadAll();
    } catch (err) {
      setError(err.message);
    } finally {
      setRefreshing('');
    }
  };

  const sourceColumns = [
    { key: 'provider_name', label: 'Provider', render: (s) => <span className="font-semibold uppercase text-text-primary">{s.provider_name}</span> },
    { key: 'source_type', label: 'Feed Type', render: (s) => <span className="text-[12px] text-text-secondary">{s.source_type}</span> },
    { key: 'is_available', label: 'Status', render: (s) => (
      <span className={`badge ${s.is_available ? 'badge-status-completed' : 'badge-status-pending'}`}>
        {s.is_available ? 'Connected' : 'Unavailable'}
      </span>
    )},
    { key: 'credentials_configured', label: 'Credentials', render: (s) => (
      <span className="text-[12px] text-text-secondary">{s.credentials_configured ? 'Configured' : 'Not Configured'}</span>
    )},
    { key: 'indicator_count', label: 'Cached Indicators', align: 'center', render: (s) => (
      <span className="font-mono text-[13px] font-medium text-text-primary">{s.indicator_count}</span>
    )},
    { key: 'last_successful_update', label: 'Last Sync', render: (s) => (
      <span className="text-[12px] text-text-secondary">{formatDateTime(s.last_successful_update)}</span>
    )},
    {
      key: 'action',
      label: '',
      align: 'right',
      render: (s) => (
        <Button
          variant="outline"
          size="sm"
          disabled={refreshing === s.provider_name}
          onClick={() => handleRefresh(s.provider_name)}
        >
          {refreshing === s.provider_name ? 'Syncing...' : 'Sync Feed'}
        </Button>
      ),
    },
  ];

  const indicatorColumns = [
    { key: 'indicator', label: 'Indicator Value', render: (r) => <code className="code-inline">{r.indicator}</code> },
    { key: 'type', label: 'Type', render: (r) => <span className="font-mono text-[12px] text-text-secondary">{r.type}</span> },
    {
      key: 'is_suspicious',
      label: 'Assessment',
      render: (r) => (
        <span className={`badge ${r.is_suspicious ? 'badge-phishing' : 'badge-inconclusive'}`}>
          {r.is_suspicious ? 'Suspicious' : 'Observed Only'}
        </span>
      ),
    },
    { key: 'report_count', label: 'Distinct Reports', align: 'center', render: (r) => (
      <span className="font-mono text-[13px] font-medium text-text-primary">{r.report_count}</span>
    )},
  ];

  return (
    <div className="container-app space-y-6">
      <div className="page-header">
        <div>
          <h1 className="page-title">Threat Intelligence</h1>
          <p className="page-subtitle">
            OpenPhish threat feed integration and indicators extracted from submitted reports.
          </p>
        </div>
        <Button variant="outline" size="sm" onClick={loadAll}>Refresh View</Button>
      </div>

      <ErrorMessage message={error} />
      <SuccessMessage message={success} />

      <section className="space-y-3">
        <div>
          <h2 className="text-[17px] font-semibold text-text-primary">External Feed Integrations</h2>
          <p className="text-[12px] text-text-secondary">Live connection state and synchronization metrics</p>
        </div>
        {loading && sources.length === 0 ? (
          <SkeletonTable rows={3} columns={7} />
        ) : (
          <DataTable columns={sourceColumns} rows={sources} emptyMessage="No threat intelligence providers configured." />
        )}
      </section>

      <section className="space-y-3">
        <div>
          <h2 className="text-[17px] font-semibold text-text-primary">Observed Indicators ({indicators.length})</h2>
          <p className="text-[12px] text-text-secondary">Domains, hosts, and URLs extracted across reported submissions</p>
        </div>
        {loading ? (
          <SkeletonTable rows={5} columns={4} />
        ) : (
          <DataTable
            columns={indicatorColumns}
            rows={indicators}
            emptyMessage="No indicators extracted yet. Submit an email or website report to populate indicator intelligence."
          />
        )}
      </section>
    </div>
  );
}
