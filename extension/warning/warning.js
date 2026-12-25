const params = new URLSearchParams(window.location.search);
const tabId = params.get('tabId');

const el = (id) => document.getElementById(id);

let pending = null;

function renderWarning(data) {
  pending = data;
  el('requested-url').textContent = data.url || 'Unknown URL';
  el('threat-category').textContent = data.active_shield_classification || data.classification || 'Phishing';
  el('risk-score').textContent = `${data.risk_score ?? 0}/100 (Heuristic)`;
  el('risk-badge').textContent = data.classification || 'PHISHING';
  el('suspected-brand').textContent = data.brandshield?.suspected_brand || 'None detected';

  if (data.brandshield?.suspected_brand) {
    el('warning-title').textContent = `Suspected ${data.brandshield.suspected_brand} Impersonation`;
  }

  const list = el('evidence-list');
  list.innerHTML = '';
  const items = [];
  if (data.explanation?.summary) items.push(data.explanation.summary);
  if (data.brandshield?.evidence_summary) items.push(data.brandshield.evidence_summary);
  for (const ev of (data.evidence || []).slice(0, 5)) {
    const text = typeof ev === 'string' ? ev : ev.evidence || ev.reason || ev.title;
    if (text && !items.includes(text)) items.push(text);
  }
  if (items.length === 0) {
    items.push('Multiple high-risk phishing or domain-impersonation indicators were detected.');
  }
  for (const text of items) {
    const li = document.createElement('li');
    li.textContent = text;
    list.appendChild(li);
  }
}

if (tabId && chrome?.storage?.local) {
  const key = `pendingWarning_${tabId}`;
  chrome.storage.local.get([key], (res) => {
    if (res[key]) {
      renderWarning(res[key]);
    } else {
      el('requested-url').textContent = 'No pending warning details found.';
    }
  });
}

el('return-safety-btn').addEventListener('click', () => {
  chrome.storage.local.get({ dashboardUrl: 'http://localhost:5173' }, ({ dashboardUrl }) => {
    window.location.replace(`${dashboardUrl}/extension`);
  });
});

el('view-report-btn').addEventListener('click', () => {
  chrome.storage.local.get({ dashboardUrl: 'http://localhost:5173' }, ({ dashboardUrl }) => {
    const url = pending?.analysis_id
      ? `${dashboardUrl}/analysis/website/${pending.analysis_id}`
      : `${dashboardUrl}/extension`;
    chrome.tabs.create({ url });
  });
});

el('continue-anyway-btn').addEventListener('click', () => {
  if (!pending?.url) return;
  chrome.runtime.sendMessage({ type: 'ALLOW_URL_ONCE', url: pending.url }, () => {
    window.location.replace(pending.url);
  });
});
