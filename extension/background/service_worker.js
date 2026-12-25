const DEFAULT_BACKEND_URL = 'http://127.0.0.1:8000/api';
const DEFAULT_DASHBOARD_URL = 'http://localhost:5173';
const SAFE_CACHE_TTL_MS = 15 * 60 * 1000;
const THREAT_CACHE_TTL_MS = 5 * 60 * 1000;
const BYPASS_TTL_MS = 30 * 60 * 1000;
const REQUEST_TIMEOUT_MS = 8000;
const MIN_REQUEST_INTERVAL_MS = 600;

const MULTI_PART_TLDS = new Set([
  'co.uk', 'org.uk', 'ac.uk', 'gov.uk',
  'com.au', 'net.au', 'org.au',
  'co.in', 'org.in', 'ac.in', 'gov.in',
  'co.jp', 'co.nz', 'com.br',
]);

const inFlightScans = new Map();
let lastRequestAt = 0;

function extractRegistrableDomain(hostname) {
  const parts = (hostname || '').toLowerCase().split('.').filter(Boolean);
  if (parts.length <= 2) return parts.join('.');
  const lastTwo = parts.slice(-2).join('.');
  if (MULTI_PART_TLDS.has(lastTwo) && parts.length >= 3) {
    return parts.slice(-3).join('.');
  }
  return lastTwo;
}

function isEligibleUrl(rawUrl) {
  try {
    const parsed = new URL(rawUrl);
    if (parsed.protocol !== 'http:' && parsed.protocol !== 'https:') return false;
    const host = parsed.hostname.toLowerCase();
    // Skip local PhishGuard dashboard & backend API host
    if ((host === 'localhost' || host === '127.0.0.1') && (parsed.port === '5173' || parsed.port === '8000')) {
      return false;
    }
    return true;
  } catch {
    return false;
  }
}

function setBadgeForTab(tabId, classification, hasBrandSignal = false) {
  if (!tabId) return;
  const effective = hasBrandSignal && classification === 'LIKELY_LEGITIMATE' ? 'SUSPICIOUS' : classification;
  const badgeMap = {
    PHISHING: { text: '!', color: '#B94F4F' },
    SUSPICIOUS: { text: '?', color: '#B77932' },
    LIKELY_LEGITIMATE: { text: 'OK', color: '#36745B' },
    INCONCLUSIVE: { text: '-', color: '#718795' },
  };
  const cfg = badgeMap[effective] || badgeMap.INCONCLUSIVE;
  chrome.action.setBadgeText({ tabId, text: cfg.text });
  chrome.action.setBadgeBackgroundColor({ tabId, color: cfg.color });
}

async function getSettings() {
  return new Promise((resolve) => {
    chrome.storage.local.get(
      {
        backendUrl: DEFAULT_BACKEND_URL,
        dashboardUrl: DEFAULT_DASHBOARD_URL,
        activeShieldEnabled: true,
        authToken: '',
      },
      (items) => resolve(items)
    );
  });
}

async function getStorage(keys) {
  return new Promise((resolve) => chrome.storage.local.get(keys, resolve));
}

async function setStorage(obj) {
  return new Promise((resolve) => chrome.storage.local.set(obj, resolve));
}

async function isUrlBypassed(url) {
  const { bypassedUrls = {} } = await getStorage({ bypassedUrls: {} });
  const exp = bypassedUrls[url];
  if (!exp) return false;
  if (Date.now() > exp) {
    delete bypassedUrls[url];
    await setStorage({ bypassedUrls });
    return false;
  }
  return true;
}

async function updateStatsAndTabResult(tabId, url, domain, result) {
  const {
    activeShieldStats = {
      checked: 0,
      threats: 0,
      suspicious: 0,
      brandImpersonations: 0,
      lastScan: null,
      recentAlerts: [],
    },
    tabScanResults = {},
  } = await getStorage({ activeShieldStats: undefined, tabScanResults: {} });

  const hasBrand = Boolean(result.brandshield);
  const cls = result.classification || 'INCONCLUSIVE';

  activeShieldStats.checked += 1;
  if (cls === 'PHISHING') activeShieldStats.threats += 1;
  if (cls === 'SUSPICIOUS') activeShieldStats.suspicious += 1;
  if (hasBrand) activeShieldStats.brandImpersonations += 1;
  activeShieldStats.lastScan = new Date().toISOString();

  if (cls === 'PHISHING' || cls === 'SUSPICIOUS' || hasBrand) {
    activeShieldStats.recentAlerts = [
      {
        url,
        domain,
        classification: cls,
        active_shield_classification: result.active_shield_classification || cls,
        risk_score: result.risk_score ?? 0,
        suspected_brand: result.brandshield?.suspected_brand || null,
        analysis_id: result.analysis_id || null,
        timestamp: activeShieldStats.lastScan,
      },
      ...(activeShieldStats.recentAlerts || []),
    ].slice(0, 20);
  }

  tabScanResults[String(tabId)] = {
    url,
    domain,
    ...result,
    scannedAt: activeShieldStats.lastScan,
  };

  await setStorage({ activeShieldStats, tabScanResults });
}

