import { fireEvent, render, screen } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import App from './App';

const { mockGetBrandShield, mockGetAlerts } = vi.hoisted(() => ({
  mockGetAlerts: vi.fn().mockResolvedValue({ data: [] }),
  mockGetBrandShield: vi.fn().mockResolvedValue({
    data: {
      summary: {
        submissions_inspected: 0,
        brand_lookalike_signals: 0,
        high_severity_impersonations: 0,
        punycode_unicode_hits: 0,
      },
      records: [],
      inspected_submissions: [],
      available_brands: [],
      available_detection_types: [],
    },
  }),
}));

vi.mock('./services/phishingService', () => ({
  phishingService: {
    checkHealth: vi.fn().mockResolvedValue({
      data: { status: 'healthy', database: 'connected', llm_provider: 'gemini' },
    }),
    getUsers: vi.fn().mockResolvedValue({
      data: [
        { id: 'u1', name: 'Employee A (Finance)', role: 'employee' },
        { id: 'u2', name: 'Security Admin', role: 'admin' },
      ],
    }),
    getAlerts: mockGetAlerts,
    getBrandShield: mockGetBrandShield,
    getActiveShield: vi.fn().mockResolvedValue({
      data: {
        summary: {
          total_checked: 3,
          background_scans: 2,
          threats_detected: 1,
          suspicious_websites: 1,
          brand_impersonations: 1,
          last_scan_time: '2026-12-14T10:00:00Z',
        },
        recent_scans: [],
        recent_alerts: [],
      },
    }),
    getDashboardSummary: vi.fn().mockResolvedValue({
      data: {
        total_reported_emails: 2,
        phishing_reports: 1,
        suspicious_reports: 1,
        likely_legitimate_reports: 0,
        inconclusive_reports: 0,
        active_campaigns: 1,
        reports_awaiting_investigation: 0,
      },
    }),
    getDashboardTrends: vi.fn().mockResolvedValue({
      data: { reports_over_time: [], campaign_activity: [] },
    }),
    getTopIndicators: vi.fn().mockResolvedValue({ data: [] }),
    getReports: vi.fn().mockResolvedValue({ data: [] }),
    getReportDetail: vi.fn().mockResolvedValue({ data: null }),
    getIntelSources: vi.fn().mockResolvedValue({
      data: [
        { provider_name: 'openphish', source_type: 'phishing_feed', is_available: true, credentials_configured: true, indicator_count: 150, last_successful_update: '2026-12-14T10:00:00Z' },
        { provider_name: 'phishtank', source_type: 'phishing_api', is_available: false, credentials_configured: false, indicator_count: 0, last_successful_update: null },
        { provider_name: 'urlhaus', source_type: 'malware_api', is_available: false, credentials_configured: false, indicator_count: 0, last_successful_update: null },
      ],
    }),
  },
}));

