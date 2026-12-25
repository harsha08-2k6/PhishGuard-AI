import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Button } from '../components/common/Button';
import { Card } from '../components/common/Card';
import { DataTable } from '../components/common/DataTable';
import { ErrorMessage } from '../components/feedback/ErrorMessage';
import { SkeletonTable } from '../components/feedback/Skeleton';
import { SuccessMessage } from '../components/feedback/SuccessMessage';
import { SelectDropdown } from '../components/forms/SelectDropdown';
import { phishingService } from '../services/phishingService';
import { formatDateTime } from '../utils/formatters';

export function CampaignsPage() {
  const [campaigns, setCampaigns] = useState([]);
  const [selected, setSelected] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  const loadCampaigns = async () => {
    setLoading(true);
    setError('');
    try {
      const res = await phishingService.getCampaigns();
      const list = res.data || [];
      setCampaigns(list);
      if (list.length > 0 && !selected) {
        const detail = await phishingService.getCampaignDetail(list[0].campaign_id);
        setSelected(detail.data);
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadCampaigns();
  }, []);

  const handleSelectCampaign = async (cid) => {
    setError('');
    try {
      const res = await phishingService.getCampaignDetail(cid);
      setSelected(res.data);
    } catch (err) {
      setError(err.message);
    }
  };

  const handleStatusChange = async (newStatus) => {
    if (!selected) return;
    setError('');
    setSuccess('');
    try {
      await phishingService.updateCampaignStatus(selected.campaign_id, newStatus);
      setSuccess(`Campaign status updated to ${newStatus}.`);
      const detail = await phishingService.getCampaignDetail(selected.campaign_id);
      setSelected(detail.data);
      loadCampaigns();
    } catch (err) {
      setError(err.message);
    }
  };

  const handleCreateOrgAlert = async () => {
    if (!selected) return;
    setError('');
    setSuccess('');
    try {
      await phishingService.createAlert({
        campaign_id: selected.campaign_id,
        title: `SECURITY ALERT: ${selected.title}`,
        message: `Multiple employees (${selected.report_count} reports) have reported emails sharing indicator(s): ${selected.shared_indicators.join(', ')}. Do not provide credentials or approve payments via these messages. Verify unexpected requests through official channels.`,
        severity: selected.risk_level,
        shared_indicators: selected.shared_indicators,
        recommended_steps: [
          'Do not click links or open attachments in matching emails.',
          'Verify financial or credential requests via official internal channels.',
        ],
      });
      setSuccess('Organisational security alert published.');
    } catch (err) {
      setError(err.message);
    }
  };

  const columns = [
    { key: 'title', label: 'Campaign', render: (c) => <span className="font-medium text-text-primary">{c.title}</span> },
    { key: 'report_count', label: 'Reports', align: 'center', render: (c) => <span className="font-mono">{c.report_count}</span> },
    { key: 'risk_level', label: 'Severity', render: (c) => (
      <span className={`badge ${{
        CRITICAL: 'badge-critical',
        HIGH: 'badge-high',
        MEDIUM: 'badge-medium',
        LOW: 'badge-low',
      }[c.risk_level] || 'badge-status'}`}>{c.risk_level}</span>
    )},
    { key: 'status', label: 'Status', render: (c) => (
      <span className={`badge ${{
        NEW: 'badge-status-new',
        UNDER_INVESTIGATION: 'badge-status-under_investigation',
        CONFIRMED: 'badge-status-confirmed',
        FALSE_POSITIVE: 'badge-status-false_positive',
        RESOLVED: 'badge-status-resolved',
      }[c.status] || 'badge-status'}`}>{c.status}</span>
    )},
    { key: 'shared_indicators', label: 'Shared Indicators', render: (c) => (
      <code className="code-inline inline-block max-w-xs truncate">{(c.shared_indicators || []).join(', ') || '—'}</code>
    )},
    { key: 'latest_reported_at', label: 'Last Seen', render: (c) => <span className="text-[12px] text-text-secondary">{formatDateTime(c.latest_reported_at)}</span> },
    {
      key: 'action',
      label: '',
      align: 'right',
      render: (c) => (
        <Button variant="outline" size="sm" onClick={() => handleSelectCampaign(c.campaign_id)}>
          Inspect
        </Button>
      ),
    },
  ];

  return (
    <div className="container-app space-y-6">
      <div className="page-header">
        <div>
          <h1 className="page-title">Attack Campaigns</h1>
          <p className="page-subtitle">
            Cross-email and URL correlation clustering related reports sharing suspicious infrastructure or patterns.
          </p>
        </div>
        <Button variant="outline" size="sm" onClick={loadCampaigns}>Refresh</Button>
      </div>

      <ErrorMessage message={error} />
      <SuccessMessage message={success} />

      {loading ? (
        <SkeletonTable rows={4} columns={7} />
      ) : (
        <DataTable
          columns={columns}
          rows={campaigns}
          emptyMessage="No coordinated campaigns detected yet. Submit 2+ related suspicious emails or URLs to trigger correlation."
        />
      )}

      {selected && (
        <Card
          title={`Campaign Investigation: ${selected.title}`}
          subtitle={`Campaign ID: ${selected.campaign_id}`}
          action={
            <Button size="sm" onClick={handleCreateOrgAlert}>
              Publish Organisational Alert
            </Button>
          }
        >
          <div className="space-y-5">
            <div className="grid gap-3 sm:grid-cols-4">
              <div className="rounded-md border border-border-subtle bg-bg-primary p-3">
                <p className="text-[11px] font-medium uppercase text-text-secondary">Shared Indicators</p>
                <p className="mt-1 font-mono text-[12px] text-warning break-all">{(selected.shared_indicators || []).join(', ') || '—'}</p>
              </div>
              <div className="rounded-md border border-border-subtle bg-bg-primary p-3">
                <p className="text-[11px] font-medium uppercase text-text-secondary">Sender Domains</p>
                <p className="mt-1 font-mono text-[12px] text-text-primary break-all">{(selected.related_sender_domains || []).join(', ') || '—'}</p>
              </div>
              <div className="rounded-md border border-border-subtle bg-bg-primary p-3">
                <p className="text-[11px] font-medium uppercase text-text-secondary">URL Domains</p>
                <p className="mt-1 font-mono text-[12px] text-text-primary break-all">{(selected.related_url_domains || []).join(', ') || '—'}</p>
              </div>
              <div className="rounded-md border border-border-subtle bg-bg-primary p-3">
                <SelectDropdown
                  id="campaign-status"
                  label="Investigation Status"
                  value={selected.status}
                  onChange={(e) => handleStatusChange(e.target.value)}
                  options={[
                    { value: 'NEW', label: 'NEW' },
                    { value: 'UNDER_INVESTIGATION', label: 'UNDER_INVESTIGATION' },
                    { value: 'CONFIRMED', label: 'CONFIRMED' },
                    { value: 'FALSE_POSITIVE', label: 'FALSE_POSITIVE' },
                    { value: 'RESOLVED', label: 'RESOLVED' },
                  ]}
                />
              </div>
            </div>

            <div>
              <p className="mb-2 text-[12px] font-semibold uppercase tracking-wider text-text-secondary">Supporting Correlation Evidence</p>
              <ul className="space-y-1.5">
                {(selected.supporting_evidence || []).map((ev, i) => (
                  <li key={i} className="evidence-item evidence-confirmed">{ev}</li>
                ))}
                {(!selected.supporting_evidence || selected.supporting_evidence.length === 0) && (
                  <p className="text-[13px] text-text-muted">No supporting evidence recorded.</p>
                )}
              </ul>
            </div>

            <div>
              <p className="mb-2 text-[12px] font-semibold uppercase tracking-wider text-text-secondary">
                Connected Reports ({selected.connected_reports?.length || 0})
              </p>
              <div className="divide-y divide-border-subtle rounded-md border border-border bg-bg-primary">
                {(selected.connected_reports || []).map((rep) => (
                  <div key={rep.report_id} className="flex flex-wrap items-center justify-between gap-2 px-3.5 py-2.5 text-[13px]">
                    <div className="min-w-0 flex-1">
                      <span className="font-medium text-text-primary truncate block">{rep.subject}</span>
                      <span className="text-[12px] text-text-secondary">
                        from <code className="code-inline">{rep.sender_address}</code> ({rep.reporter_name})
                      </span>
                    </div>
                    <Link to={`/reports/${rep.report_id}`} className="text-[12px] font-medium text-accent-primary hover:underline whitespace-nowrap">
                      Inspect ({rep.classification} {rep.risk_score}/100)
                    </Link>
                  </div>
                ))}
                {(!selected.connected_reports || selected.connected_reports.length === 0) && (
                  <p className="p-3 text-[13px] text-text-muted">No connected reports.</p>
                )}
              </div>
            </div>
          </div>
        </Card>
      )}
    </div>
  );
}
