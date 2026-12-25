import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { Button } from '../components/common/Button';
import { Card, MetricCard } from '../components/common/Card';
import { DataTable } from '../components/common/DataTable';
import { ErrorMessage } from '../components/feedback/ErrorMessage';
import { SkeletonCard, SkeletonChart, SkeletonMetricCard, SkeletonTable } from '../components/feedback/Skeleton';
import { useAppContext } from '../context/AppContext';
import { phishingService } from '../services/phishingService';
import { formatDateTime } from '../utils/formatters';

const CHART_TOOLTIP_STYLE = {
  backgroundColor: '#FFFCFA',
  border: '1px solid #D8CEC7',
  borderRadius: '6px',
  color: '#323232',
  fontSize: '12px',
};

const CHART_GRID_STROKE = '#E6DDD6';
const CHART_AXIS_STROKE = '#77716D';

export function AdminDashboardPage() {
  const { setBackendStatus } = useAppContext();
  const [summary, setSummary] = useState(null);
  const [trends, setTrends] = useState(null);
  const [indicators, setIndicators] = useState([]);
  const [intelSources, setIntelSources] = useState([]);
  const [recentReports, setRecentReports] = useState([]);
  const [alerts, setAlerts] = useState([]);
  const [lastRefreshed, setLastRefreshed] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadAll = async () => {
    setLoading(true);
    setError('');
    try {
      const [hRes, sRes, tRes, iRes, rRes, srcRes, aRes] = await Promise.all([
        phishingService.checkHealth(),
        phishingService.getDashboardSummary(),
        phishingService.getDashboardTrends(),
        phishingService.getTopIndicators(6),
        phishingService.getReports({ limit: 8 }),
        phishingService.getIntelSources(),
        phishingService.getAlerts().catch(() => ({ data: [] })),
      ]);
      setBackendStatus(hRes.data?.database === 'connected' ? 'connected' : 'disconnected');
      setSummary(sRes.data);
      setTrends(tRes.data);
      setIndicators(iRes.data || []);
      setRecentReports(rRes.data || []);
      setIntelSources(
        (srcRes.data || []).filter((s) => s.provider_name?.toLowerCase() === 'openphish')
      );
      setAlerts(aRes.data || []);
      setLastRefreshed(new Date().toISOString());
    } catch (err) {
      setError(`Unable to load SOC dashboard: ${err.message}`);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAll();
  }, []);

  const pieData = summary
    ? [
        { name: 'Phishing', value: summary.phishing_reports, color: '#B94F4F' },
        { name: 'Suspicious', value: summary.suspicious_reports, color: '#B77932' },
        { name: 'Legitimate', value: summary.likely_legitimate_reports, color: '#36745B' },
        { name: 'Inconclusive', value: summary.inconclusive_reports, color: '#718795' },
      ].filter((d) => d.value > 0)
    : [];

  const extensionCount = recentReports.filter((r) => r.source_channel === 'browser_extension').length;
  const activeAlerts = alerts.filter((a) => a.status === 'ACTIVE').slice(0, 4);

  const columns = [
    { key: 'report_id', label: 'Report ID', render: (r) => <code className="code-inline">{r.report_id.slice(0, 8)}</code> },
    { key: 'source_channel', label: 'Channel', render: (r) => (
      <span className="text-[12px] text-text-secondary">
        {r.source_channel === 'browser_extension' ? 'Extension' : 'Web Portal'}
      </span>
    )},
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
          Investigate
        </Link>
      ),
    },
  ];

  const metricCards = [
    { title: 'Total Investigated', value: summary?.total_reported_emails ?? 0, subtitle: 'All reported items' },
    { title: 'Confirmed Phishing', value: summary?.phishing_reports ?? 0, subtitle: 'High-confidence threats', accent: 'critical' },
    { title: 'Suspicious', value: summary?.suspicious_reports ?? 0, subtitle: 'Analyst review needed', accent: 'warning' },
    { title: 'Likely Legitimate', value: summary?.likely_legitimate_reports ?? 0, subtitle: 'Benign findings', accent: 'success' },
    { title: 'Awaiting Review', value: summary?.reports_awaiting_investigation ?? 0, subtitle: `${extensionCount} via extension` },
  ];

  return (
    <div className="container-app space-y-6">
      {/* Top Header */}
      <div className="page-header">
        <div>
          <h1 className="page-title">Security Operations Overview</h1>
          <p className="page-subtitle">
            Real-time threat telemetry, cross-email campaign correlation, and indicator intelligence.
            {lastRefreshed && (
              <span className="ml-2 font-mono text-[11px] text-text-muted">
                Updated {formatDateTime(lastRefreshed)}
              </span>
            )}
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Link to="/admin/reports" className="btn-outline btn-sm">All Reports</Link>
          <Button variant="primary" size="sm" onClick={loadAll}>
            Refresh
          </Button>
        </div>
      </div>

      <ErrorMessage message={error} />

      {loading ? (
        <>
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
            {metricCards.map((_, i) => (
              <SkeletonMetricCard key={i} />
            ))}
          </div>
          <div className="grid gap-4 lg:grid-cols-3">
            <SkeletonChart className="lg:col-span-2" />
            <SkeletonCard />
          </div>
          <SkeletonTable rows={5} columns={8} />
        </>
      ) : (
        <>
          {/* Compact KPI Strip */}
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
            {metricCards.map((metric) => (
              <MetricCard key={metric.title} {...metric} />
            ))}
          </div>

          {/* Analytics + Alerts & System Status */}
          <div className="grid gap-4 lg:grid-cols-12">
            {/* Threat Activity Over Time */}
            <Card
              className="lg:col-span-5"
              title="Threat Activity Over Time"
              subtitle="Daily submissions vs. confirmed phishing"
            >
              <div className="chart-container">
                {trends?.reports_over_time?.length ? (
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={trends.reports_over_time}>
                      <CartesianGrid strokeDasharray="3 3" stroke={CHART_GRID_STROKE} />
                      <XAxis dataKey="date" stroke={CHART_AXIS_STROKE} fontSize={11} tick={{ fill: CHART_AXIS_STROKE }} />
                      <YAxis stroke={CHART_AXIS_STROKE} fontSize={11} tick={{ fill: CHART_AXIS_STROKE }} allowDecimals={false} />
                      <Tooltip contentStyle={CHART_TOOLTIP_STYLE} />
                      <Line type="monotone" dataKey="total" name="Total" stroke="#52776B" strokeWidth={2} dot={false} />
                      <Line type="monotone" dataKey="phishing" name="Phishing" stroke="#B94F4F" strokeWidth={2} dot={false} />
                    </LineChart>
                  </ResponsiveContainer>
                ) : (
                  <div className="flex h-full items-center justify-center text-[13px] text-text-muted">
                    No trend data recorded yet.
                  </div>
                )}
              </div>
            </Card>

            {/* Classification Distribution */}
            <Card
              className="lg:col-span-4"
              title="Classification Distribution"
              subtitle="Breakdown of analyzed submissions"
            >
              <div className="chart-container flex items-center">
                {pieData.length ? (
                  <ResponsiveContainer width="100%" height="100%">
                    <PieChart>
                      <Pie
                        data={pieData}
                        dataKey="value"
                        nameKey="name"
                        cx="50%"
                        cy="50%"
                        outerRadius={76}
                        innerRadius={44}
                        paddingAngle={2}
                      >
                        {pieData.map((entry, i) => (
                          <Cell key={i} fill={entry.color} />
                        ))}
                      </Pie>
                      <Tooltip contentStyle={CHART_TOOLTIP_STYLE} formatter={(value) => [value, 'reports']} />
                    </PieChart>
                  </ResponsiveContainer>
                ) : (
                  <div className="flex h-full w-full items-center justify-center text-[13px] text-text-muted">
                    No classified reports yet.
                  </div>
                )}
              </div>
              {pieData.length > 0 && (
                <div className="mt-2 flex flex-wrap justify-center gap-3 border-t border-border-subtle pt-2.5 text-[11px]">
                  {pieData.map((d) => (
                    <span key={d.name} className="inline-flex items-center gap-1.5 text-text-secondary">
                      <span className="h-2 w-2 rounded-full" style={{ backgroundColor: d.color }} />
                      {d.name}: <strong className="font-mono text-text-primary">{d.value}</strong>
                    </span>
                  ))}
                </div>
              )}
            </Card>

            {/* Right Rail: Active Alerts & Threat Intel Status */}
            <div className="lg:col-span-3 space-y-4">
              <Card
                title="Active Alerts"
                action={
                  <Link to="/admin/alerts" className="text-[12px] font-medium text-accent-primary hover:underline">
                    View all
                  </Link>
                }
              >
                {activeAlerts.length ? (
                  <ul className="divide-y divide-border-subtle text-[12px]">
                    {activeAlerts.map((a) => (
                      <li key={a.alert_id} className="py-2 first:pt-0 last:pb-0">
                        <div className="flex items-center justify-between gap-2">
                          <span className="font-medium text-text-primary truncate">{a.title}</span>
                          <span className={`badge ${a.severity === 'CRITICAL' || a.severity === 'HIGH' ? 'badge-phishing' : 'badge-suspicious'}`}>
                            {a.severity}
                          </span>
                        </div>
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="text-[12px] text-text-muted">No active alerts.</p>
                )}
              </Card>

              <Card
                title="Threat Intel Feeds"
                action={
                  <Link to="/admin/intel" className="text-[12px] font-medium text-accent-primary hover:underline">
                    Manage
                  </Link>
                }
              >
                {intelSources.length ? (
                  <ul className="divide-y divide-border-subtle text-[12px]">
                    {intelSources.map((src) => (
                      <li key={src.provider_name} className="flex items-center justify-between py-2 first:pt-0 last:pb-0">
                        <div>
                          <p className="font-medium text-text-primary uppercase">{src.provider_name}</p>
                          <p className="font-mono text-[11px] text-text-muted">{src.indicator_count} indicators</p>
                        </div>
                        <span className={`font-medium ${src.is_available ? 'text-success' : 'text-warning'}`}>
                          {src.is_available ? 'Operational' : 'Offline'}
                        </span>
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="text-[12px] text-text-muted">No feed status available.</p>
                )}
              </Card>
            </div>
          </div>

          {/* Top Observed Indicators */}
          <Card title="Top Observed Indicators" subtitle="Distinct report count per domain or host">
            <div className="chart-container">
              {indicators.length ? (
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={indicators} layout="vertical">
                    <CartesianGrid strokeDasharray="3 3" stroke={CHART_GRID_STROKE} />
                    <XAxis type="number" stroke={CHART_AXIS_STROKE} fontSize={11} tick={{ fill: CHART_AXIS_STROKE }} allowDecimals={false} />
                    <YAxis type="category" dataKey="indicator" stroke={CHART_AXIS_STROKE} fontSize={11} tick={{ fill: CHART_AXIS_STROKE }} width={160} />
                    <Tooltip contentStyle={CHART_TOOLTIP_STYLE} formatter={(value) => [value, 'reports']} />
                    <Bar dataKey="report_count" fill="#B77932" radius={[0, 4, 4, 0]} maxBarSize={24} />
                  </BarChart>
                </ResponsiveContainer>
              ) : (
                <div className="flex h-full items-center justify-center text-[13px] text-text-muted">
                  No indicators extracted yet.
                </div>
              )}
            </div>
          </Card>

          {/* Recent Investigations Table (Direct section, not over-nested) */}
          <section className="space-y-3">
            <div className="flex items-center justify-between">
              <div>
                <h2 className="text-[17px] font-semibold text-text-primary">Recent Investigations</h2>
                <p className="text-[12px] text-text-secondary">Latest email and browser extension submissions</p>
              </div>
              <Link to="/admin/reports" className="text-[12px] font-medium text-accent-primary hover:underline">
                View all reports →
              </Link>
            </div>
            <DataTable columns={columns} rows={recentReports} emptyMessage="No email or URL reports submitted yet." />
          </section>
        </>
      )}
    </div>
  );
}