function showThreatNotification(url, domain, result) {
  const cls = result.active_shield_classification || result.classification || 'SUSPICIOUS';
  const brandNote = result.brandshield?.suspected_brand
    ? ` Possible ${result.brandshield.suspected_brand} impersonation.`
    : '';
  const summary =
    result.explanation?.summary ||
    result.brandshield?.evidence_summary ||
    `Risk score ${result.risk_score ?? 0}/100 detected.`;

  const notifId = `pg_${Date.now()}_${Math.random().toString(36).slice(2, 7)}`;
  chrome.notifications.create(notifId, {
    type: 'basic',
    iconUrl: chrome.runtime.getURL('icons/icon128.png'),
    title: `PhishGuard Active Shield: ${cls}`,
    message: `${domain}${brandNote} — ${summary}`.slice(0, 220),
    priority: result.classification === 'PHISHING' ? 2 : 1,
  });

  if (result.analysis_id) {
    setStorage({ [`notif_${notifId}`]: result.analysis_id });
  }
}

async function scanNavigation(tabId, rawUrl, pageTitle = '') {
  if (!isEligibleUrl(rawUrl)) return;

  const settings = await getSettings();
  if (!settings.activeShieldEnabled) return;

  if (await isUrlBypassed(rawUrl)) {
    setBadgeForTab(tabId, 'INCONCLUSIVE');
    return;
  }

  const parsed = new URL(rawUrl);
  const hostname = parsed.hostname.toLowerCase();
  const domain = extractRegistrableDomain(hostname);

  // Check smart domain/URL cache
  const { domainCache = {} } = await getStorage({ domainCache: {} });
  const cacheKey = `${domain}::${parsed.pathname}`;
  const cached = domainCache[cacheKey] || domainCache[domain];
  if (cached) {
    const ttl =
      cached.result.classification === 'PHISHING' || cached.result.classification === 'SUSPICIOUS'
        ? THREAT_CACHE_TTL_MS
        : SAFE_CACHE_TTL_MS;
    if (Date.now() - cached.cachedAt < ttl) {
      setBadgeForTab(tabId, cached.result.classification, Boolean(cached.result.brandshield));
      const { tabScanResults = {} } = await getStorage({ tabScanResults: {} });
      tabScanResults[String(tabId)] = { url: rawUrl, domain, ...cached.result, cached: true };
      await setStorage({ tabScanResults });

      if (cached.result.classification === 'PHISHING' || (cached.result.risk_score || 0) >= 75) {
        await triggerWarningInterstitial(tabId, rawUrl, domain, cached.result);
      }
      return;
    }
  }

  // Deduplicate concurrent scans for the same domain
  if (inFlightScans.has(cacheKey)) {
    return inFlightScans.get(cacheKey);
  }

  // Simple rate limiting
  const elapsed = Date.now() - lastRequestAt;
  if (elapsed < MIN_REQUEST_INTERVAL_MS) {
    await new Promise((r) => setTimeout(r, MIN_REQUEST_INTERVAL_MS - elapsed));
  }
  lastRequestAt = Date.now();

  const scanPromise = (async () => {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS);
    try {
      const headers = { 'Content-Type': 'application/json' };
      if (settings.authToken) headers.Authorization = `Bearer ${settings.authToken}`;

      const resp = await fetch(`${settings.backendUrl}/extension/analyse/website`, {
        method: 'POST',
        headers,
        signal: controller.signal,
        body: JSON.stringify({
          url: rawUrl,
          page_title: pageTitle || hostname,
          source: 'active_shield',
          use_llm: false,
        }),
      });
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
      const json = await resp.json();
      const result = json.data;
      if (!result) throw new Error('Empty analysis payload');

      // Persist in domain cache
      const latestCache = (await getStorage({ domainCache: {} })).domainCache || {};
      latestCache[cacheKey] = { result, cachedAt: Date.now() };
      // Prune cache if it grows beyond 200 entries
      const keys = Object.keys(latestCache);
      if (keys.length > 200) {
        delete latestCache[keys[0]];
      }
      await setStorage({ domainCache: latestCache });

      await updateStatsAndTabResult(tabId, rawUrl, domain, result);
      setBadgeForTab(tabId, result.classification, Boolean(result.brandshield));

      const isHighConfidence = result.classification === 'PHISHING' || (result.risk_score || 0) >= 75;
      const isSuspicious = result.classification === 'SUSPICIOUS' || Boolean(result.brandshield);

      if (isHighConfidence || isSuspicious) {
        showThreatNotification(rawUrl, domain, result);
      }

      if (isHighConfidence) {
        await triggerWarningInterstitial(tabId, rawUrl, domain, result);
      }
    } catch {
      // Backend unavailable: never classify as malicious; mark inconclusive
      setBadgeForTab(tabId, 'INCONCLUSIVE');
      const { tabScanResults = {} } = await getStorage({ tabScanResults: {} });
      tabScanResults[String(tabId)] = {
        url: rawUrl,
        domain,
        classification: 'INCONCLUSIVE',
        active_shield_classification: 'Analysis Unavailable (Backend Offline)',
        risk_score: 0,
        unavailable: true,
        scannedAt: new Date().toISOString(),
      };
      await setStorage({ tabScanResults });
    } finally {
      clearTimeout(timer);
      inFlightScans.delete(cacheKey);
    }
  })();

  inFlightScans.set(cacheKey, scanPromise);
  return scanPromise;
}

