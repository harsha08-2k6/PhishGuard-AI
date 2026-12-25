import { BrowserRouter, Route, Routes } from 'react-router-dom';
import { ErrorBoundary } from './components/common/ErrorBoundary';
import { AppLayout } from './components/layout/AppLayout';
import { AppProvider } from './context/AppContext';
import { AdminDashboardPage } from './pages/AdminDashboardPage';
import { AdminReportsPage } from './pages/AdminReportsPage';
import { AlertsPage } from './pages/AlertsPage';
import { AnalysisReportPage } from './pages/AnalysisReportPage';
import { BrandShieldPage } from './pages/BrandShieldPage';
import { BrowserExtensionPage } from './pages/BrowserExtensionPage';
import { MyReportsPage } from './pages/MyReportsPage';
import { ReportEmailPage } from './pages/ReportEmailPage';
import { ResultsPage } from './pages/ResultsPage';
import { ThreatIntelPage } from './pages/ThreatIntelPage';

export default function App() {
  return (
    <AppProvider>
      <BrowserRouter>
        <AppLayout>
          <ErrorBoundary>
            <Routes>
              {/* Employee Routes */}
              <Route path="/" element={<ReportEmailPage />} />
              <Route path="/my-reports" element={<MyReportsPage />} />
              <Route path="/reports" element={<ResultsPage />} />
              <Route path="/reports/:reportId" element={<ResultsPage />} />
              <Route path="/analysis/website/:analysisId" element={<AnalysisReportPage mode="website" />} />
              <Route path="/analysis/email/:analysisId" element={<AnalysisReportPage mode="email" />} />
              <Route path="/extension" element={<BrowserExtensionPage />} />

              {/* Security Administrator Routes */}
              <Route path="/admin" element={<AdminDashboardPage />} />
              <Route path="/admin/reports" element={<AdminReportsPage />} />
              <Route path="/admin/brandshield" element={<BrandShieldPage />} />
              <Route path="/admin/intel" element={<ThreatIntelPage />} />
              <Route path="/admin/alerts" element={<AlertsPage />} />
            </Routes>
          </ErrorBoundary>
        </AppLayout>
      </BrowserRouter>
    </AppProvider>
  );
}
