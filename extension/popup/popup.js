const DEFAULT_BACKEND = 'http://127.0.0.1:8000/api';
const DEFAULT_DASHBOARD = 'http://localhost:5173';

let activeTabId = null;
let currentUrl = '';
let currentTitle = '';
let currentDomain = '';
let isValidHttp = false;
let detectedMailPlatform = null; // 'gmail' | 'outlook' | null
let reportedUrls = new Set();
let currentAnalysisData = null;

const el = (id) => document.getElementById(id);

function setVisible(id, visible) {
  const node = el(id);
  if (node) node.classList.toggle('hidden', !visible);
}

function showError(msg) {
  el('error-box').textContent = msg;
  setVisible('error-box', Boolean(msg));
  setVisible('success-box', false);
}

function showSuccess(msg) {
  el('success-box').textContent = msg;
  setVisible('success-box', Boolean(msg));
  setVisible('error-box', false);
}

function setLoading(loading) {
  setVisible('loading-box', loading);
  el('analyze-site-btn').disabled = loading || !isValidHttp;
  el('report-site-btn').disabled = loading || !isValidHttp || reportedUrls.has(currentUrl);
  if (el('analyze-email-btn')) el('analyze-email-btn').disabled = loading || !detectedMailPlatform;
  if (el('report-email-btn')) el('report-email-btn').disabled = loading || !detectedMailPlatform;
}

function classifyContextLocally(url, title) {
  const lower = `${url} ${title}`.toLowerCase();
  if (currentDomain === 'mail.google.com') return 'Gmail Web';
  if (
    currentDomain === 'outlook.live.com' ||
    currentDomain === 'outlook.office.com' ||
    currentDomain === 'outlook.office365.com'
  ) {
    return 'Outlook Web';
  }
  if (/login|signin|sign-in|sso|oauth|auth/.test(lower)) return 'Login Page';
  if (/bank|pay|checkout|billing|invoice|wallet/.test(lower)) return 'Payment / Banking';
  if (/\.edu|university|campus|student|portal/.test(lower)) return 'University Portal';
  if (/shop|store|cart|amazon|ebay/.test(lower)) return 'Shopping Site';
  if (!isValidHttp) return 'Unsupported';
  return 'General Website';
}

function getClassificationBadgeClass(classification) {
  switch (classification) {
    case 'PHISHING': return 'badge-phishing';
    case 'SUSPICIOUS': return 'badge-suspicious';
    case 'LIKELY_LEGITIMATE': return 'badge-legitimate';
    case 'INCONCLUSIVE': return 'badge-inconclusive';
    default: return 'badge-inconclusive';
  }
}

function getRiskBadgeClass(score) {
  if (score >= 80) return 'risk-critical';
  if (score >= 60) return 'risk-high';
  if (score >= 30) return 'risk-medium';
  return 'risk-low';
}

function formatDate(isoString) {
  if (!isoString) return 'Unknown';
  const date = new Date(isoString);
  if (isNaN(date.getTime())) return isoString;
  return date.toLocaleString();
}

async function getConfig() {
  return new Promise((resolve) => {
    chrome.storage.local.get(
      ['backendUrl', 'dashboardUrl', 'authToken', 'authUser', 'recentHistory'],
      (items) => {
        resolve({
          backendUrl: (items.backendUrl || DEFAULT_BACKEND).replace(/\/$/, ''),
          dashboardUrl: (items.dashboardUrl || DEFAULT_DASHBOARD).replace(/\/$/, ''),
          authToken: items.authToken || '',
          authUser: items.authUser || null,
          recentHistory: items.recentHistory || [],
        });
      }
    );
  });
}

async function fetchWithTimeout(url, options = {}, timeoutMs = 20000) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    const resp = await fetch(url, { ...options, signal: controller.signal });
    const data = await resp.json().catch(() => ({}));
    if (!resp.ok) {
      throw new Error(data.message || `HTTP ${resp.status}`);
    }
    return data;
  } catch (err) {
    if (err.name === 'AbortError') {
      throw new Error('Request timed out. Verify PhishGuard backend is running.');
    }
    throw err;
  } finally {
    clearTimeout(timer);
  }
}

