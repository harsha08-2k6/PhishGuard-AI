import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { Button } from '../components/common/Button';
import { Card, MetricCard } from '../components/common/Card';
import { DataTable } from '../components/common/DataTable';
import { ErrorMessage } from '../components/feedback/ErrorMessage';
import { SkeletonMetricCard, SkeletonTable } from '../components/feedback/Skeleton';
import { SelectDropdown } from '../components/forms/SelectDropdown';
import { TextInput } from '../components/forms/TextInput';
import { phishingService } from '../services/phishingService';
import { formatDateTime } from '../utils/formatters';

const PAGE_SIZE = 10;
const RISK_RANK = { CRITICAL: 4, HIGH: 3, MEDIUM: 2, LOW: 1 };

export function BrandShieldPage() {
  const [summary, setSummary] = useState({
    submissions_inspected: 0,
    brand_lookalike_signals: 0,
    high_severity_impersonations: 0,
    punycode_unicode_hits: 0,
  });
  const [records, setRecords] = useState([]);
  const [inspectedSubmissions, setInspectedSubmissions] = useState([]);
  const [availableBrands, setAvailableBrands] = useState([]);
  const [availableTypes, setAvailableTypes] = useState([]);

  const [search, setSearch] = useState('');
  const [brandFilter, setBrandFilter] = useState('');
  const [typeFilter, setTypeFilter] = useState('');
  const [riskFilter, setRiskFilter] = useState('');
  const [sortBy, setSortBy] = useState('submitted_at');
  const [sortDir, setSortDir] = useState('desc');
  const [page, setPage] = useState(1);

  const [showInspected, setShowInspected] = useState(false);
  const [selectedRecord, setSelectedRecord] = useState(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState('');
  const inFlightRef = useRef(false);

  const loadBrandShield = useCallback(async (isRefresh = false) => {
    if (inFlightRef.current) return;
    inFlightRef.current = true;
    if (isRefresh) setRefreshing(true);
    else setLoading(true);
    setError('');

    try {
      const res = await phishingService.getBrandShield();
      const payload = res.data || {};
      setSummary(
        payload.summary || {
          submissions_inspected: 0,
          brand_lookalike_signals: 0,
          high_severity_impersonations: 0,
          punycode_unicode_hits: 0,
        }
      );
      setRecords(payload.records || []);
      setInspectedSubmissions(payload.inspected_submissions || []);
      setAvailableBrands(payload.available_brands || []);
      setAvailableTypes(payload.available_detection_types || []);
    } catch (err) {
      setError(`Unable to load BrandShield intelligence: ${err.message}`);
    } finally {
      inFlightRef.current = false;
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    loadBrandShield(false);
  }, [loadBrandShield]);

  const hasActiveFilters = Boolean(search.trim() || brandFilter || typeFilter || riskFilter);

  const filteredAndSorted = useMemo(() => {
    const q = search.trim().toLowerCase();
    const filtered = records.filter((r) => {
      if (brandFilter && r.suspected_brand.toLowerCase() !== brandFilter.toLowerCase()) return false;
      if (typeFilter && r.detection_type.toLowerCase() !== typeFilter.toLowerCase()) return false;
      if (riskFilter && r.risk_level.toUpperCase() !== riskFilter.toUpperCase()) return false;
      if (q) {
        const hay = [
          r.suspected_brand,
          r.detected_domain,
          r.trusted_domain,
          r.detection_type,
          r.evidence_summary,
        ]
          .filter(Boolean)
          .join(' ')
          .toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });

    return [...filtered].sort((a, b) => {
      const mul = sortDir === 'asc' ? 1 : -1;
      if (sortBy === 'risk_level') {
        const diff = (RISK_RANK[a.risk_level] || 0) - (RISK_RANK[b.risk_level] || 0);
        return (diff !== 0 ? diff : (a.risk_score || 0) - (b.risk_score || 0)) * mul;
      }
      return (new Date(a.submitted_at || 0) - new Date(b.submitted_at || 0)) * mul;
    });
  }, [records, search, brandFilter, typeFilter, riskFilter, sortBy, sortDir]);

  const totalPages = Math.max(1, Math.ceil(filteredAndSorted.length / PAGE_SIZE));
  const pagedRecords = filteredAndSorted.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE);

  const resetFilters = () => {
    setSearch('');
    setBrandFilter('');
    setTypeFilter('');
    setRiskFilter('');
    setPage(1);
  };

  const riskBadgeClass = (level) => {
    if (level === 'CRITICAL') return 'badge-critical';
    if (level === 'HIGH') return 'badge-phishing';
    if (level === 'MEDIUM') return 'badge-suspicious';
    return 'badge-legitimate';
  };

  const evidenceColumns = [
    {
      key: 'suspected_brand',
      label: 'Suspected Brand',
      render: (r) => <span className="font-medium text-text-primary">{r.suspected_brand}</span>,
    },
    {
      key: 'detected_domain',
      label: 'Detected Domain',
      render: (r) => <code className="code-inline">{r.detected_domain}</code>,
    },
    {
      key: 'trusted_domain',
      label: 'Original / Trusted Domain',
      render: (r) => <code className="code-inline">{r.trusted_domain}</code>,
    },
    {
      key: 'similarity_score',
      label: 'Similarity (Heuristic)',
      align: 'center',
      render: (r) =>
        r.similarity_score !== null && r.similarity_score !== undefined ? (
          <span className="font-mono text-[12px] font-medium text-text-primary">
            {Math.round(r.similarity_score * 100)}%
          </span>
        ) : (
          <span className="text-[12px] text-text-muted">—</span>
        ),
    },
    {
      key: 'detection_type',
      label: 'Detection Type',
      render: (r) => <span className="text-[12px] text-text-secondary">{r.detection_type}</span>,
    },
    {
      key: 'risk_level',
      label: 'Risk Level',
      render: (r) => <span className={`badge ${riskBadgeClass(r.risk_level)}`}>{r.risk_level}</span>,
    },
    {
      key: 'evidence_summary',
      label: 'Evidence Summary',
      render: (r) => (
        <span className="block max-w-[240px] truncate text-[12px] text-text-secondary" title={r.evidence_summary}>
          {r.evidence_summary}
        </span>
      ),
    },
    {
      key: 'submitted_at',
      label: 'Submission Date',
      render: (r) => <span className="text-[12px] text-text-secondary">{formatDateTime(r.submitted_at)}</span>,
    },
    {
      key: 'action',
      label: 'Action',
      align: 'right',
      render: (r) => (
        <button
          type="button"
          onClick={() => setSelectedRecord(r)}
          className="text-[12px] font-medium text-accent-primary hover:underline"
        >
          Inspect
        </button>
      ),
    },
  ];

  const inspectedColumns = [
    {
      key: 'target',
      label: 'Submission Target',
      render: (s) => <span className="block max-w-[260px] truncate font-medium text-text-primary">{s.target}</span>,
    },
    {
      key: 'domain',
      label: 'Domain',
      render: (s) => <code className="code-inline">{s.domain}</code>,
    },
    {
      key: 'source_channel',
      label: 'Channel',
      render: (s) => <span className="text-[12px] text-text-secondary">{s.source_channel}</span>,
    },
    {
      key: 'classification',
      label: 'Classification',
      render: (s) => (
        <span
          className={`badge ${
            {
              PHISHING: 'badge-phishing',
              SUSPICIOUS: 'badge-suspicious',
              LIKELY_LEGITIMATE: 'badge-legitimate',
              INCONCLUSIVE: 'badge-inconclusive',
            }[s.classification] || 'badge-status'
          }`}
        >
          {s.classification}
        </span>
      ),
    },
    {
      key: 'risk_score',
      label: 'Score',
      render: (s) => <span className="font-mono text-[12px]">{s.risk_score}/100</span>,
    },
    {
      key: 'submitted_at',
      label: 'Submitted',
      render: (s) => <span className="text-[12px] text-text-secondary">{formatDateTime(s.submitted_at)}</span>,
    },
    {
      key: 'detail_path',
      label: '',
      align: 'right',
      render: (s) => (
        <Link to={s.detail_path} className="text-[12px] font-medium text-accent-primary hover:underline">
          Open Report
        </Link>
      ),
    },
  ];

  return (
    <div className="container-app space-y-5">
      <div className="page-header">
        <div>
          <h1 className="page-title">BrandShield Intelligence</h1>
          <p className="page-subtitle">
            Lookalike domain detection, display-name impersonation, and punycode/Unicode findings across reported submissions.
          </p>
        </div>
        <Button
          variant="outline"
          size="sm"
          disabled={loading || refreshing}
          onClick={() => loadBrandShield(true)}
        >
          {refreshing ? 'Refreshing...' : 'Refresh'}
        </Button>
      </div>

      <ErrorMessage message={error} />

      {loading ? (
        <>
          <div className="grid gap-3 sm:grid-cols-4">
            <SkeletonMetricCard /><SkeletonMetricCard /><SkeletonMetricCard /><SkeletonMetricCard />
          </div>
          <SkeletonTable rows={5} columns={8} />
        </>
      ) : (
        <>
          {/* 4 KPI Cards */}
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            <button
              type="button"
              onClick={() => setShowInspected((prev) => !prev)}
              className="text-left focus:outline-none"
              aria-expanded={showInspected}
            >
              <MetricCard
                title="Submissions Inspected"
                value={summary.submissions_inspected}
                subtitle={showInspected ? 'Click to hide inspected list' : 'Click to view all inspected items'}
                className={`transition-colors hover:border-accent-primary ${showInspected ? 'border-accent-primary' : ''}`}
              />
            </button>
            <MetricCard
              title="Brand / Lookalike Signals"
              value={summary.brand_lookalike_signals}
              subtitle="Detected impersonation evidence"
              accent="warning"
            />
            <MetricCard
              title="High-Severity Impersonation"
              value={summary.high_severity_impersonations}
              subtitle="High / critical risk classifications"
              accent="critical"
            />
            <MetricCard
              title="Punycode / Unicode Hits"
              value={summary.punycode_unicode_hits}
              subtitle="IDN & homoglyph findings"
              accent="info"
            />
          </div>

          {/* Clickable KPI Drawer: All Inspected Submissions */}
          {showInspected && (
            <Card
              title={`All Inspected Submissions (${inspectedSubmissions.length})`}
              subtitle="Emails and websites evaluated by the centralized BrandShield & identity engine"
              action={
                <Button variant="ghost" size="sm" onClick={() => setShowInspected(false)}>
                  Close
                </Button>
              }
            >
              <DataTable
                columns={inspectedColumns}
                rows={inspectedSubmissions}
                emptyMessage="No emails or websites have been submitted for inspection yet."
              />
            </Card>
          )}

          {/* Filter & Search Bar (shown when records exist) */}
          {records.length > 0 && (
            <div className="rounded-lg border border-border bg-bg-card p-4">
              <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
                <TextInput
                  label="Search"
                  placeholder="Brand, domain, evidence..."
                  value={search}
                  onChange={(e) => {
                    setSearch(e.target.value);
                    setPage(1);
                  }}
                />
                <SelectDropdown
                  label="Suspected Brand"
                  value={brandFilter}
                  onChange={(e) => {
                    setBrandFilter(e.target.value);
                    setPage(1);
                  }}
                  options={[
                    { value: '', label: 'All Brands' },
                    ...availableBrands.map((b) => ({ value: b, label: b })),
                  ]}
                />
                <SelectDropdown
                  label="Detection Type"
                  value={typeFilter}
                  onChange={(e) => {
                    setTypeFilter(e.target.value);
                    setPage(1);
                  }}
                  options={[
                    { value: '', label: 'All Types' },
                    ...availableTypes.map((t) => ({ value: t, label: t })),
                  ]}
                />
                <SelectDropdown
                  label="Risk Level"
                  value={riskFilter}
                  onChange={(e) => {
                    setRiskFilter(e.target.value);
                    setPage(1);
                  }}
                  options={[
                    { value: '', label: 'All Levels' },
                    { value: 'CRITICAL', label: 'CRITICAL' },
                    { value: 'HIGH', label: 'HIGH' },
                    { value: 'MEDIUM', label: 'MEDIUM' },
                    { value: 'LOW', label: 'LOW' },
                  ]}
                />
                <div className="flex flex-col justify-end gap-1.5">
                  <label className="label">Sort</label>
                  <div className="flex gap-1.5">
                    <select
                      aria-label="Sort BrandShield records"
                      value={sortBy}
                      onChange={(e) => setSortBy(e.target.value)}
                      className="select flex-1"
                    >
                      <option value="submitted_at">Date</option>
                      <option value="risk_level">Risk Level</option>
                    </select>
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => setSortDir((d) => (d === 'desc' ? 'asc' : 'desc'))}
                    >
                      {sortDir === 'desc' ? 'Desc' : 'Asc'}
                    </Button>
                  </div>
                </div>
              </div>
              {hasActiveFilters && (
                <div className="mt-3 flex items-center justify-between border-t border-border-subtle pt-2.5 text-[12px] text-text-secondary">
                  <span>Showing {filteredAndSorted.length} of {records.length} detections</span>
                  <Button variant="ghost" size="sm" onClick={resetFilters}>
                    Reset Filters
                  </Button>
                </div>
              )}
            </div>
          )}

          {/* Empty State vs Evidence Table */}
          {records.length === 0 ? (
            <div className="empty-state py-12">
              <div className="flex h-11 w-11 items-center justify-center rounded-lg border border-border bg-bg-card text-accent-primary">
                <svg className="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={1.75}
                    d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z"
                  />
                </svg>
              </div>
              <p className="empty-state-title">No brand impersonation indicators found in stored reports</p>
              <p className="empty-state-description max-w-md">
                Submit a suspicious email, raw <code className="code-inline">.eml</code> file, or website URL to run
                BrandShield lookalike, homoglyph, and display-name analysis.
              </p>
              <div className="mt-2 flex flex-wrap justify-center gap-2">
                <Link to="/" className="btn-primary btn-sm">Submit Email / .eml</Link>
                <Link to="/admin/reports" className="btn-outline btn-sm">View Email &amp; URL Reports</Link>
              </div>
            </div>
          ) : filteredAndSorted.length === 0 ? (
            <div className="empty-state py-10">
              <p className="empty-state-title">No BrandShield records match your filters</p>
              <p className="empty-state-description">Try clearing the search query or adjusting the brand/risk filters.</p>
              <Button variant="outline" size="sm" onClick={resetFilters}>Reset Filters</Button>
            </div>
          ) : (
            <>
              <DataTable columns={evidenceColumns} rows={pagedRecords} />
              {filteredAndSorted.length > PAGE_SIZE && (
                <div className="flex items-center justify-between text-[12px] text-text-secondary">
                  <span>
                    Showing {(page - 1) * PAGE_SIZE + 1}–{Math.min(page * PAGE_SIZE, filteredAndSorted.length)} of{' '}
                    {filteredAndSorted.length}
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

          {/* Brand Impersonation Investigation Details Panel */}
          {selectedRecord && (
            <Card
              title={`BrandShield Investigation: ${selectedRecord.detected_domain}`}
              subtitle={`${selectedRecord.detection_type} · Heuristic Risk ${selectedRecord.risk_score}/100`}
              action={
                <div className="flex items-center gap-2">
                  <Link to={selectedRecord.detail_path} className="btn-outline btn-sm">
                    Open Full Report
                  </Link>
                  <Button variant="ghost" size="sm" onClick={() => setSelectedRecord(null)}>
                    Close
                  </Button>
                </div>
              }
            >
              <div className="space-y-4">
                <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
                  <div className="rounded-md border border-border-subtle bg-bg-primary p-3">
                    <p className="text-[11px] font-medium uppercase text-text-secondary">Suspected Brand</p>
                    <p className="mt-1 text-[13px] font-semibold text-text-primary">{selectedRecord.suspected_brand}</p>
                  </div>
                  <div className="rounded-md border border-border-subtle bg-bg-primary p-3">
                    <p className="text-[11px] font-medium uppercase text-text-secondary">Detected vs. Normalized</p>
                    <p className="mt-1 font-mono text-[12px] text-text-primary break-all">
                      {selectedRecord.detected_domain}
                      <span className="block text-text-secondary">norm: {selectedRecord.normalized_domain}</span>
                    </p>
                  </div>
                  <div className="rounded-md border border-border-subtle bg-bg-primary p-3">
                    <p className="text-[11px] font-medium uppercase text-text-secondary">Trusted Reference Domain</p>
                    <p className="mt-1 font-mono text-[12px] text-text-primary">{selectedRecord.trusted_domain}</p>
                  </div>
                  <div className="rounded-md border border-border-subtle bg-bg-primary p-3">
                    <p className="text-[11px] font-medium uppercase text-text-secondary">Heuristic Similarity</p>
                    <p className="mt-1 font-mono text-[13px] font-semibold text-text-primary">
                      {selectedRecord.similarity_score !== null && selectedRecord.similarity_score !== undefined
                        ? `${Math.round(selectedRecord.similarity_score * 100)}%`
                        : 'N/A'}
                    </p>
                    <p className="text-[11px] text-text-muted">Lexical heuristic, not a probability</p>
                  </div>
                </div>

                <div className="grid gap-3 sm:grid-cols-3">
                  <div className="rounded-md border border-border-subtle bg-bg-primary p-3">
                    <p className="text-[11px] font-medium uppercase text-text-secondary">Character Differences</p>
                    <p className="mt-1 font-mono text-[12px] text-text-primary">{selectedRecord.char_differences}</p>
                  </div>
                  <div className="rounded-md border border-border-subtle bg-bg-primary p-3">
                    <p className="text-[11px] font-medium uppercase text-text-secondary">Unicode / Punycode</p>
                    <p className="mt-1 font-mono text-[12px] text-text-primary">{selectedRecord.unicode_punycode}</p>
                  </div>
                  <div className="rounded-md border border-border-subtle bg-bg-primary p-3">
                    <p className="text-[11px] font-medium uppercase text-text-secondary">Subdomains &amp; Keywords</p>
                    <p className="mt-1 font-mono text-[12px] text-text-primary">
                      {[...(selectedRecord.subdomains || []), ...(selectedRecord.suspicious_keywords || [])].join(', ') || 'None'}
                    </p>
                  </div>
                </div>

                <div className="rounded-md border border-border-subtle bg-bg-primary p-3">
                  <p className="text-[11px] font-medium uppercase text-text-secondary">Detection Evidence &amp; Risk Context</p>
                  <p className="mt-1 text-[13px] text-text-primary">{selectedRecord.evidence_summary}</p>
                  <p className="mt-1 text-[11px] text-text-muted">
                    Classification: <strong>{selectedRecord.classification}</strong> ({selectedRecord.risk_level}). Lexical
                    similarity alone does not prove malicious intent; verify whether the domain belongs to an authorised
                    third-party service.
                  </p>
                </div>

                {selectedRecord.threat_intel_matches?.length > 0 && (
                  <div className="rounded-md border border-critical/25 bg-critical/5 p-3">
                    <p className="text-[11px] font-semibold uppercase text-critical">Threat Intelligence Matches</p>
                    <ul className="mt-1 space-y-1 text-[12px] text-text-primary">
                      {selectedRecord.threat_intel_matches.map((m, idx) => (
                        <li key={idx} className="font-mono">
                          [{m.provider}] {m.matched_indicator} ({m.match_category})
                        </li>
                      ))}
                    </ul>
                  </div>
                )}

                <div>
                  <p className="mb-1.5 text-[11px] font-medium uppercase text-text-secondary">Recommended Security Actions</p>
                  <ul className="list-disc list-inside space-y-1 text-[12px] text-text-secondary">
                    {(selectedRecord.recommended_actions || []).map((act, idx) => (
                      <li key={idx}>{act}</li>
                    ))}
                  </ul>
                </div>
              </div>
            </Card>
          )}
        </>
      )}
    </div>
  );
}
