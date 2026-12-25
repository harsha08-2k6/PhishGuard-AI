const DEFAULT_BACKEND = 'http://127.0.0.1:8000/api';
const DEFAULT_DASHBOARD = 'http://localhost:5173';

const el = (id) => document.getElementById(id);

function showStatus(message, type = 'info') {
  const statusEl = el('status');
  statusEl.textContent = message;
  statusEl.className = `status ${type}`;
  statusEl.classList.remove('hidden');
}

function hideStatus() {
  el('status').classList.add('hidden');
}

async function testBackendConnection(url) {
  try {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 5000);
    const resp = await fetch(`${url.replace(/\/$/, '')}/v1/health`, {
      method: 'GET',
      signal: controller.signal,
    });
    clearTimeout(timer);
    const data = await resp.json().catch(() => ({}));
    if (resp.ok && data.database === 'connected') {
      return { ok: true, message: 'Backend connected successfully' };
    }
    return { ok: false, message: data.message || `Backend responded with HTTP ${resp.status}` };
  } catch (err) {
    if (err.name === 'AbortError') {
      return { ok: false, message: 'Connection timed out' };
    }
    return { ok: false, message: err.message };
  }
}

async function loadSettings() {
  chrome.storage.local.get(
    ['backendUrl', 'dashboardUrl', 'authUser', 'preferences'],
    (items) => {
      el('backend-url').value = items.backendUrl || DEFAULT_BACKEND;
      el('dashboard-url').value = items.dashboardUrl || DEFAULT_DASHBOARD;
      el('auto-analyze').checked = items.preferences?.autoAnalyze || false;
      el('use-llm').checked = items.preferences?.useLlm !== false;
      el('dom-extraction').checked = items.preferences?.domExtraction !== false;
      el('notify-phishing').checked = items.preferences?.notifyPhishing !== false;
      el('notify-suspicious').checked = items.preferences?.notifySuspicious !== false;
      el('badge-enabled').checked = items.preferences?.badgeEnabled !== false;

      if (items.authUser) {
        el('account-email').textContent = `${items.authUser.name} (${items.authUser.email})`;
        el('sign-out-options-btn').disabled = false;
      } else {
        el('account-email').textContent = 'Not signed in';
        el('sign-out-options-btn').disabled = true;
      }
    }
  );
}

el('test-connection-btn').addEventListener('click', async () => {
  const btn = el('test-connection-btn');
  const url = el('backend-url').value.trim() || DEFAULT_BACKEND;
  btn.disabled = true;
  btn.textContent = 'Testing...';
  hideStatus();

  const result = await testBackendConnection(url);

  btn.disabled = false;
  btn.textContent = 'Test Backend Connection';

  if (result.ok) {
    showStatus(result.message, 'success');
  } else {
    showStatus(`Connection failed: ${result.message}`, 'error');
  }
});

el('save-btn').addEventListener('click', () => {
  const backendUrl = el('backend-url').value.trim() || DEFAULT_BACKEND;
  const dashboardUrl = el('dashboard-url').value.trim() || DEFAULT_DASHBOARD;

  const preferences = {
    autoAnalyze: el('auto-analyze').checked,
    useLlm: el('use-llm').checked,
    domExtraction: el('dom-extraction').checked,
    notifyPhishing: el('notify-phishing').checked,
    notifySuspicious: el('notify-suspicious').checked,
    badgeEnabled: el('badge-enabled').checked,
  };

  chrome.storage.local.set(
    { backendUrl, dashboardUrl, preferences },
    () => {
      showStatus('Settings saved successfully.', 'success');
      setTimeout(hideStatus, 3000);
    }
  );
});

el('sign-out-options-btn').addEventListener('click', () => {
  chrome.storage.local.remove(['authToken', 'authUser'], () => {
    el('account-email').textContent = 'Not signed in';
    el('sign-out-options-btn').disabled = true;
    showStatus('Signed out successfully.', 'success');
    setTimeout(hideStatus, 3000);
  });
});

loadSettings();