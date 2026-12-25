import { useEffect, useState } from 'react';
import { Link, useLocation, useParams } from 'react-router-dom';
import { Button } from '../components/common/Button';
import { Card } from '../components/common/Card';
import { DataTable, ColumnHelpers } from '../components/common/DataTable';
import { ErrorMessage } from '../components/feedback/ErrorMessage';
import { LoadingSpinner, SkeletonCard, SkeletonText } from '../components/feedback/Skeleton';
import { phishingService } from '../services/phishingService';
import { formatDateTime } from '../utils/formatters';

const BADGE_STYLES = {
  PHISHING: 'badge-phishing',
  SUSPICIOUS: 'badge-suspicious',
  LIKELY_LEGITIMATE: 'badge-legitimate',
  INCONCLUSIVE: 'badge-inconclusive',
};

export function ResultsPage() {
  const { reportId } = useParams();
  const location = useLocation();
  const [report, setReport] = useState(location.state?.report || null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    if (reportId && (!report || report.report_id !== reportId)) {
      setLoading(true);
      setError('');
      phishingService
        .getReportDetail(reportId)
        .then((res) => setReport(res.data))
        .catch((err) => setError(err.message))
        .finally(() => setLoading(false));
    }
  }, [reportId]);

  if (loading) {
    return (
      <div className="container-app space-y-6 animate-fade-in">
        <div className="page-header">
          <div>
            <h1 className="page-title">Investigation Report</h1>
            <p className="page-subtitle">Loading investigation details...</p>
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

  if (!report) {
    return (
      <div className="container-app space-y-6 animate-fade-in">
        <div className="page-header">
          <div>
            <h1 className="page-title">Investigation Report</h1>
            <p className="page-subtitle">No report selected.</p>
          </div>
        </div>
        <ErrorMessage message={error} />
        <Card title="No Report Selected" variant="elevated">
          <p className="mb-4 text-body-sm text-text-muted">
            Submit a suspicious email or select an existing report from My Reports / Email Reports.
          </p>
          <div className="flex gap-2">
            <Link to="/"><Button>Report Email</Button></Link>
            <Link to="/my-reports"><Button variant="outline">My Reports</Button></Link>
          </div>
        </Card>
      </div>
    );
  }

  const badgeClass = BADGE_STYLES[report.classification] || BADGE_STYLES.INCONCLUSIVE;
  const sem = report.semantic_analysis || {};
  const exp = report.explanation || {};
  const graph = report.relationship_graph || {};
  const urls = report.url_analysis?.urls || [];
  const ml = report.ml_classification || {};
  const campCorr = report.campaign_correlation;
  const intel = report.threat_intelligence || {};
  const parsed = report.parsed_email || {};

  const riskVariant = report.risk_score >= 80 ? 'critical' : report.risk_score >= 65 ? 'high' : report.risk_score >= 30 ? 'medium' : 'low';

  return (
    <div className="container-app space-y-6 animate-fade-in">
      <div className="page-header">
        <div>
          <h1 className="page-title">Investigation Report</h1>
          <p className="page-subtitle">
            Report ID: {report.report_id || report.analysis_id} | Sender: {report.parsed_email?.sender_email || '(missing)'}
          </p>
        </div>
        <Link to="/"><Button variant="outline" leftIcon={
          <svg className="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 19l-7-7m0 0l7-7m-7 7h18" /></svg>
        }>Report Another Email</Button></Link>
      </div>

      {(campCorr?.campaign_detected || (report.campaign_ids && report.campaign_ids.length > 0)) && (
        <div className="rounded-xl border border-warning/40 bg-warning/10 p-4">
          <div className="flex items-start gap-3">
            <svg className="flex-shrink-0 mt-0.5 h-5 w-5 text-warning" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
            </svg>
            <div>
              <p className="font-semibold text-warning">Cross-Email Campaign Correlation Detected</p>
              <p className="mt-1 text-caption text-text-secondary">
                This report shares suspicious indicators with other reported emails and has been linked to an active campaign.
                {campCorr?.shared_indicators?.length ? ` Shared: ${campCorr.shared_indicators.join(', ')}` : ''}
              </p>
            </div>
          </div>
        </div>
      )}

      {/* Key Metrics */}
      <div className="grid gap-4 sm:grid-cols-3">
        <Card title="Final Classification">
          <span className={`inline-block ${badgeClass}`}>{report.classification}</span>
        </Card>
        <Card title="Heuristic Risk Score" value={<span className={`risk-score risk-score-${riskVariant}`}>{report.risk_score} / 100</span>} subtitle={report.score_note} />
        <Card
          title="Detected Intent"
          value={sem.intent || 'unknown_intent'}
          subtitle={`Action: ${sem.requested_action || 'N/A'}`}
        />
      </div>

      {/* Investigation Summary */}
      <Card
        title="Investigation Summary &amp; Recommended Safe Actions"
        subtitle={`Explanation mode: ${exp.mode_used || 'deterministic_fallback'}${exp.limitation ? ` — ${exp.limitation}` : ''}`}
      >
        <p className="mb-4 text-body-sm text-text-secondary">{exp.summary}</p>
        <h4 className="mb-2 text-caption font-semibold uppercase tracking-wider text-text-muted">Recommended Safe Actions</h4>
        <ul className="space-y-2">
          {(exp.recommended_actions || []).map((act, i) => (
            <li key={i} className="flex items-start gap-3 text-body-sm text-text-secondary">
              <span className="flex-shrink-0 mt-0.5 h-1.5 w-1.5 rounded-full bg-accent-primary" />
              <span>{act}</span>
            </li>
          ))}
        </ul>
      </Card>

      {/* Evidence Sections */}
      <div className="grid gap-4 lg:grid-cols-3">
        <Card title="Confirmed Observations" subtitle="Direct factual observations">
          {report.confirmed_observations?.length ? (
            <ul className="space-y-3">
              {report.confirmed_observations.map((o, i) => (
                <li key={i} className="evidence-item evidence-confirmed">
                  <p className="font-semibold text-text-primary">{o.title}</p>
                  <p className="mt-1 text-body-sm text-text-secondary">{o.evidence}</p>
                  <p className="mt-1 text-caption text-text-muted">{o.reason}</p>
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-body-sm text-text-muted">None recorded.</p>
          )}
        </Card>

        <Card title="Suspicious Signals" subtitle="Technical &amp; identity anomalies">
          {report.suspicious_signals?.length ? (
            <ul className="space-y-3">
              {report.suspicious_signals.map((s, i) => (
                <li key={i} className="evidence-item evidence-suspicious">
                  <p className="font-semibold text-danger">[{s.severity?.toUpperCase()}] {s.title}</p>
                  <p className="mt-1 text-body-sm text-text-secondary">{s.evidence}</p>
                  <p className="mt-1 text-caption text-danger/80">{s.reason}</p>
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-body-sm text-text-muted">No suspicious technical signals detected.</p>
          )}
        </Card>

        <Card title="Hypotheses &amp; Social Engineering" subtitle={`Semantic mode: ${sem.mode_used || 'fallback'}`}>
          {sem.social_engineering_signals?.length > 0 && (
            <div className="mb-4 flex flex-wrap gap-1.5">
              {sem.social_engineering_signals.map((sig) => (
                <span key={sig} className="badge badge-warning">
                  <svg className="h-3 w-3 mr-1" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" /></svg>
                  {sig}
                </span>
              ))}
            </div>
          )}
          {report.hypotheses?.length ? (
            <ul className="space-y-3">
              {report.hypotheses.map((h, i) => (
                <li key={i} className="evidence-item evidence-hypothesis">
                  <p className="font-semibold text-warning">{h.title}</p>
                  <p className="mt-1 text-body-sm text-text-secondary">{h.evidence}</p>
                  <p className="mt-1 text-caption text-warning/80">{h.reason}</p>
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-body-sm text-text-muted">No behavioral hypotheses flagged.</p>
          )}
        </Card>
      </div>

      <div className="grid gap-4 sm:grid-cols-2">
        <Card title="Conflicting Evidence">
          {report.conflicting_evidence?.length ? (
            <ul className="space-y-3">
              {report.conflicting_evidence.map((c, i) => (
                <li key={i} className="evidence-item evidence-conflicting">
                  <p className="font-semibold text-warning">{c.title}</p>
                  <p className="mt-1 text-body-sm text-text-secondary">{c.detail}</p>
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-body-sm text-text-muted">No conflicting evidence detected.</p>
          )}
        </Card>

        <Card title="Unavailable Information &amp; ML Status" subtitle={`ML Classifier: ${ml.status || 'unavailable'}`}>
          <ul className="space-y-2">
            {(report.unavailable_information || []).map((u, i) => (
              <li key={i} className="flex items-start gap-2 text-body-sm text-text-muted">
                <span className="flex-shrink-0 mt-0.5 h-1.5 w-1.5 rounded-full bg-text-muted" />
                <div>
                  <span className="font-medium text-text-secondary">{u.title}:</span>
                  <span className="ml-1">{u.reason}</span>
                </div>
              </li>
            ))}
            {(!report.unavailable_information || report.unavailable_information.length === 0) && (
              <li className="text-body-sm text-text-muted">All requested information was available.</li>
            )}
          </ul>
        </Card>
      </div>

      {/* External Threat Intelligence & Email Metadata */}
      <Card title="External Threat Intelligence &amp; Email Metadata">
        <div className="grid gap-4 sm:grid-cols-2 text-body-sm">
          <div className="space-y-3">
            <p className="font-semibold text-text-primary">External Lookup Results</p>
            <p className="text-text-muted">
              Checked sources: {(intel.checked_sources || []).length ? intel.checked_sources.join(', ') : 'None available'}
            </p>
            {(intel.phishing_matches || []).map((m, i) => (
              <p key={i} className="text-danger">[PHISHING MATCH - {m.provider}] {m.indicator} (verified={String(m.verified)})</p>
            ))}
            {(intel.malware_matches || []).map((m, i) => (
              <p key={i} className="text-warning">[MALWARE INTEL - {m.provider}] {m.indicator} (separate from phishing)</p>
            ))}
          </div>
          <div className="space-y-3">
            <p className="font-semibold text-text-primary">Extracted Email Metadata</p>
            <p className="text-text-muted"><span className="font-medium text-text-secondary">To:</span> {(parsed.to_addresses || []).join(', ') || '—'}</p>
            <p className="text-text-muted"><span className="font-medium text-text-secondary">Date:</span> {parsed.date || '—'}</p>
            <p className="text-text-muted"><span className="font-medium text-text-secondary">Message-ID:</span> {parsed.message_id || '—'}</p>
            <p className="text-text-muted">
              <span className="font-medium text-text-secondary">Received hops:</span> {parsed.received_hops_count ?? 0} |
              <span className="font-medium text-text-secondary"> Attachments:</span> {(parsed.attachments_metadata || []).length}
            </p>
          </div>
        </div>
      </Card>

      {/* URL Investigation */}
      <Card title="URL Investigation Report" subtitle={`Extracted URLs: ${urls.length} (displayed safely as plain text)`}>
        {urls.length ? (
          <div className="space-y-3">
            {urls.map((u, i) => (
              <div key={i} className="rounded-lg border border-border bg-bg-secondary p-3 text-body-sm">
                <p className="break-all font-mono text-text-primary">{u.url}</p>
                <p className="mt-1 text-text-muted">Host: {u.hostname} | Scheme: {u.scheme}</p>
                {u.signals?.length > 0 && (
                  <ul className="mt-2 list-disc pl-5 space-y-1 text-danger">
                    {u.signals.map((sig, j) => (
                      <li key={j}>{sig.title}: {sig.reason}</li>
                    ))}
                  </ul>
                )}
              </div>
            ))}
          </div>
        ) : (
          <p className="text-body-sm text-text-muted">No URLs found in this email.</p>
        )}
      </Card>

      {/* Entity Relationship Graph */}
      <Card
        title="Entity Relationship Graph"
        subtitle={`${graph.node_count || 0} nodes, ${graph.edge_count || 0} edges (NetworkX correlation)`}
      >
        {graph.edges?.length ? (
          <div className="space-y-2">
            {graph.edges.map((edge, i) => (
              <div key={i} className="flex flex-wrap items-center gap-2 rounded-lg border border-border bg-bg-secondary px-3 py-2 text-body-sm">
                <code className="code-inline">{edge.source}</code>
                <span className="badge bg-accent-primary/15 text-accent-primary border-accent-primary/30">
                  —[{edge.relationship}]—&gt;
                </span>
                <code className="code-inline">{edge.target}</code>
                <span className="text-text-muted">({edge.evidence})</span>
              </div>
            ))}
          </div>
        ) : (
          <p className="text-body-sm text-text-muted">No graph relationships extracted.</p>
        )}
      </Card>
    </div>
  );
}