describe('App', () => {
  it('renders PhishGuard AI navigation and employee reporting page', async () => {
    window.history.pushState({}, '', '/');
    render(<App />);
    expect(screen.getByRole('heading', { name: 'PhishGuard AI' })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: 'Report Suspicious Email' })).toBeInTheDocument();
    expect(screen.getByText('Upload Raw .eml File')).toBeInTheDocument();
    expect(screen.getByText('SOC Overview')).toBeInTheDocument();
    expect(screen.queryByText(/API: connected/i)).not.toBeInTheDocument();
  });

  it('renders AdminDashboardPage on /admin route', async () => {
    window.history.pushState({}, '', '/admin');
    render(<App />);
    expect(screen.getByRole('heading', { name: 'Security Operations Overview' })).toBeInTheDocument();
    expect(await screen.findByText('Total Investigated')).toBeInTheDocument();
  });

  it('renders BrandShieldPage empty state and records with filters and investigation drawer', async () => {
    mockGetBrandShield.mockResolvedValueOnce({
      data: {
        summary: {
          submissions_inspected: 0,
          brand_lookalike_signals: 0,
          high_severity_impersonations: 0,
          punycode_unicode_hits: 0,
        },
        records: [],
        inspected_submissions: [],
        available_brands: [],
        available_detection_types: [],
      },
    });
    window.history.pushState({}, '', '/admin/brandshield');
    render(<App />);
    expect(screen.getByRole('heading', { name: 'BrandShield Intelligence' })).toBeInTheDocument();
    expect(await screen.findByText('No brand impersonation indicators found in stored reports')).toBeInTheDocument();

    mockGetBrandShield.mockResolvedValueOnce({
      data: {
        summary: {
          submissions_inspected: 3,
          brand_lookalike_signals: 1,
          high_severity_impersonations: 1,
          punycode_unicode_hits: 1,
        },
        records: [
          {
            id: 'rec-1',
            record_source: 'report',
            report_id: 'rep-12345678',
            detail_path: '/reports/rep-12345678',
            suspected_brand: 'Microsoft',
            detected_domain: 'micros0ft.com',
            normalized_domain: 'microsoft.com',
            trusted_domain: 'microsoft.com',
            similarity_score: 0.89,
            char_differences: "replace 'o' -> '0'",
            detection_type: 'Lookalike Domain',
            risk_level: 'HIGH',
            classification: 'PHISHING',
            risk_score: 82,
            unicode_punycode: 'Punycode (xn--)',
            suspicious_keywords: ['login'],
            subdomains: [],
            evidence_summary: "Observed 'micros0ft.com' (similar to 'microsoft.com')",
            threat_intel_matches: [],
            recommended_actions: ['Verify official domain.'],
            source_channel: 'web_portal',
            submitted_at: '2026-12-14T10:00:00Z',
          },
        ],
        inspected_submissions: [
          {
            id: 'rep-12345678',
            target: 'security@micros0ft.com',
            domain: 'micros0ft.com',
            source_channel: 'web_portal',
            classification: 'PHISHING',
            risk_score: 82,
            submitted_at: '2026-12-14T10:00:00Z',
            detail_path: '/reports/rep-12345678',
          },
        ],
        available_brands: ['Microsoft'],
        available_detection_types: ['Lookalike Domain'],
      },
    });

    fireEvent.click(screen.getByRole('button', { name: 'Refresh' }));
    expect(await screen.findByText('micros0ft.com')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'Inspect' }));
    expect(await screen.findByText(/BrandShield Investigation: micros0ft.com/i)).toBeInTheDocument();

    fireEvent.change(screen.getByPlaceholderText('Brand, domain, evidence...'), {
      target: { value: 'nonexistent-domain' },
    });
    expect(await screen.findByText('No BrandShield records match your filters')).toBeInTheDocument();
  });

  it('renders Active Shield on /extension route', async () => {
    window.history.pushState({}, '', '/extension');
    render(<App />);
    expect(screen.getByRole('heading', { name: /Active Shield/i })).toBeInTheDocument();
    expect(await screen.findByText('Websites Checked')).toBeInTheDocument();
  });

  it('supports sidebar collapse, active nested routes, alerts badge, and Active Shield sync', async () => {
    localStorage.clear();
    mockGetAlerts.mockResolvedValueOnce({
      data: [
        { alert_id: 'a1', status: 'ACTIVE', title: 'Alert 1', message: 'Test', severity: 'HIGH', created_at: '2026-12-14T10:00:00Z' },
        { alert_id: 'a2', status: 'ACKNOWLEDGED', title: 'Alert 2', message: 'Test', severity: 'LOW', created_at: '2026-12-14T10:00:00Z' },
        { alert_id: 'a3', status: 'RESOLVED', title: 'Alert 3', message: 'Test', severity: 'LOW', created_at: '2026-12-14T10:00:00Z' },
      ],
    });
    window.history.pushState({}, '', '/reports/rep-123');
    render(<App />);

    // Unresolved alerts badge = 2 (ACTIVE + ACKNOWLEDGED, excluding RESOLVED)
    expect(await screen.findByLabelText('2 unresolved alerts')).toBeInTheDocument();

    // Nested route /reports/rep-123 highlights Email & URL Reports
    const reportsLink = screen.getByRole('link', { name: /Email & URL Reports/i });
    expect(reportsLink.className).toContain('nav-link-active');

    // Active Shield indicator is enabled (green) by default
    expect(screen.getByLabelText('Active Shield Enabled')).toBeInTheDocument();

    // Collapse & Expand sidebar
    const collapseBtn = screen.getByRole('button', { name: 'Collapse sidebar' });
    fireEvent.click(collapseBtn);
    expect(localStorage.getItem('phishguard_sidebar_collapsed')).toBe('true');
    const expandBtn = screen.getByRole('button', { name: 'Expand sidebar' });
    fireEvent.click(expandBtn);
    expect(localStorage.getItem('phishguard_sidebar_collapsed')).toBe('false');
  });

  it('renders only OpenPhish on ThreatIntelPage and hides PhishTank/URLhaus', async () => {
    window.history.pushState({}, '', '/admin/intel');
    render(<App />);
    expect(screen.getByRole('heading', { name: 'Threat Intelligence' })).toBeInTheDocument();
    expect(await screen.findByText(/openphish/i)).toBeInTheDocument();
    expect(screen.queryByText(/phishtank/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/urlhaus/i)).not.toBeInTheDocument();
  });
});
