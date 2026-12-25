import { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { phishingService } from '../services/phishingService';

const AppContext = createContext(null);

export function AppProvider({ children }) {
  const [sidebarCollapsed, setSidebarCollapsed] = useState(() => {
    try {
      return localStorage.getItem('phishguard_sidebar_collapsed') === 'true';
    } catch {
      return false;
    }
  });
  const [mobileNavOpen, setMobileNavOpen] = useState(false);
  const [backendStatus, setBackendStatus] = useState('unknown');
  const [role, setRole] = useState('employee');
  const [users, setUsers] = useState([]);
  const [activeUserId, setActiveUserId] = useState('');
  const [unresolvedAlertsCount, setUnresolvedAlertsCount] = useState(0);
  const [activeShieldEnabled, setActiveShieldEnabledState] = useState(() => {
    try {
      return localStorage.getItem('phishguard_active_shield') !== 'false';
    } catch {
      return true;
    }
  });

  const toggleSidebarCollapsed = useCallback(() => {
    setSidebarCollapsed((prev) => {
      const next = !prev;
      try {
        localStorage.setItem('phishguard_sidebar_collapsed', String(next));
      } catch {
        // ignore storage errors
      }
      return next;
    });
  }, []);

  const setActiveShieldEnabled = useCallback((nextVal) => {
    const enabled = Boolean(nextVal);
    setActiveShieldEnabledState(enabled);
    try {
      localStorage.setItem('phishguard_active_shield', String(enabled));
    } catch {
      // ignore storage errors
    }
  }, []);

  const refreshAlertsCount = useCallback(() => {
    return phishingService
      .getAlerts()
      .then((res) => {
        const unresolved = (res.data || []).filter((a) => a.status !== 'RESOLVED').length;
        setUnresolvedAlertsCount(unresolved);
      })
      .catch(() => {});
  }, []);

  useEffect(() => {
    phishingService
      .getUsers()
      .then((res) => {
        const list = res.data || [];
        setUsers(list);
        const firstMatch = list.find((u) => u.role === role) || list[0];
        if (firstMatch) setActiveUserId(firstMatch.id);
      })
      .catch(() => {});

    refreshAlertsCount();

    const onStorage = (e) => {
      if (e.key === 'phishguard_active_shield') {
        setActiveShieldEnabledState(e.newValue !== 'false');
      }
      if (e.key === 'phishguard_sidebar_collapsed') {
        setSidebarCollapsed(e.newValue === 'true');
      }
    };
    window.addEventListener('storage', onStorage);
    return () => window.removeEventListener('storage', onStorage);
  }, [refreshAlertsCount]);

  const switchRole = (nextRole) => {
    setRole(nextRole);
    const match = users.find((u) => u.role === nextRole);
    if (match) setActiveUserId(match.id);
  };

  const activeUser = users.find((u) => u.id === activeUserId) || null;

  return (
    <AppContext.Provider
      value={{
        sidebarOpen: !sidebarCollapsed,
        setSidebarOpen: (open) => {
          const collapsed = !open;
          setSidebarCollapsed(collapsed);
          try {
            localStorage.setItem('phishguard_sidebar_collapsed', String(collapsed));
          } catch {
            // ignore
          }
        },
        sidebarCollapsed,
        toggleSidebarCollapsed,
        mobileNavOpen,
        setMobileNavOpen,
        backendStatus,
        setBackendStatus,
        role,
        switchRole,
        users,
        activeUserId,
        setActiveUserId,
        activeUser,
        unresolvedAlertsCount,
        refreshAlertsCount,
        activeShieldEnabled,
        setActiveShieldEnabled,
      }}
    >
      {children}
    </AppContext.Provider>
  );
}

export function useAppContext() {
  const ctx = useContext(AppContext);
  if (!ctx) {
    throw new Error('useAppContext must be used inside AppProvider');
  }
  return ctx;
}
