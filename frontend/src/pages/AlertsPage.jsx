import { useEffect, useState } from 'react';
import { Button } from '../components/common/Button';
import { Card } from '../components/common/Card';
import { DataTable } from '../components/common/DataTable';
import { ErrorMessage } from '../components/feedback/ErrorMessage';
import { SkeletonTable } from '../components/feedback/Skeleton';
import { SuccessMessage } from '../components/feedback/SuccessMessage';
import { SelectDropdown } from '../components/forms/SelectDropdown';
import { TextInput } from '../components/forms/TextInput';
import { useAppContext } from '../context/AppContext';
import { phishingService } from '../services/phishingService';
import { formatDateTime } from '../utils/formatters';

export function AlertsPage() {
  const { refreshAlertsCount } = useAppContext();
  const [alerts, setAlerts] = useState([]);
  const [title, setTitle] = useState('');
  const [message, setMessage] = useState('');
  const [severity, setSeverity] = useState('HIGH');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  const loadAlerts = async () => {
    setLoading(true);
    setError('');
    try {
      const res = await phishingService.getAlerts();
      setAlerts(res.data || []);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAlerts();
  }, []);

  const handleCreate = async (e) => {
    e.preventDefault();
    setError('');
    setSuccess('');
    try {
      await phishingService.createAlert({ title, message, severity });
      setTitle('');
      setMessage('');
      setSuccess('Organisational security alert published.');
      loadAlerts();
      refreshAlertsCount();
    } catch (err) {
      setError(err.message);
    }
  };

  const handleStatusUpdate = async (alertId, status) => {
    setError('');
    try {
      await phishingService.updateAlertStatus(alertId, status);
      loadAlerts();
      refreshAlertsCount();
    } catch (err) {
      setError(err.message);
    }
  };

  const severityClasses = {
    LOW: 'badge-low',
    MEDIUM: 'badge-medium',
    HIGH: 'badge-high',
    CRITICAL: 'badge-critical',
  };

  const columns = [
    { key: 'severity', label: 'Severity', render: (a) => (
      <span className={`badge ${severityClasses[a.severity] || 'badge-status'}`}>{a.severity}</span>
    )},
    { key: 'title', label: 'Alert', render: (a) => (
      <div className="max-w-md">
        <p className="font-medium text-text-primary">{a.title}</p>
        <p className="mt-0.5 text-[12px] text-text-secondary line-clamp-2">{a.message}</p>
      </div>
    )},
    { key: 'status', label: 'Status', render: (a) => (
      <span className={`badge ${a.status === 'ACTIVE' ? 'badge-status-confirmed' : a.status === 'RESOLVED' ? 'badge-status-resolved' : 'badge-status-pending'}`}>
        {a.status}
      </span>
    )},
    { key: 'created_at', label: 'Published', render: (a) => (
      <div className="text-[12px] text-text-secondary">
        <p>{formatDateTime(a.created_at)}</p>
        <p className="text-text-muted">{a.created_by}</p>
      </div>
    )},
    {
      key: 'action',
      label: '',
      align: 'right',
      render: (a) => (
        <div className="flex justify-end gap-1.5">
          {a.status === 'ACTIVE' && (
            <Button variant="outline" size="sm" onClick={() => handleStatusUpdate(a.alert_id, 'ACKNOWLEDGED')}>
              Acknowledge
            </Button>
          )}
          {a.status !== 'RESOLVED' && (
            <Button variant="secondary" size="sm" onClick={() => handleStatusUpdate(a.alert_id, 'RESOLVED')}>
              Resolve
            </Button>
          )}
        </div>
      ),
    },
  ];

  return (
    <div className="container-app space-y-5">
      <div className="page-header">
        <div>
          <h1 className="page-title">Security Alerts</h1>
          <p className="page-subtitle">Manage campaign-triggered alerts and publish organisation-wide employee advisories.</p>
        </div>
        <Button variant="outline" size="sm" onClick={loadAlerts}>Refresh</Button>
      </div>

      <ErrorMessage message={error} />
      <SuccessMessage message={success} />

      <div className="grid gap-5 lg:grid-cols-12">
        <div className="lg:col-span-8 space-y-3">
          <h2 className="text-[17px] font-semibold text-text-primary">Active &amp; Historical Alerts ({alerts.length})</h2>
          {loading ? (
            <SkeletonTable rows={4} columns={5} />
          ) : (
            <DataTable columns={columns} rows={alerts} emptyMessage="No security alerts published yet." />
          )}
        </div>

        <Card className="lg:col-span-4 h-fit" title="Publish Security Alert" subtitle="Warn employees of active phishing threats">
          <form onSubmit={handleCreate} className="space-y-3.5">
            <TextInput
              id="alert-title"
              label="Alert Title"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="SECURITY ALERT: Invoice Impersonation"
              required
            />
            <SelectDropdown
              id="alert-severity"
              label="Severity"
              value={severity}
              onChange={(e) => setSeverity(e.target.value)}
              options={[
                { value: 'LOW', label: 'LOW' },
                { value: 'MEDIUM', label: 'MEDIUM' },
                { value: 'HIGH', label: 'HIGH' },
                { value: 'CRITICAL', label: 'CRITICAL' },
              ]}
            />
            <TextInput
              id="alert-message"
              label="Advisory Message"
              multiline
              rows={4}
              value={message}
              onChange={(e) => setMessage(e.target.value)}
              placeholder="Describe the threat and verification guidance..."
              required
            />
            <Button type="submit" className="w-full">Publish Security Alert</Button>
          </form>
        </Card>
      </div>
    </div>
  );
}
