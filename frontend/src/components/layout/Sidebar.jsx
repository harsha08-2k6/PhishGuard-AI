import { useEffect } from 'react';
import { NavLink, useLocation } from 'react-router-dom';
import { useAppContext } from '../../context/AppContext';

const NAV_GROUPS = [
  {
    title: 'Detect & Respond',
    items: [
      { to: '/admin', label: 'SOC Overview', icon: 'overview', end: true },
      {
        to: '/admin/reports',
        label: 'Email & URL Reports',
        icon: 'reports',
        matchPrefixes: ['/admin/reports', '/reports', '/analysis/email'],
      },
      { to: '/admin/alerts', label: 'Security Alerts', icon: 'alerts', badgeType: 'alerts' },
    ],
  },
  {
    title: 'Intelligence & Protection',
    items: [
      { to: '/admin/brandshield', label: 'BrandShield Intel', icon: 'brandshield' },
      { to: '/admin/intel', label: 'Threat Intelligence', icon: 'intel' },
      {
        to: '/extension',
        label: 'Active Shield',
        icon: 'shield',
        badgeType: 'shield',
        matchPrefixes: ['/extension', '/analysis/website'],
      },
    ],
  },
  {
    title: 'Employee Portal',
    items: [
      { to: '/', label: 'Report Email / .eml', icon: 'report', end: true },
      { to: '/my-reports', label: 'My Reports', icon: 'myreports' },
    ],
  },
];

const ICONS = {
  overview: (
    <svg className="h-4 w-4 shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.75} d="M4 6a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2H6a2 2 0 01-2-2V6zM14 6a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2h-2a2 2 0 01-2-2V6zM4 16a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2H6a2 2 0 01-2-2v-2zM14 16a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2h-2a2 2 0 01-2-2v-2z" />
    </svg>
  ),
  reports: (
    <svg className="h-4 w-4 shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.75} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
    </svg>
  ),
  intel: (
    <svg className="h-4 w-4 shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.75} d="M21 12a9 9 0 01-9 9m9-9a9 9 0 00-9-9m9 9H3m9 9a9 9 0 01-9-9m9 9c1.657 0 3-4.03 3-9s-1.343-9-3-9m0 18c-1.657 0-3-4.03-3-9s1.343-9 3-9m-9 9a9 9 0 019-9" />
    </svg>
  ),
  brandshield: (
    <svg className="h-4 w-4 shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.75} d="M12 11c0 3.517-1.009 6.799-2.753 9.571m-3.44-2.04l.054-.09A13.916 13.916 0 008 11a4 4 0 118 0c0 1.017-.07 2.019-.203 3m-2.118 6.844A21.88 21.88 0 0015.171 17m3.839 1.132c.645-2.266.99-4.659.99-7.132A8 8 0 008 4.07M3 15.364c.64-1.319 1-2.8 1-4.364 0-1.457.39-2.823 1.07-4" />
    </svg>
  ),
  alerts: (
    <svg className="h-4 w-4 shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.75} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
    </svg>
  ),
  report: (
    <svg className="h-4 w-4 shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.75} d="M3 8l7.89 5.26a2 2 0 002.22 0L21 8M5 19h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z" />
    </svg>
  ),
  myreports: (
    <svg className="h-4 w-4 shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.75} d="M5 8h14M5 8a2 2 0 110-4h14a2 2 0 110 4M5 8v10a2 2 0 002 2h10a2 2 0 002-2V8m-9 4h4" />
    </svg>
  ),
  shield: (
    <svg className="h-4 w-4 shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.75} d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z" />
    </svg>
  ),
};

function isItemActive(item, pathname, routerActive) {
  if (item.matchPrefixes) {
    return item.matchPrefixes.some(
      (prefix) => pathname === prefix || pathname.startsWith(`${prefix}/`)
    );
  }
  return routerActive;
}