function renderAuth(authUser) {
  const label = el('auth-user-label');
  if (!label) return;
  if (authUser) {
    setVisible('auth-signed-out', false);
    setVisible('auth-signed-in', true);
    label.textContent = `Signed in: ${authUser.name}`;
  } else {
    setVisible('auth-signed-out', true);
    setVisible('auth-signed-in', false);
  }
}

function renderHistory(items, dashboardUrl) {
  const list = el('history-list');
  list.textContent = '';
  if (!items.length) {
    const li = document.createElement('li');
    li.className = 'small-text';
    li.style.textAlign = 'center';
    li.style.padding = '8px';
    li.textContent = 'No recent analyses yet.';
    list.appendChild(li);
    return;
  }
  items.slice(0, 5).forEach((item) => {
    const li = document.createElement('li');
    li.className = 'history-item';
    const badgeClass = getClassificationBadgeClass(item.classification);
    li.innerHTML = `
      <span class="history-badge badge ${badgeClass}">${item.classification}</span>
      <div class="history-info">
        <div class="history-domain" title="${item.label}">${item.label}</div>
        <div class="history-meta">${item.risk_score}/100 • ${formatDate(item.created_at)}</div>
      </div>
    `;
    li.addEventListener('click', () => {
      const route = item.report_type === 'EMAIL' ? 'email' : 'website';
      chrome.tabs.create({ url: `${dashboardUrl}/analysis/${route}/${item.analysis_id}` });
    });
    list.appendChild(li);
  });
}

async function saveHistoryItem(item) {
  const cfg = await getConfig();
  const next = [item, ...cfg.recentHistory.filter((x) => x.analysis_id !== item.analysis_id)].slice(0, 5);
  return new Promise((resolve) => {
    chrome.storage.local.set({ recentHistory: next }, () => {
      renderHistory(next, cfg.dashboardUrl);
      resolve();
    });
  });
}

