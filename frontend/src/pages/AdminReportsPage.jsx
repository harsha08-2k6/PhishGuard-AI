import { useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { Button } from '../components/common/Button';
import { DataTable } from '../components/common/DataTable';
import { ErrorMessage } from '../components/feedback/ErrorMessage';
import { SkeletonTable } from '../components/feedback/Skeleton';
import { SelectDropdown } from '../components/forms/SelectDropdown';
import { TextInput } from '../components/forms/TextInput';
import { phishingService } from '../services/phishingService';
import { formatDateTime } from '../utils/formatters';

const PAGE_SIZE = 12;

export function AdminReportsPage() {
  const [rows, setRows] = useState([]);
  const [search, setSearch] = useState('');
  const [classification, setClassification] = useState('');
  const [status, setStatus] = useState('');
  const [channel, setChannel] = useState('');
  const [minRisk, setMinRisk] = useState('');
  const [date, setDate] = useState('');
  const [sortBy, setSortBy] = useState('created_at');
  const [sortDir, setSortDir] = useState('desc');
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const fetchReports = async () => {
    setLoading(true);
    setError('');
    try {
      const params = {};
      if (classification) params.classification = classification;
      if (status) params.investigation_status = status;
      if (channel) params.source_channel = channel;
      if (minRisk !== '') params.min_risk = Number(minRisk);
      if (date) params.date = date;
      const res = await phishingService.getReports(params);
      setRows(res.data || []);
      setPage(1);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchReports();
  }, []);

  const handleReset = () => {
    setSearch('');
    setClassification('');
    setStatus('');
    setChannel('');
    setMinRisk('');
    setDate('');
    setPage(1);
  };

  const filteredAndSorted = useMemo(() => {
    const q = search.trim().toLowerCase();
    const filtered = q
      ? rows.filter((r) =>
          [r.report_id, r.sender_address, r.reported_url, r.subject, r.reporter_name]
            .filter(Boolean)
            .some((v) => String(v).toLowerCase().includes(q))
        )
      : rows;

    return [...filtered].sort((a, b) => {
      const mul = sortDir === 'asc' ? 1 : -1;
      if (sortBy === 'risk_score') {
        return ((a.risk_score || 0) - (b.risk_score || 0)) * mul;
      }
      return (new Date(a.created_at || 0) - new Date(b.created_at || 0)) * mul;
    });
  }, [rows, search, sortBy, sortDir]);

  const totalPages = Math.max(1, Math.ceil(filteredAndSorted.length / PAGE_SIZE));
  const pagedRows = filteredAndSorted.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE);

  const columns = [
    { key: 'report_id', label: 'Report ID', render: (r) => <code className="code-inline">{r.report_id.slice(0, 8)}</code> },
    { key: 'source_channel', label: 'Channel', render: (r) => (
      <span className="text-[12px] text-text-secondary">{r.source_channel === 'browser_extension' ? 'Extension' : 'Web'}</span>
    )},
    { key: 'reporter_name', label: 'Reporter' },
    { key: 'sender_address', label: 'Sender / URL', render: (r) => (
      <code className="code-inline inline-block max-w-[210px] truncate">{r.reported_url || r.sender_address}</code>
    )},
    { key: 'subject', label: 'Subject / Title', render: (r) => <span className="block max-w-[200px] truncate">{r.subject}</span> },
    { key: 'classification', label: 'Classification', render: (r) => (
      <span className={`badge ${{
        PHISHING: 'badge-phishing',
        SUSPICIOUS: 'badge-suspicious',
        LIKELY_LEGITIMATE: 'badge-legitimate',
        INCONCLUSIVE: 'badge-inconclusive',
      }[r.classification] || 'badge-status'}`}>{r.classification}</span>
    )},
    { key: 'risk_score', label: 'Risk', render: (r) => {
      let variant = 'low';
      if (r.risk_score >= 80) variant = 'critical';
      else if (r.risk_score >= 65) variant = 'high';
      else if (r.risk_score >= 30) variant = 'medium';
      return <span className={`risk-score risk-score-${variant}`}>{r.risk_score}/100</span>;
    }},
    { key: 'investigation_status', label: 'Status', render: (r) => (
      <span className={`badge ${{
        COMPLETED: 'badge-status-completed',
        PENDING: 'badge-status-pending',
        REVIEWED: 'badge-status-completed',
      }[r.investigation_status] || 'badge-status'}`}>{r.investigation_status}</span>
    )},
    { key: 'created_at', label: 'Detected', render: (r) => <span className="text-[12px] text-text-secondary">{formatDateTime(r.created_at)}</span> },
    {
      key: 'action',
      label: '',
      align: 'right',
      render: (r) => (
        <Link to={`/reports/${r.report_id}`} className="text-[12px] font-medium text-accent-primary hover:underline">
          Inspect
        </Link>
      ),
    },
  ];

  return (
    <div className="container-app space-y-5">
      <div className="page-header">
        <div>
          <h1 className="page-title">Email &amp; URL Reports</h1>
          <p className="page-subtitle">Search, filter, and triage all submitted email and browser extension investigations.</p>
        </div>
        <Button variant="outline" size="sm" onClick={fetchReports}>Refresh</Button>
      </div>

      {/* Compact Filter Bar */}
      <div className="rounded-lg border border-border bg-bg-card p-4">
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-6">
          <TextInput
            label="Search"
            placeholder="Sender, URL, subject, ID..."
            value={search}
            onChange={(e) => { setSearch(e.target.value); setPage(1); }}
          />
          <SelectDropdown
            label="Classification"
            value={classification}
            onChange={(e) => setClassification(e.target.value)}
            options={[
              { value: '', label: 'All' },
              { value: 'PHISHING', label: 'PHISHING' },
              { value: 'SUSPICIOUS', label: 'SUSPICIOUS' },
              { value: 'LIKELY_LEGITIMATE', label: 'LIKELY_LEGITIMATE' },
              { value: 'INCONCLUSIVE', label: 'INCONCLUSIVE' },
            ]}
          />
          <SelectDropdown
            label="Status"
            value={status}
            onChange={(e) => setStatus(e.target.value)}
            options={[
              { value: '', label: 'All' },
              { value: 'COMPLETED', label: 'COMPLETED' },
              { value: 'PENDING', label: 'PENDING' },
              { value: 'REVIEWED', label: 'REVIEWED' },
            ]}
          />
          <SelectDropdown
            label="Channel"
            value={channel}
            onChange={(e) => setChannel(e.target.value)}
            options={[
              { value: '', label: 'All Channels' },
              { value: 'web_portal', label: 'Web Portal' },
              { value: 'browser_extension', label: 'Browser Extension' },
            ]}
          />
          <TextInput
            label="Min Risk"
            type="number"
            min="0"
            max="100"
            placeholder="0 - 100"
            value={minRisk}
            onChange={(e) => setMinRisk(e.target.value)}
          />
          <TextInput
            label="Date"
            type="date"
            value={date}
            onChange={(e) => setDate(e.target.value)}
          />
        </div>
        <div className="mt-3 flex flex-wrap items-center justify-between gap-3 border-t border-border-subtle pt-3">
          <div className="flex items-center gap-2 text-[12px] text-text-secondary">
            <span>Sort by:</span>
            <select
              aria-label="Sort field"
              value={sortBy}
              onChange={(e) => setSortBy(e.target.value)}
              className="rounded border border-border bg-bg-elevated px-2 py-1 text-[12px] text-text-primary"
            >
              <option value="created_at">Detection Date</option>
              <option value="risk_score">Risk Score</option>
            </select>
            <button
              type="button"
              onClick={() => setSortDir((d) => (d === 'desc' ? 'asc' : 'desc'))}
              className="rounded border border-border bg-bg-elevated px-2 py-1 text-[12px] text-text-primary hover:bg-brand-beige/30"
            >
              {sortDir === 'desc' ? 'Descending' : 'Ascending'}
            </button>
          </div>
          <div className="flex items-center gap-2">
            <Button variant="ghost" size="sm" onClick={handleReset}>Reset</Button>
            <Button variant="primary" size="sm" onClick={fetchReports}>Apply Filters</Button>
          </div>
        </div>
      </div>

      <ErrorMessage message={error} />

      {loading ? (
        <SkeletonTable rows={6} columns={9} />
      ) : (
        <>
          <DataTable columns={columns} rows={pagedRows} emptyMessage="No reports match the active filters." />

          {filteredAndSorted.length > PAGE_SIZE && (
            <div className="flex items-center justify-between text-[12px] text-text-secondary">
              <span>
                Showing {(page - 1) * PAGE_SIZE + 1}–{Math.min(page * PAGE_SIZE, filteredAndSorted.length)} of {filteredAndSorted.length}
              </span>
              <div className="flex items-center gap-2">
                <Button variant="outline" size="sm" disabled={page <= 1} onClick={() => setPage((p) => p - 1)}>
                  Previous
                </Button>
                <span className="font-mono">Page {page} / {totalPages}</span>
                <Button variant="outline" size="sm" disabled={page >= totalPages} onClick={() => setPage((p) => p + 1)}>
                  Next
                </Button>
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
}
