import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Button } from '../components/common/Button';
import { DataTable } from '../components/common/DataTable';
import { ErrorMessage } from '../components/feedback/ErrorMessage';
import { SkeletonTable } from '../components/feedback/Skeleton';
import { useAppContext } from '../context/AppContext';
import { phishingService } from '../services/phishingService';
import { formatDateTime } from '../utils/formatters';

export function MyReportsPage() {
  const { activeUserId, activeUser } = useAppContext();
  const [rows, setRows] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const fetchMyReports = async () => {
    setLoading(true);
    setError('');
    try {
      const res = await phishingService.getReports(activeUserId ? { user_id: activeUserId } : {});
      setRows(res.data || []);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchMyReports();
  }, [activeUserId]);

  const columns = [
    { key: 'report_id', label: 'Report ID', render: (r) => <code className="code-inline">{r.report_id.slice(0, 8)}</code> },
    { key: 'sender_address', label: 'Sender / URL', render: (r) => (
      <code className="code-inline inline-block max-w-[220px] truncate">{r.reported_url || r.sender_address}</code>
    )},
    { key: 'subject', label: 'Subject', render: (r) => <span className="block max-w-[220px] truncate">{r.subject}</span> },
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
    { key: 'created_at', label: 'Reported', render: (r) => <span className="text-[12px] text-text-secondary">{formatDateTime(r.created_at)}</span> },
    {
      key: 'action',
      label: '',
      align: 'right',
      render: (r) => (
        <Link to={`/reports/${r.report_id}`} className="text-[12px] font-medium text-accent-primary hover:underline">
          View Report
        </Link>
      ),
    },
  ];

  return (
    <div className="container-app space-y-5">
      <div className="page-header">
        <div>
          <h1 className="page-title">My Reported Emails</h1>
          <p className="page-subtitle">
            Submissions for {activeUser?.name || 'current employee'} ({rows.length} total).
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Link to="/" className="btn-primary btn-sm">Report New Email</Link>
          <Button variant="outline" size="sm" onClick={fetchMyReports}>Refresh</Button>
        </div>
      </div>

      <ErrorMessage message={error} />

      {loading ? (
        <SkeletonTable rows={5} columns={7} />
      ) : (
        <DataTable columns={columns} rows={rows} emptyMessage="You have not reported any emails yet." />
      )}
    </div>
  );
}
