// Minimal read-only content script: only runs on explicit user click.
// Never reads entered form values, passwords, or cookies.
chrome.runtime.onMessage.addListener((message, _sender, sendResponse) => {
  if (!message) return false;

  if (message.type === 'GET_PAGE_CONTEXT') {
    sendResponse({ url: window.location.href, title: document.title || '' });
    return false;
  }

  if (message.type === 'GET_WEBSITE_DOM_SIGNALS') {
    try {
      const metaEl = document.querySelector('meta[name="description"]');
      const metaDescription = metaEl ? (metaEl.getAttribute('content') || '').trim().slice(0, 350) : '';

      const hasPasswordField = Boolean(document.querySelector('input[type="password"]'));

      const formActions = [];
      document.querySelectorAll('form[action]').forEach((form) => {
        const rawAction = (form.getAttribute('action') || '').trim();
        if (rawAction && !rawAction.startsWith('#') && !rawAction.startsWith('javascript:')) {
          try {
            const resolved = new URL(rawAction, window.location.href).href;
            if (!formActions.includes(resolved) && formActions.length < 10) {
              formActions.push(resolved);
            }
          } catch {
            // ignore invalid action URL
          }
        }
      });

      const currentHost = window.location.hostname.toLowerCase();
      const externalLinks = [];
      document.querySelectorAll('a[href]').forEach((a) => {
        const href = (a.getAttribute('href') || '').trim();
        if (href.startsWith('http://') || href.startsWith('https://')) {
          try {
            const u = new URL(href);
            if (u.hostname.toLowerCase() !== currentHost && !externalLinks.includes(href) && externalLinks.length < 25) {
              externalLinks.push(href);
            }
          } catch {
            // ignore
          }
        }
      });

      const rawText = document.body ? document.body.innerText || '' : '';
      const visibleExcerpt = rawText.replace(/\s+/g, ' ').trim().slice(0, 800);

      const loginIndicators = [];
      if (hasPasswordField) loginIndicators.push('password_input_present');
      if (/\b(sign in|log in|verify your account|password)\b/i.test(`${document.title} ${visibleExcerpt.slice(0, 250)}`)) {
        loginIndicators.push('login_keywords_visible');
      }

      sendResponse({
        ok: true,
        dom_signals: {
          page_title: (document.title || '').slice(0, 300),
          meta_description: metaDescription,
          has_password_field: hasPasswordField,
          form_actions: formActions,
          external_links: externalLinks,
          visible_text_excerpt: visibleExcerpt,
          login_indicators: loginIndicators,
        },
      });
    } catch (err) {
      sendResponse({ ok: false, reason: err.message });
    }
  }
  return false;
});