export function Sidebar() {
  const {
    sidebarCollapsed,
    toggleSidebarCollapsed,
    mobileNavOpen,
    setMobileNavOpen,
    unresolvedAlertsCount,
    activeShieldEnabled,
  } = useAppContext();
  const { pathname } = useLocation();

  useEffect(() => {
    setMobileNavOpen(false);
  }, [pathname, setMobileNavOpen]);

  useEffect(() => {
    if (!mobileNavOpen) return undefined;
    const onKeyDown = (e) => {
      if (e.key === 'Escape') setMobileNavOpen(false);
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [mobileNavOpen, setMobileNavOpen]);

  const alertBadgeLabel = unresolvedAlertsCount > 99 ? '99+' : String(unresolvedAlertsCount);

  const renderNavContent = (collapsed) => (
    <>
      <div className="flex-1 space-y-5">
        {NAV_GROUPS.map((group) => (
          <div key={group.title}>
            {!collapsed && (
              <p className="mb-1.5 px-3 text-[11px] font-semibold uppercase tracking-wider text-text-secondary">
                {group.title}
              </p>
            )}
            <nav className="space-y-0.5" aria-label={group.title}>
              {group.items.map((item) => (
                <NavLink
                  key={item.to}
                  to={item.to}
                  end={Boolean(item.end)}
                  title={collapsed ? item.label : undefined}
                  aria-label={item.label}
                  onClick={() => setMobileNavOpen(false)}
                  className={({ isActive }) => {
                    const active = isItemActive(item, pathname, isActive);
                    return `group relative ${active ? 'nav-link-active' : 'nav-link-inactive'} ${
                      collapsed ? 'justify-center px-2' : 'justify-between'
                    }`;
                  }}
                >
                  {({ isActive }) => {
                    const active = isItemActive(item, pathname, isActive);
                    return (
                      <>
                        <span className={`flex items-center ${collapsed ? '' : 'gap-2.5 min-w-0'}`}>
                          {ICONS[item.icon]}
                          {!collapsed && <span className="truncate">{item.label}</span>}
                        </span>

                        {!collapsed && item.badgeType === 'alerts' && unresolvedAlertsCount > 0 && (
                          <span
                            className="ml-2 inline-flex min-w-[20px] items-center justify-center rounded-full bg-critical px-1.5 py-0.5 text-[10px] font-semibold text-white"
                            aria-label={`${unresolvedAlertsCount} unresolved alerts`}
                          >
                            {alertBadgeLabel}
                          </span>
                        )}

                        {collapsed && item.badgeType === 'alerts' && unresolvedAlertsCount > 0 && (
                          <span
                            className="absolute right-1.5 top-1.5 h-2 w-2 rounded-full bg-critical"
                            aria-label={`${unresolvedAlertsCount} unresolved alerts`}
                          />
                        )}

                        {!collapsed && item.badgeType === 'shield' && (
                          <span
                            className={`ml-2 h-2 w-2 shrink-0 rounded-full ${
                              activeShieldEnabled ? 'bg-success' : 'bg-text-muted'
                            }`}
                            title={activeShieldEnabled ? 'Active Shield Enabled' : 'Active Shield Disabled'}
                            aria-label={activeShieldEnabled ? 'Active Shield Enabled' : 'Active Shield Disabled'}
                          />
                        )}

                        {collapsed && item.badgeType === 'shield' && (
                          <span
                            className={`absolute right-1.5 bottom-1.5 h-2 w-2 rounded-full ${
                              activeShieldEnabled ? 'bg-success' : 'bg-text-muted'
                            }`}
                            aria-label={activeShieldEnabled ? 'Active Shield Enabled' : 'Active Shield Disabled'}
                          />
                        )}

                        {active && <span className="sr-only"> (current page)</span>}
                      </>
                    );
                  }}
                </NavLink>
              ))}
            </nav>
          </div>
        ))}
      </div>

      {/* Footer collapse/expand & platform version */}
      <div className="mt-6 border-t border-border pt-3">
        <button
          type="button"
          onClick={toggleSidebarCollapsed}
          aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
          aria-expanded={!collapsed}
          title={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
          className={`hidden lg:flex w-full items-center rounded-md py-1.5 text-[12px] text-text-secondary hover:bg-brand-beige/40 hover:text-text-primary transition-colors ${
            collapsed ? 'justify-center px-2' : 'gap-2 px-3'
          }`}
        >
          <svg
            className={`h-3.5 w-3.5 transition-transform ${collapsed ? 'rotate-180' : ''}`}
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
          >
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.75} d="M11 19l-7-7 7-7m8 14l-7-7 7-7" />
          </svg>
          {!collapsed && <span>Collapse</span>}
        </button>

        {!collapsed && (
          <div className="mt-2 flex items-center justify-between px-3 text-[11px] text-text-muted">
            <span>PhishGuard AI</span>
            <span className="font-mono">v1.0</span>
          </div>
        )}
      </div>
    </>
  );

  return (
    <>
      {/* Desktop / Tablet Sidebar */}
      <aside
        aria-label="Sidebar navigation"
        className={`hidden lg:flex shrink-0 flex-col border-r border-border bg-bg-secondary py-4 transition-[width] duration-150 ${
          sidebarCollapsed ? 'w-16 px-2' : 'w-60 px-3'
        }`}
      >
        {renderNavContent(sidebarCollapsed)}
      </aside>

      {/* Mobile Slide-out Drawer */}
      {mobileNavOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div
            className="fixed inset-0 bg-black/35"
            onClick={() => setMobileNavOpen(false)}
            aria-hidden="true"
          />
          <aside
            aria-label="Mobile navigation drawer"
            className="relative z-10 flex w-64 max-w-[80vw] flex-col border-r border-border bg-bg-secondary px-3 py-4"
          >
            <div className="mb-4 flex items-center justify-between px-2">
              <span className="text-[14px] font-semibold text-text-primary">Navigation</span>
              <button
                type="button"
                onClick={() => setMobileNavOpen(false)}
                aria-label="Close navigation menu"
                className="btn-ghost btn-icon"
              >
                <svg className="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.75} d="M6 18L18 6M6 6l12 12" />
                </svg>
              </button>
            </div>
            {renderNavContent(false)}
          </aside>
        </div>
      )}
    </>
  );
}