function displayAnalysisResults(data) {
  currentAnalysisData = data;
  const classification = data.classification || 'UNKNOWN';
  const riskScore = data.risk_score || 0;
  const badgeClass = getClassificationBadgeClass(classification);
  const riskClass = getRiskBadgeClass(riskScore);

  // Update result badge
  const resultBadge = el('result-badge');
  resultBadge.className = `badge ${badgeClass}`;
  resultBadge.textContent = classification;

  // Build results content
  const content = el('results-content');
  const isWebsite = (data.report_type || '').toUpperCase() === 'WEBSITE';
  const urls = data.url_analysis?.urls || [];
  const signals = data.suspicious_signals || [];

  let html = `
    <div class="analysis-section">
      <div class="analysis-row">
        <span class="analysis-label">Classification</span>
        <span class="analysis-value"><span class="badge ${badgeClass}">${classification}</span></span>
      </div>
      <div class="analysis-row">
        <span class="analysis-label">Risk Score</span>
        <span class="analysis-value"><span class="risk-badge ${riskClass}">${riskScore}/100</span></span>
      </div>
  `;

  if (isWebsite) {
    html += `
      <div class="analysis-row">
        <span class="analysis-label">Domain</span>
        <span class="analysis-value">${data.domain || '—'}</span>
      </div>
      <div class="analysis-row">
        <span class="analysis-label">URL</span>
        <span class="analysis-value" title="${data.analyzed_url || '—'}">${data.analyzed_url || '—'}</span>
      </div>
      <div class="analysis-row">
        <span class="analysis-label">Page Title</span>
        <span class="analysis-value" title="${data.page_title || '—'}">${data.page_title || '—'}</span>
      </div>
    `;
  } else {
    const parsed = data.parsed_email || {};
    html += `
      <div class="analysis-row">
        <span class="analysis-label">Sender</span>
        <span class="analysis-value">${parsed.sender_email || '—'}</span>
      </div>
      <div class="analysis-row">
        <span class="analysis-label">Subject</span>
        <span class="analysis-value" title="${parsed.subject || '—'}">${parsed.subject || '—'}</span>
      </div>
      <div class="analysis-row">
        <span class="analysis-label">URLs Found</span>
        <span class="analysis-value">${urls.length}</span>
      </div>
    `;
  }

  html += `</div>`;

  // Suspicious signals
  if (signals.length > 0) {
    html += `
      <div class="analysis-section">
        <div class="analysis-section-title">Suspicious Indicators</div>
        ${signals.map(s => `
          <div class="evidence-item evidence-suspicious">
            <div style="font-weight: 600; color: var(--critical); margin-bottom: 4px;">[${s.severity?.toUpperCase()}] ${s.title}</div>
            <div style="color: var(--text-secondary); font-size: 10px;">${s.evidence}</div>
          </div>
        `).join('')}
      </div>
    `;
  }

  // Threat intelligence
  const intel = data.threat_intelligence || {};
  if ((intel.phishing_matches || []).length > 0 || (intel.malware_matches || []).length > 0) {
    html += `
      <div class="analysis-section">
        <div class="analysis-section-title">Threat Intelligence Matches</div>
    `;
    (intel.phishing_matches || []).forEach(m => {
      html += `<div class="evidence-item evidence-suspicious"><div style="font-weight: 600; color: var(--critical);">[PHISHING - ${m.provider}] ${m.indicator}</div></div>`;
    });
    (intel.malware_matches || []).forEach(m => {
      html += `<div class="evidence-item evidence-hypothesis"><div style="font-weight: 600; color: var(--warning);">[MALWARE - ${m.provider}] ${m.indicator}</div></div>`;
    });
    html += `</div>`;
  }

  // Explanation summary
  const exp = data.explanation || {};
  if (exp.summary) {
    html += `
      <div class="analysis-section">
        <div class="analysis-section-title">AI Analysis</div>
        <div style="color: var(--text-secondary); font-size: 11px; line-height: 1.5;">${exp.summary}</div>
      </div>
    `;
  }

  content.innerHTML = html;
  setVisible('results-section', true);
}

async function checkBackendHealth(backendUrl) {
  try {
    await fetchWithTimeout(`${backendUrl}/v1/health`, { method: 'GET' }, 4000);
    el('conn-status').textContent = 'Backend Connected';
    el('conn-status').className = 'subtitle status-connected';
  } catch {
    el('conn-status').textContent = 'Backend Disconnected';
    el('conn-status').className = 'subtitle status-disconnected';
  }
}

async function initPopup() {
  const cfg = await getConfig();
  renderAuth(cfg.authUser);
  renderHistory(cfg.recentHistory, cfg.dashboardUrl);
  checkBackendHealth(cfg.backendUrl);

  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  if (tab) {
    activeTabId = tab.id;
    currentUrl = tab.url || '';
    currentTitle = tab.title || '';
  }

  try {
    const parsed = new URL(currentUrl);
    isValidHttp = parsed.protocol === 'http:' || parsed.protocol === 'https:';
    currentDomain = parsed.hostname.toLowerCase();
  } catch {
    isValidHttp = false;
    currentDomain = 'Unsupported page';
  }

  if (currentDomain === 'mail.google.com') detectedMailPlatform = 'gmail';
  else if (
    currentDomain === 'outlook.live.com' ||
    currentDomain === 'outlook.office.com' ||
    currentDomain === 'outlook.office365.com'
  ) {
    detectedMailPlatform = 'outlook';
  } else {
    detectedMailPlatform = null;
  }

  el('current-title').textContent = currentTitle || currentDomain;
  el('current-domain').textContent = `Domain: ${currentDomain}`;
  el('current-url').textContent = currentUrl;
  el('context-badge').textContent = classifyContextLocally(currentUrl, currentTitle);
  el('context-badge').className = `badge badge-inconclusive`;

  setVisible('invalid-url-msg', !isValidHttp);
  setVisible('email-section', Boolean(detectedMailPlatform));
  if (detectedMailPlatform) {
    el('email-platform-badge').textContent = detectedMailPlatform === 'gmail' ? 'Gmail' : 'Outlook Web';
  }

  el('analyze-site-btn').disabled = !isValidHttp;
  el('report-site-btn').disabled = !isValidHttp;
}

