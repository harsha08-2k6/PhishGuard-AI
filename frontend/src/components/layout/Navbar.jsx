import { Link } from 'react-router-dom';
import { useAppContext } from '../../context/AppContext';

export function Navbar() {
  const {
    sidebarCollapsed,
    toggleSidebarCollapsed,
    mobileNavOpen,
    setMobileNavOpen,
    backendStatus,
    unresolvedAlertsCount,
  } = useAppContext();

  const handleNavToggle = () => {
    if (typeof window !== 'undefined' && window.innerWidth < 1024) {
      setMobileNavOpen(!mobileNavOpen);
    } else {
      toggleSidebarCollapsed();
    }
  };

  return (
    <header className="sticky top-0 z-40 h-14 border-b border-border bg-bg-card px-4 sm:px-6">
      <div className="flex h-full items-center justify-between gap-4">
        {/* Left: Navigation toggle + Brand */}
        <div className="flex items-center gap-3">
          <button
            type="button"
            onClick={handleNavToggle}
            className="btn-ghost btn-icon -ml-1.5"
            aria-label="Toggle navigation"
            aria-expanded={typeof window !== 'undefined' && window.innerWidth < 1024 ? mobileNavOpen : !sidebarCollapsed}
          >
            <svg className="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.75} d="M4 6h16M4 12h16M4 18h16" />
            </svg>
          </button>

          <Link to="/admin" className="flex items-center gap-2.5">
            <div className="flex h-7 w-7 items-center justify-center rounded-md border border-border bg-brand-beige text-brand-graphite">
              <svg className="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z"
                />
              </svg>
            </div>
            <div className="leading-tight">
              <h1 className="text-[15px] font-semibold text-text-primary tracking-tight">PhishGuard AI</h1>
            </div>
          </Link>
        </div>

        {/* Right: Notifications & Offline Warning */}
        <div className="flex items-center gap-2.5">
          {backendStatus === 'disconnected' && (
            <div className="flex items-center gap-1.5 rounded-md border border-critical/30 bg-critical/10 px-2.5 py-1">
              <span className="status-dot status-disconnected" />
              <span className="text-[12px] font-medium text-critical">Backend Offline</span>
            </div>
          )}

          {/* Alerts Bell */}
          <Link
            to="/admin/alerts"
            className="relative flex h-8 w-8 items-center justify-center rounded-md border border-border bg-bg-elevated text-text-secondary hover:bg-brand-beige/40 hover:text-text-primary transition-colors"
            title="Security Alerts"
            aria-label={`Security Alerts${unresolvedAlertsCount > 0 ? ` (${unresolvedAlertsCount} unresolved)` : ''}`}
          >
            <svg className="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={1.75}
                d="M15 17h5l-1.405-1.405A2.032 2.032 0 0118 14.158V11a6.002 6.002 0 00-4-5.659V5a2 2 0 10-4 0v.341C7.67 6.165 6 8.388 6 11v3.159c0 .538-.214 1.055-.595 1.436L4 17h5m6 0v1a3 3 0 11-6 0v-1m6 0H9"
              />
            </svg>
            {unresolvedAlertsCount > 0 && (
              <span className="absolute -right-1 -top-1 flex h-4 min-w-[16px] items-center justify-center rounded-full bg-critical px-1 text-[10px] font-semibold text-white">
                {unresolvedAlertsCount > 99 ? '99+' : unresolvedAlertsCount}
              </span>
            )}
          </Link>
        </div>
      </div>
    </header>
  );
}
