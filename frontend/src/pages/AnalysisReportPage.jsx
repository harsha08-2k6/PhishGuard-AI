import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { Button } from '../components/common/Button';
import { Card } from '../components/common/Card';
import { ErrorMessage } from '../components/feedback/ErrorMessage';
import { LoadingSpinner, SkeletonCard, SkeletonText } from '../components/feedback/Skeleton';
import { SuccessMessage } from '../components/feedback/SuccessMessage';
import { phishingService } from '../services/phishingService';
import { formatDateTime } from '../utils/formatters';

const BADGE_STYLES = {
  PHISHING: 'badge-phishing',
  SUSPICIOUS: 'badge-suspicious',
  LIKELY_LEGITIMATE: 'badge-legitimate',
  INCONCLUSIVE: 'badge-inconclusive',
};

export function AnalysisReportPage({ mode = 'website' }) {
  const { analysisId } = useParams();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [reporting, setReporting] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  useEffect(() => {
    setLoading(true);
    setError('');
    phishingService
      .getExtensionAnalysis(analysisId)
      .then((res) => setData(res.data))
      .catch((err) => setError(`Could not load analysis (${analysisId}): ${err.message}`))
      .finally(() => setLoading(false));
  }, [analysisId]);

  const handlePromoteToReport = async () => {
    if (!data) return;
    setReporting(true);
    setError('');
    setSuccess('');
    try {
      let res;
      if (data.report_type === 'WEBSITE' || mode === 'website') {
        res = await phishingService.reportExtensionWebsite({
          url: data.analyzed_url,
          page_title: data.page_title || '',
          source: data.source || 'browser_extension',
          analysis_id: data.analysis_id,
          use_llm: false,
        });
      } else {
        const parsed = data.parsed_email || {};
        res = await phishingService.reportExtensionEmail({
          sender_email: parsed.sender_email || '',
          display_name: parsed.display_name || '',
          reply_to: parsed.reply_to_email || '',
          subject: parsed.subject || '',
          body: (data.url_analysis?.urls || []).map((u) => u.url).join(' ') || parsed.subject || 'Reported email',
          source: data.source || 'gmail',
          analysis_id: data.analysis_id,
          use_llm: false,
        });
      }
      setData((prev) => ({ ...prev, promoted_report_id: res.data.report_id }));
      setSuccess(`Report submitted to SOC (Report ID: ${res.data.report_id.slice(0, 8)}).`);
    } catch (err) {
      setError(`Failed to submit report: ${err.message}`);
    } finally {
      setReporting(false);
    }
  };

  if (loading) {
    return (
      <div className="container-app space-y-6 animate-fade-in">
        <div className="page-header">
          <div>
            <h1 className="page-title">Investigation Report</h1>
            <p className="page-subtitle">Loading analysis details...</p>
          </div>
        </div>
        <div className="space-y-6">
          {[1, 2, 3, 4].map((i) => (
            <SkeletonCard key={i} />
          ))}
        </div>
      </div>
    );
  }

  if (!data) {
    return (
      <div className="container-app space-y-6 animate-fade-in">
        <div className="page-header">
          <div>
            <h1 className="page-title">Investigation Report</h1>
            <p className="page-subtitle">Analysis not found or expired.</p>
          </div>
        </div>
        <ErrorMessage message={error || 'Analysis not found or expired.'} />
        <Link to="/"><Button variant="outline">Return to PhishGuard</Button></Link>
      </div>
    );
  }

  const isWebsite = (data.report_type || mode.toUpperCase()) === 'WEBSITE';
  const parsed = data.parsed_email || {};
  const exp = data.explanation || {};
  const intel = data.threat_intelligence || {};
  const urls = data.url_analysis?.urls || [];
  const infra = data.infrastructure || {};
  const dom = data.dom_signals || {};
  const badgeClass = BADGE_STYLES[data.classification] || BADGE_STYLES.INCONCLUSIVE;
  const httpsUsed = isWebsite ? String(data.analyzed_url || '').startsWith('https://') : null;

  const riskVariant = data.risk_score >= 80 ? 'critical' : data.risk_score >= 65 ? 'high' : data.risk_score >= 30 ? 'medium' : 'low';

  return (
    <div className="container-app space-y-6 animate-fade-in">
      <div className="page-header">
        <div>
          <h1 className="page-title">
            {isWebsite ? 'Website Security Investigation Report' : 'Email Phishing Investigation Report'}
          </h1>
          <p className="page-subtitle">
            Analysis ID: {data.analysis_id} | Source: {data.source || 'browser_extension'} | {formatDateTime(data.created_at)}
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          {data.promoted_report_id ? (
            <Link to={`/reports/${data.promoted_report_id}`}>
              <Button variant="secondary" leftIcon={
                <svg className="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" /></svg>
              }>View SOC Report</Button>
            </Link>
          ) : (
            <Button onClick={handlePromoteToReport} disabled={reporting} leftIcon={
              <svg className="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 6v6m0 0v6m0-6h6m-6 0H6" /></svg>
            }>
              {reporting ? 'Submitting...' : 'Submit Report to SOC'}
            </Button>
          )}
          <Link to="/admin"><Button variant="outline">SOC Dashboard</Button></Link>
        </div>
      </div>

      <ErrorMessage message={error} />
      <SuccessMessage message={success} />

      {/* 1. Final Recommendation */}
      <Card title="Final Recommendation" variant="elevated">
        <div className="flex items-start gap-4">
          <div className={`flex-shrink-0 flex items-center justify-center h-12 w-12 rounded-xl ${riskVariant === 'critical' || riskVariant === 'high' ? 'bg-danger/10 text-danger' : riskVariant === 'medium' ? 'bg-warning/10 text-warning' : 'bg-success/10 text-success'}`}>
            <svg className="h-6 w-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d={riskVariant === 'critical' || riskVariant === 'high' ? "M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" : "M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"} />
            </svg>
          </div>
          <div className="flex-1">
            <p className="text-body-lg font-semibold text-text-primary">{data.final_recommendation}</p>
            <p className="mt-2 text-caption text-text-muted">
              Automated analysis assists triage and does not guarantee safety even if no known threat was found.
            </p>
          </div>
        </div>
      </Card>

      {/* 2. Security Assessment */}
      <div className="grid gap-4 sm:grid-cols-3">
        <Card title="Classification">
          <span className={`inline-block ${badgeClass}`}>{data.classification}</span>
        </Card>
        <Card title="Heuristic Risk Score" value={<span className={`risk-score risk-score-${riskVariant}`}>{data.risk_score} / 100</span>} subtitle={data.score_note} />
        <Card
          title={isWebsite ? 'Prior Suspicious Reports' : 'Detected Intent'}
          value={isWebsite ? (data.previously_reported_malicious_count ?? 0) : (data.semantic_analysis?.intent || 'unknown_intent')}
          subtitle={isWebsite ? `Domain: ${data.domain || '-'}` : (data.semantic_analysis?.requested_action || '')}
        />
      </div>

      {/* 3. Website / Email Overview */}
      <Card title={isWebsite ? 'Website Overview' : 'Email Overview'}>
        {isWebsite ? (
          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <p className="text-caption text-text-muted">Website Name</p>
              <p className="text-body-sm font-medium text-text-primary">{data.page_title || '—'}</p>
            </div>
            <div>
              <p className="text-caption text-text-muted">Domain</p>
              <p className="text-body-sm font-mono text-text-primary">{data.domain || '—'}</p>
            </div>
            <div className="sm:col-span-2">
              <p className="text-caption text-text-muted">Full URL</p>
              <p className="text-body-sm font-mono text-text-secondary break-all">{data.analyzed_url}</p>
            </div>
            <div>
              <p className="text-caption text-text-muted">HTTPS Status</p>
              <p className="text-body-sm font-medium {httpsUsed ? 'text-success' : 'text-warning'}">
                {httpsUsed ? 'HTTPS enabled' : 'Unencrypted HTTP'}
              </p>
            </div>
            <div>
              <p className="text-caption text-text-muted">Timestamp</p>
              <p className="text-body-sm text-text-secondary">{formatDateTime(data.created_at)}</p>
            </div>
          </div>
        ) : (
          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <p className="text-caption text-text-muted">Sender</p>
              <p className="text-body-sm text-text-primary">{parsed.display_name} &lt;{parsed.sender_email || '(unavailable)'}&gt;</p>
            </div>
            <div>
              <p className="text-caption text-text-muted">Reply-To</p>
              <p className="text-body-sm font-mono text-text-secondary">{parsed.reply_to_email || '(none / unavailable)'}</p>
            </div>
            <div className="sm:col-span-2">
              <p className="text-caption text-text-muted">Subject</p>
              <p className="text-body-sm text-text-primary">{parsed.subject || '—'}</p>
            </div>
            <div>
              <p className="text-caption text-text-muted">Auth Headers</p>
              <p className="text-body-sm font-mono text-text-secondary">
                {Object.keys(parsed.auth_headers || {}).length ? JSON.stringify(parsed.auth_headers) : 'Unavailable in webmail DOM'}
              </p>
            </div>
            <div>
              <p className="text-caption text-text-muted">Extracted Links</p>
              <p className="text-body-sm font-mono text-text-primary">{urls.length}</p>
            </div>
          </div>
        )}
      </Card>

      {/* 4. AI Investigation */}
      <Card title="AI &amp; Evidence-Based Investigation" subtitle={`Mode: ${exp.mode_used || 'deterministic_fallback'}${exp.limitation ? ` — ${exp.limitation}` : ''}`}>
        <p className="mb-4 text-body-sm text-text-secondary">{exp.summary}</p>
        <h4 className="mb-2 text-caption font-semibold uppercase tracking-wider text-text-muted">Recommended Next Steps</h4>
        <ul className="space-y-2">
          {(exp.recommended_actions || []).map((a, i) => (
            <li key={i} className="flex items-start gap-3 text-body-sm text-text-secondary">
              <span className="flex-shrink-0 mt-0.5 h-1.5 w-1.5 rounded-full bg-accent-primary" />
              <span>{a}</span>
            </li>
          ))}
        </ul>
      </Card>

      {/* 5. Technical Investigation */}
      <div className="grid gap-4 lg:grid-cols-2">
        <Card title="Suspicious Indicators &amp; URL Findings">
          {data.suspicious_signals?.length ? (
            <ul className="space-y-3">
              {data.suspicious_signals.map((s, i) => (
                <li key={i} className="evidence-item evidence-suspicious">
                  <div className="flex items-start gap-3">
                    <div className="flex-shrink-0 flex items-center justify-center h-8 w-8 rounded-lg bg-danger/10 text-danger">
                      <span className="text-caption font-bold">{s.severity?.toUpperCase()?.charAt(0)}</span>
                    </div>
                    <div className="flex-1">
                      <p className="font-semibold text-danger">[{s.severity?.toUpperCase()}] {s.title}</p>
                      {s.source && <p className="mt-0.5 text-caption text-text-muted">Source: {s.source}</p>}
                      <p className="mt-1 text-body-sm text-text-secondary">{s.evidence}</p>
                      <p className="mt-1 text-caption text-danger/80">{s.reason}</p>
                    </div>
                  </div>
                </li>
              ))}
            </ul>
          ) : (
            <div className="flex items-center justify-center py-8">
              <p className="text-body-sm text-text-muted">No suspicious technical indicators detected.</p>
            </div>
          )}
        </Card>

        <Card title="Threat Intelligence &amp; Unavailable Evidence">
          <div className="space-y-4 text-body-sm">
            <div>
              <p className="text-caption text-text-muted">Checked Sources</p>
              <p className="text-text-secondary">
                {(intel.checked_sources || []).length ? intel.checked_sources.join(', ') : 'None'}
              </p>
            </div>
            {(intel.phishing_matches || []).length > 0 && (
              <div className="space-y-2">
                <p className="text-caption font-medium text-text-muted">Phishing Matches</p>
                {(intel.phishing_matches || []).map((m, i) => (
                  <p key={i} className="text-danger">[PHISHING - {m.provider}] {m.indicator}</p>
                ))}
              </div>
            )}
            {(intel.malware_matches || []).length > 0 && (
              <div className="space-y-2">
                <p className="text-caption font-medium text-text-muted">Malware Matches</p>
                {(intel.malware_matches || []).map((m, i) => (
                  <p key={i} className="text-warning">[MALWARE - {m.provider}] {m.indicator}</p>
                ))}
              </div>
            )}
            <div className="border-t border-border pt-4">
              <p className="mb-2 text-caption font-semibold uppercase tracking-wider text-text-muted">Unavailable Information</p>
              <ul className="space-y-2">
                {(data.unavailable_information || []).map((u, i) => (
                  <li key={i} className="flex items-start gap-2 text-text-muted">
                    <span className="flex-shrink-0 mt-0.5 h-1.5 w-1.5 rounded-full bg-text-muted" />
                    <div>
                      <p className="font-medium text-text-secondary">{u.title}</p>
                      <p className="text-caption">{u.reason}</p>
                    </div>
                  </li>
                ))}
                {(!data.unavailable_information || data.unavailable_information.length === 0) && (
                  <p className="text-text-muted">All requested information was available.</p>
                )}
              </ul>
            </div>
          </div>
        </Card>
      </div>

      {/* 6. Domain & Infrastructure Enrichment + Website DOM Signals */}
      {isWebsite && (
        <div className="grid gap-4 lg:grid-cols-2">
          <Card
            title="Domain &amp; Infrastructure Information"
            subtitle={infra.performed ? 'Live SSRF-safe lookup completed' : (infra.reason || 'Infrastructure lookup unavailable')}
          >
            <div className="space-y-3 text-body-sm">
              <div className="grid gap-1 sm:grid-cols-2">
                <span className="text-text-muted">DNS A Records:</span>
                <span className="font-mono text-text-secondary">{(infra.dns?.A || []).join(', ') || 'Unavailable'}</span>
                <span className="text-text-muted">DNS MX Records:</span>
                <span className="font-mono text-text-secondary">{(infra.dns?.MX || []).join(', ') || 'Unavailable'}</span>
              </div>
              <div>
                <p className="text-text-muted">TLS Issuer:</p>
                <p className="font-mono text-text-secondary">
                  {infra.tls?.available ? `${infra.tls.issuer} (${infra.tls.days_until_expiry} days left)` : (infra.tls?.error || 'Unavailable')}
                </p>
              </div>
              <div>
                <p className="text-text-muted">RDAP Registrar:</p>
                <p className="font-mono text-text-secondary">
                  {infra.rdap?.available ? `${infra.rdap.registrar} (Age: ${infra.rdap.domain_age_days ?? '?'} days)` : (infra.rdap?.error || 'Unavailable')}
                </p>
              </div>
              <div>
                <p className="text-text-muted">Safe Redirects:</p>
                <p className="font-mono text-text-secondary">
                  {infra.redirects?.available ? `${infra.redirects.redirect_count} hop(s) → ${infra.redirects.final_url}` : (infra.redirects?.error || 'Unavailable')}
                </p>
              </div>
            </div>
          </Card>

          <Card title="Page DOM Security Signals" subtitle="Extracted only on explicit click (no passwords/cookies)">
            {Object.keys(dom).length ? (
              <div className="space-y-3 text-body-sm">
                <div className="flex items-center justify-between">
                  <span className="text-text-muted">Password Input Present:</span>
                  <span className={dom.has_password_field ? 'font-medium text-warning' : 'font-medium text-success'}>
                    {dom.has_password_field ? 'Yes' : 'No'}
                  </span>
                </div>
                <div>
                  <p className="text-text-muted">Form Actions:</p>
                  <p className="font-mono text-text-secondary">{(dom.form_actions || []).join(', ') || 'None'}</p>
                </div>
                <div>
                  <p className="text-text-muted">External Links Extracted:</p>
                  <p className="font-mono text-text-primary">{(dom.external_links || []).length}</p>
                </div>
                <div>
                  <p className="text-text-muted">Meta Description:</p>
                  <p className="text-text-secondary">{dom.meta_description || '—'}</p>
                </div>
              </div>
            ) : (
              <div className="flex items-center justify-center py-8">
                <p className="text-body-sm text-text-muted">No DOM signals supplied for this analysis.</p>
              </div>
            )}
          </Card>
        </div>
      )}
    </div>
  );
}