function buildAuthHeaders(cfg) {
  const headers = { 'Content-Type': 'application/json' };
  if (cfg.authToken) headers.Authorization = `Bearer ${cfg.authToken}`;
  return headers;
}

if (el('sign-in-btn')) {
  el('sign-in-btn').addEventListener('click', async () => {
    showError('');
    showSuccess('');
    const email = el('employee-email')?.value.trim();
    if (!email) {
      showError('Enter your organisational email (e.g. employee.a@meridian.local).');
      return;
    }
    const cfg = await getConfig();
    try {
      const res = await fetchWithTimeout(`${cfg.backendUrl}/v1/auth/token`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email }),
      });
      chrome.storage.local.set({ authToken: res.data.access_token, authUser: res.data.user }, () => {
        renderAuth(res.data.user);
        showSuccess(`Signed in as ${res.data.user.name}`);
      });
    } catch (err) {
      showError(`Sign-in failed: ${err.message}`);
    }
  });
}

if (el('sign-out-btn')) {
  el('sign-out-btn').addEventListener('click', () => {
    chrome.storage.local.remove(['authToken', 'authUser'], () => {
      renderAuth(null);
      showSuccess('Signed out.');
    });
  });
}

function extractWebsiteDomSignals() {
  return new Promise((resolve) => {
    if (!activeTabId) {
      resolve(null);
      return;
    }
    chrome.tabs.sendMessage(activeTabId, { type: 'GET_WEBSITE_DOM_SIGNALS' }, (resp) => {
      if (chrome.runtime.lastError || !resp || !resp.ok) {
        resolve(null);
        return;
      }
      resolve(resp.dom_signals);
    });
  });
}

// Analyse Website -> opens /analysis/website/:analysisId in new tab
el('analyze-site-btn').addEventListener('click', async () => {
  showError('');
  showSuccess('');
  setVisible('results-section', false);
  setLoading(true);
  const cfg = await getConfig();
  try {
    const domSignals = await extractWebsiteDomSignals();
    const res = await fetchWithTimeout(`${cfg.backendUrl}/extension/analyse/website`, {
      method: 'POST',
      headers: buildAuthHeaders(cfg),
      body: JSON.stringify({
        url: currentUrl,
        page_title: currentTitle,
        source: 'browser_extension',
        use_llm: true,
        dom_signals: domSignals,
      }),
    });
    const data = res.data;
    await saveHistoryItem({
      analysis_id: data.analysis_id,
      report_type: 'WEBSITE',
      label: currentDomain,
      classification: data.classification,
      risk_score: data.risk_score,
      created_at: new Date().toISOString(),
    });
    if (activeTabId) {
      chrome.runtime.sendMessage({ type: 'SET_BADGE', tabId: activeTabId, classification: data.classification });
    }
    displayAnalysisResults(data);
    showSuccess('Analysis complete.');
  } catch (err) {
    showError(`Website analysis failed: ${err.message}`);
  } finally {
    setLoading(false);
  }
});