async function triggerWarningInterstitial(tabId, rawUrl, domain, result) {
  if (await isUrlBypassed(rawUrl)) return;
  await setStorage({
    [`pendingWarning_${tabId}`]: {
      url: rawUrl,
      domain,
      classification: result.classification,
      active_shield_classification: result.active_shield_classification || result.classification,
      risk_score: result.risk_score ?? 0,
      brandshield: result.brandshield || null,
      evidence: result.evidence || [],
      explanation: result.explanation || {},
      analysis_id: result.analysis_id || null,
      timestamp: new Date().toISOString(),
    },
  });
  const warningUrl = chrome.runtime.getURL(`warning/warning.html?tabId=${tabId}`);
  chrome.tabs.update(tabId, { url: warningUrl });
}

chrome.runtime.onInstalled.addListener(() => {
  chrome.storage.local.get(['backendUrl', 'dashboardUrl', 'activeShieldEnabled'], (items) => {
    const updates = {};
    if (!items.backendUrl) updates.backendUrl = DEFAULT_BACKEND_URL;
    if (!items.dashboardUrl) updates.dashboardUrl = DEFAULT_DASHBOARD_URL;
    if (typeof items.activeShieldEnabled !== 'boolean') updates.activeShieldEnabled = true;
    if (Object.keys(updates).length) chrome.storage.local.set(updates);
  });
});

// Monitor main-frame navigations and redirects
chrome.webNavigation.onCommitted.addListener((details) => {
  if (details.frameId !== 0) return;
  scanNavigation(details.tabId, details.url);
});

chrome.notifications.onClicked.addListener(async (notifId) => {
  const key = `notif_${notifId}`;
  const stored = await getStorage({ [key]: null });
  const analysisId = stored[key];
  const settings = await getSettings();
  if (analysisId) {
    chrome.tabs.create({ url: `${settings.dashboardUrl}/analysis/website/${analysisId}` });
  } else {
    chrome.tabs.create({ url: `${settings.dashboardUrl}/extension` });
  }
});

chrome.runtime.onMessage.addListener((msg, _sender, sendResponse) => {
  if (msg && msg.type === 'SET_BADGE' && msg.tabId) {
    setBadgeForTab(msg.tabId, msg.classification, Boolean(msg.hasBrandSignal));
    sendResponse({ ok: true });
    return false;
  }
  if (msg && msg.type === 'ALLOW_URL_ONCE' && msg.url) {
    getStorage({ bypassedUrls: {} }).then(({ bypassedUrls = {} }) => {
      bypassedUrls[msg.url] = Date.now() + BYPASS_TTL_MS;
      setStorage({ bypassedUrls }).then(() => sendResponse({ ok: true }));
    });
    return true;
  }
  return false;
});
