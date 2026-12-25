import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Button } from '../components/common/Button';
import { Card } from '../components/common/Card';
import { ErrorMessage } from '../components/feedback/ErrorMessage';
import { InlineLoader, LoadingSpinner } from '../components/feedback/LoadingSpinner';
import { FileUpload } from '../components/forms/FileUpload';
import { TextInput } from '../components/forms/TextInput';
import { useAppContext } from '../context/AppContext';
import { phishingService } from '../services/phishingService';

export function ReportEmailPage() {
  const navigate = useNavigate();
  const { activeUserId, activeUser, setBackendStatus } = useAppContext();
  const [form, setForm] = useState({
    sender_email: '',
    display_name: '',
    reply_to: '',
    subject: '',
    body: '',
    headers: '',
  });
  const [useLlm, setUseLlm] = useState(true);
  const [emlFile, setEmlFile] = useState(null);
  const [alerts, setAlerts] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    phishingService
      .checkHealth()
      .then((res) => setBackendStatus(res.data?.database === 'connected' ? 'connected' : 'disconnected'))
      .catch(() => setBackendStatus('disconnected'));

    phishingService
      .getAlerts()
      .then((res) => setAlerts((res.data || []).filter((a) => a.status === 'ACTIVE')))
      .catch(() => {});
  }, []);

  const updateField = (key) => (e) => setForm((prev) => ({ ...prev, [key]: e.target.value }));

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError('');
    try {
      const res = await phishingService.submitReport({
        ...form,
        reported_by_user_id: activeUserId || null,
        use_llm: useLlm,
      });
      const report = res.data;
      navigate(`/reports/${report.report_id}`, { state: { report } });
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleEmlSubmit = async () => {
    if (!emlFile) return;
    setLoading(true);
    setError('');
    try {
      const res = await phishingService.submitEmlReport(emlFile, activeUserId, useLlm);
      const report = res.data;
      navigate(`/reports/${report.report_id}`, { state: { report } });
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="container-app space-y-5">
      {alerts.length > 0 && (
        <div className="rounded-lg border border-critical/30 bg-critical/5 px-4 py-3">
          <div className="flex items-start justify-between gap-3">
            <div>
              <p className="text-[12px] font-semibold uppercase tracking-wide text-critical">
                Active Security Alert ({alerts.length})
              </p>
              <p className="mt-0.5 text-[13px] font-medium text-text-primary">{alerts[0].title}</p>
              <p className="mt-0.5 text-[12px] text-text-secondary">{alerts[0].message}</p>
            </div>
          </div>
        </div>
      )}

      <div className="page-header">
        <div>
          <h1 className="page-title">Report Suspicious Email</h1>
          <p className="page-subtitle">
            Submitting as <span className="font-medium text-text-primary">{activeUser?.name || 'Employee'}</span>.
            Upload a raw <code className="code-inline">.eml</code> file or paste email headers and body for investigation.
          </p>
        </div>
      </div>

      <ErrorMessage message={error} />

      <div className="grid gap-5 lg:grid-cols-12">
        {/* Left: Structured Email Form */}
        <Card
          className="lg:col-span-8"
          title="Email Fields & Headers"
          subtitle="Submit parsed message metadata, body content, and optional authentication headers"
        >
          <form onSubmit={handleSubmit} className="space-y-4">
            <div className="grid gap-4 sm:grid-cols-2">
              <TextInput
                id="sender-email"
                label="From / Sender Email Address"
                value={form.sender_email}
                onChange={updateField('sender_email')}
                placeholder="sender@domain.com"
              />
              <TextInput
                id="display-name"
                label="Display Name"
                value={form.display_name}
                onChange={updateField('display_name')}
                placeholder="Sender Display Name"
              />
              <TextInput
                id="reply-to"
                label="Reply-To Address (Optional)"
                value={form.reply_to}
                onChange={updateField('reply_to')}
                placeholder="reply@domain.com"
              />
              <TextInput
                id="subject"
                label="Subject"
                value={form.subject}
                onChange={updateField('subject')}
                placeholder="Email subject line"
              />
            </div>

            <TextInput
              id="email-body"
              label="Email Body (Plain Text or HTML)"
              multiline
              rows={6}
              value={form.body}
              onChange={updateField('body')}
              placeholder="Paste the email body here..."
            />

            <TextInput
              id="email-headers"
              label="Raw Email Headers (Optional)"
              multiline
              rows={3}
              value={form.headers}
              onChange={updateField('headers')}
              placeholder="Authentication-Results, Received, To, CC, Date, Message-ID..."
            />

            <label className="flex items-center gap-2 text-[13px] text-text-secondary cursor-pointer">
              <input
                type="checkbox"
                checked={useLlm}
                onChange={(e) => setUseLlm(e.target.checked)}
                className="checkbox"
              />
              <span>Enable Gemini LLM semantic analysis and grounded explanation</span>
            </label>

            <div className="flex flex-wrap items-center gap-3 border-t border-border-subtle pt-4">
              <Button type="submit" disabled={loading} leftIcon={loading ? <InlineLoader /> : null}>
                {loading ? 'Investigating...' : 'Submit Report & Investigate'}
              </Button>
              {loading && <LoadingSpinner inline label="Running threat intel & campaign correlation..." />}
            </div>
          </form>
        </Card>

        {/* Right: EML Upload & Safety Notice */}
        <div className="lg:col-span-4 space-y-4">
          <Card
            title="Upload Raw .eml File"
            subtitle="Max 2 MB; attachments are inspected for metadata only and never executed."
          >
            <div className="space-y-3">
              <FileUpload
                label="Select .eml File"
                accept=".eml"
                onFileSelect={setEmlFile}
                helperText="Drag & drop or click to select a .eml file"
              />
              <Button
                variant="secondary"
                className="w-full"
                onClick={handleEmlSubmit}
                disabled={loading || !emlFile}
                leftIcon={loading ? <InlineLoader /> : null}
              >
                {loading ? 'Investigating...' : 'Upload & Investigate .eml'}
              </Button>
            </div>
          </Card>

          <Card title="Investigation Pipeline" subtitle="Automated checks executed per submission">
            <ul className="space-y-2 text-[12px] text-text-secondary">
              <li className="flex items-start gap-2">
                <span className="mt-1 h-1.5 w-1.5 rounded-full bg-accent-primary shrink-0" />
                <span>Sender identity, Reply-To mismatch &amp; SPF/DKIM/DMARC header inspection</span>
              </li>
              <li className="flex items-start gap-2">
                <span className="mt-1 h-1.5 w-1.5 rounded-full bg-accent-primary shrink-0" />
                <span>URL extraction, punycode/lookalike domain &amp; BrandShield analysis</span>
              </li>
              <li className="flex items-start gap-2">
                <span className="mt-1 h-1.5 w-1.5 rounded-full bg-accent-primary shrink-0" />
                <span>OpenPhish threat intelligence feed matching</span>
              </li>
              <li className="flex items-start gap-2">
                <span className="mt-1 h-1.5 w-1.5 rounded-full bg-accent-primary shrink-0" />
                <span>Cross-report campaign correlation in SQLite</span>
              </li>
            </ul>
          </Card>
        </div>
      </div>
    </div>
  );
}