// Report Website directly to SOC
el('report-site-btn').addEventListener('click', async () => {
  if (reportedUrls.has(currentUrl)) return;
  showError('');
  showSuccess('');
  setLoading(true);
  const cfg = await getConfig();
  try {
    const domSignals = await extractWebsiteDomSignals();
    const res = await fetchWithTimeout(`${cfg.backendUrl}/extension/report/website`, {
      method: 'POST',
      headers: buildAuthHeaders(cfg),
      body: JSON.stringify({
        url: currentUrl,
        page_title: currentTitle,
        source: 'browser_extension',
        use_llm: true,
        dom_signals: domSignals,
      }),
    });
    reportedUrls.add(currentUrl);
    showSuccess(
      res.data.duplicate_prevented
        ? 'Website already reported recently.'
        : `Website reported to SOC (Report ID: ${res.data.report_id.slice(0, 8)}).`
    );
  } catch (err) {
    showError(`Website report failed: ${err.message}`);
  } finally {
    setLoading(false);
  }
});

function extractEmailFromActiveTab() {
  return new Promise((resolve, reject) => {
    if (!activeTabId || !detectedMailPlatform) {
      reject(new Error('Open Gmail or Outlook Web first.'));
      return;
    }
    const msgType = detectedMailPlatform === 'gmail' ? 'EXTRACT_GMAIL_EMAIL' : 'EXTRACT_OUTLOOK_EMAIL';
    chrome.tabs.sendMessage(activeTabId, { type: msgType }, (resp) => {
      if (chrome.runtime.lastError) {
        reject(new Error('Could not communicate with mail page. Reload the Gmail/Outlook tab and try again.'));
        return;
      }
      if (!resp || !resp.ok) {
        reject(new Error(resp?.reason || 'No opened email found.'));
        return;
      }
      resolve(resp);
    });
  });
}

// Analyse This Email -> opens /analysis/email/:analysisId in new tab
el('analyze-email-btn').addEventListener('click', async () => {
  showError('');
  showSuccess('');
  setVisible('results-section', false);
  setLoading(true);
  const cfg = await getConfig();
  try {
    const extracted = await extractEmailFromActiveTab();
    const res = await fetchWithTimeout(`${cfg.backendUrl}/extension/analyse/email`, {
      method: 'POST',
      headers: buildAuthHeaders(cfg),
      body: JSON.stringify({
        ...extracted.data,
        source: extracted.source,
        use_llm: true,
      }),
    });
    const data = res.data;
    await saveHistoryItem({
      analysis_id: data.analysis_id,
      report_type: 'EMAIL',
      label: extracted.data.subject || extracted.data.sender_email || 'Email',
      classification: data.classification,
      risk_score: data.risk_score,
      created_at: new Date().toISOString(),
    });
    displayAnalysisResults(data);
    showSuccess('Analysis complete.');
  } catch (err) {
    showError(`Email analysis failed: ${err.message}`);
  } finally {
    setLoading(false);
  }
});

// Report This Email -> persists to SOC database
el('report-email-btn').addEventListener('click', async () => {
  showError('');
  showSuccess('');
  setLoading(true);
  const cfg = await getConfig();
  try {
    const extracted = await extractEmailFromActiveTab();
    const res = await fetchWithTimeout(`${cfg.backendUrl}/extension/report/email`, {
      method: 'POST',
      headers: buildAuthHeaders(cfg),
      body: JSON.stringify({
        ...extracted.data,
        source: extracted.source,
        use_llm: true,
      }),
    });
    showSuccess(`Email reported to SOC (Report ID: ${res.data.report_id.slice(0, 8)}).`);
  } catch (err) {
    showError(`Email report failed: ${err.message}`);
  } finally {
    setLoading(false);
  }
});

// View full report button
el('view-full-report-btn').addEventListener('click', async () => {
  if (!currentAnalysisData) return;
  const cfg = await getConfig();
  const route = (currentAnalysisData.report_type || '').toUpperCase() === 'EMAIL' ? 'email' : 'website';
  chrome.tabs.create({ url: `${cfg.dashboardUrl}/analysis/${route}/${currentAnalysisData.analysis_id}` });
});

