import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Button } from '../components/common/Button';
import { Card, MetricCard } from '../components/common/Card';
import { DataTable } from '../components/common/DataTable';
import { ErrorMessage } from '../components/feedback/ErrorMessage';
import { SkeletonMetricCard, SkeletonTable } from '../components/feedback/Skeleton';
import { useAppContext } from '../context/AppContext';
import { phishingService } from '../services/phishingService';
import { formatDateTime } from '../utils/formatters';

export function BrowserExtensionPage() {
  const { activeShieldEnabled: shieldEnabled, setActiveShieldEnabled } = useAppContext();
  const [summary, setSummary] = useState({
    total_checked: 0,
    background_scans: 0,
    threats_detected: 0,
    suspicious_websites: 0,
    brand_impersonations: 0,
    last_scan_time: null,
  });
  const [recentScans, setRecentScans] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadActiveShield = async () => {
    setLoading(true);
    setError('');
    try {
      const res = await phishingService.getActiveShield();
      const data = res.data || {};
      if (data.summary) setSummary(data.summary);
      setRecentScans(data.recent_scans || []);
    } catch (err) {
      setError(`Unable to load Active Shield telemetry: ${err.message}`);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadActiveShield();
  }, []);

  const toggleShield = () => {
    setActiveShieldEnabled(!shieldEnabled);
  };

  const lastScanTime = summary.last_scan_time ? formatDateTime(summary.last_scan_time) : 'No scans recorded';

  const columns = [
    {
      key: 'url',
      label: 'Website / URL',
      render: (r) => <code className="code-inline inline-block max-w-[260px] truncate">{r.url}</code>,
    },
    { key: 'domain', label: 'Domain', render: (r) => <code className="code-inline">{r.domain || '—'}</code> },
    {
      key: 'source',
      label: 'Scan Mode',
      render: (r) => (
        <span className="text-[12px] text-text-secondary">
          {r.source === 'active_shield' ? 'Background Shield' : 'Manual Extension'}
        </span>
      ),
    },
    {
      key: 'active_shield_classification',
      label: 'Assessment',
      render: (r) => (
        <span
          className={`badge ${
            {
              PHISHING: 'badge-phishing',
              SUSPICIOUS: 'badge-suspicious',
              LIKELY_LEGITIMATE: 'badge-legitimate',
              INCONCLUSIVE: 'badge-inconclusive',
            }[r.classification] || 'badge-status'
          }`}
        >
          {r.active_shield_classification || r.classification}
        </span>
      ),
    },
    {
      key: 'risk_score',
      label: 'Risk',
      render: (r) => {
        let variant = 'low';
        if (r.risk_score >= 80) variant = 'critical';
        else if (r.risk_score >= 65) variant = 'high';
        else if (r.risk_score >= 30) variant = 'medium';
        return <span className={`risk-score risk-score-${variant}`}>{r.risk_score}/100</span>;
      },
    },
    {
      key: 'scanned_at',
      label: 'Scanned',
      render: (r) => <span className="text-[12px] text-text-secondary">{formatDateTime(r.scanned_at)}</span>,
    },
    {
      key: 'detail_path',
      label: '',
      align: 'right',
      render: (r) => (
        <Link to={r.detail_path} className="text-[12px] font-medium text-accent-primary hover:underline">
          Inspect
        </Link>
      ),
    },
  ];

  return (
    <div className="container-app space-y-5">
      <div className="page-header">
        <div>
          <h1 className="page-title">Active Shield &amp; Browser Protection</h1>
          <p className="page-subtitle">
            Automatic background website monitoring, BrandShield impersonation checks, and Chrome Manifest V3 telemetry.
          </p>
        </div>
        <Button variant="outline" size="sm" onClick={loadActiveShield}>Refresh</Button>
      </div>

      {/* Protection Status Banner */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 rounded-lg border border-border bg-bg-card px-5 py-4">
        <div className="flex items-center gap-3">
          <span className={`h-2.5 w-2.5 rounded-full ${shieldEnabled ? 'bg-success' : 'bg-critical'}`} />
          <div>
            <p className="text-[14px] font-semibold text-text-primary">
              Active Shield Status:{' '}
              <span className={shieldEnabled ? 'text-success' : 'text-critical'}>
                {shieldEnabled ? 'Protection Enabled' : 'Protection Disabled'}
              </span>
            </p>
            <p className="text-[12px] text-text-secondary">
              Last recorded scan: <span className="font-mono">{lastScanTime}</span> ·{' '}
              <span className="font-mono">{summary.background_scans}</span> automatic background scan(s)
            </p>
          </div>
        </div>
        <Button variant={shieldEnabled ? 'outline' : 'primary'} size="sm" onClick={toggleShield}>
          {shieldEnabled ? 'Disable Protection' : 'Enable Protection'}
        </Button>
      </div>

      <ErrorMessage message={error} />

      {loading ? (
        <>
          <div className="grid gap-3 sm:grid-cols-4">
            <SkeletonMetricCard /><SkeletonMetricCard /><SkeletonMetricCard /><SkeletonMetricCard />
          </div>
          <SkeletonTable rows={5} columns={7} />
        </>
      ) : (
        <>
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            <MetricCard title="Websites Checked" value={summary.total_checked} subtitle="Background + manual scans" />
            <MetricCard title="Threats Detected" value={summary.threats_detected} subtitle="High-risk phishing URLs" accent="critical" />
            <MetricCard title="Suspicious Websites" value={summary.suspicious_websites} subtitle="Requires analyst review" accent="warning" />
            <MetricCard title="Brand Impersonations" value={summary.brand_impersonations} subtitle="BrandShield detections" accent="info" />
          </div>

          <section className="space-y-3">
            <div>
              <h2 className="text-[17px] font-semibold text-text-primary">Recent Active Shield Activity</h2>
              <p className="text-[12px] text-text-secondary">Automatic background scans and extension-reported detections stored in SQLite</p>
            </div>
            <DataTable
              columns={columns}
              rows={recentScans}
              emptyMessage="No Active Shield scans recorded yet. Enable the Chrome extension and browse or analyse a website."
            />
          </section>

          <Card title="Chrome Extension Setup (Manifest V3)" subtitle="Load the PhishGuard AI extension with Active Shield in Chrome or Edge">
            <ol className="list-decimal list-inside space-y-1.5 text-[13px] text-text-secondary">
              <li>Open <code className="code-inline">chrome://extensions</code> and enable <strong className="text-text-primary">Developer mode</strong>.</li>
              <li>Click <strong className="text-text-primary">Load unpacked</strong> and select the <code className="code-inline">extension/</code> directory.</li>
              <li>Active Shield is enabled by default and monitors main-frame navigations automatically; toggle it anytime in the extension popup.</li>
            </ol>
          </Card>
        </>
      )}
    </div>
  );
}