// Report to SOC button
el('report-to-soc-btn').addEventListener('click', async () => {
  if (!currentAnalysisData) return;
  const cfg = await getConfig();
  const isWebsite = (currentAnalysisData.report_type || '').toUpperCase() === 'WEBSITE';
  try {
    if (isWebsite) {
      const res = await fetchWithTimeout(`${cfg.backendUrl}/extension/report/website`, {
        method: 'POST',
        headers: buildAuthHeaders(cfg),
        body: JSON.stringify({
          url: currentUrl,
          page_title: currentTitle,
          source: 'browser_extension',
          use_llm: false,
          analysis_id: currentAnalysisData.analysis_id,
        }),
      });
      reportedUrls.add(currentUrl);
      showSuccess(res.data.duplicate_prevented ? 'Website already reported recently.' : `Website reported to SOC (Report ID: ${res.data.report_id.slice(0, 8)}).`);
    } else {
      const parsed = currentAnalysisData.parsed_email || {};
      const urls = currentAnalysisData.url_analysis?.urls || [];
      const res = await fetchWithTimeout(`${cfg.backendUrl}/extension/report/email`, {
        method: 'POST',
        headers: buildAuthHeaders(cfg),
        body: JSON.stringify({
          sender_email: parsed.sender_email || '',
          display_name: parsed.display_name || '',
          reply_to: parsed.reply_to_email || '',
          subject: parsed.subject || '',
          body: urls.map(u => u.url).join(' ') || parsed.subject || 'Reported email',
          source: currentAnalysisData.source || 'gmail',
          analysis_id: currentAnalysisData.analysis_id,
          use_llm: false,
        }),
      });
      showSuccess(`Email reported to SOC (Report ID: ${res.data.report_id.slice(0, 8)}).`);
    }
  } catch (err) {
    showError(`Report failed: ${err.message}`);
  }
});

el('open-options').addEventListener('click', () => chrome.runtime.openOptionsPage());

el('open-dashboard').addEventListener('click', async () => {
  const cfg = await getConfig();
  chrome.tabs.create({ url: `${cfg.dashboardUrl}/admin` });
});

const shieldToggle = el('active-shield-toggle');
const shieldStatusLabel = el('shield-status-label');
if (shieldToggle && chrome?.storage?.local) {
  chrome.storage.local.get(
    {
      activeShieldEnabled: true,
      activeShieldStats: { checked: 0, threats: 0, brandImpersonations: 0 },
      tabScanResults: {},
    },
    ({ activeShieldEnabled, activeShieldStats, tabScanResults }) => {
      shieldToggle.checked = Boolean(activeShieldEnabled);
      if (shieldStatusLabel) {
        shieldStatusLabel.textContent = activeShieldEnabled ? 'Protection Enabled' : 'Protection Disabled';
      }
      if (el('stat-checked')) el('stat-checked').textContent = String(activeShieldStats?.checked || 0);
      if (el('stat-threats')) el('stat-threats').textContent = String(activeShieldStats?.threats || 0);
      if (el('stat-brands')) el('stat-brands').textContent = String(activeShieldStats?.brandImpersonations || 0);

      chrome.tabs.query({ active: true, currentWindow: true }, (tabs) => {
        const t = tabs?.[0];
        const bgScan = t ? tabScanResults?.[String(t.id)] : null;
        if (bgScan && el('last-bg-scan')) {
          el('last-bg-scan').textContent = `Active Shield: ${bgScan.active_shield_classification || bgScan.classification} (Risk ${bgScan.risk_score ?? 0}/100)`;
          setVisible('last-bg-scan', true);
        }
      });
    }
  );
  shieldToggle.addEventListener('change', (e) => {
    const enabled = e.target.checked;
    chrome.storage.local.set({ activeShieldEnabled: enabled });
    if (shieldStatusLabel) {
      shieldStatusLabel.textContent = enabled ? 'Protection Enabled' : 'Protection Disabled';
    }
  });
}

initPopup();