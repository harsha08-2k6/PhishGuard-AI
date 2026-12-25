// Separate Outlook Web DOM extractor. Only runs when explicitly requested by user action.
chrome.runtime.onMessage.addListener((message, _sender, sendResponse) => {
  if (!message || message.type !== 'EXTRACT_OUTLOOK_EMAIL') {
    return false;
  }

  try {
    const subjectEl =
      document.querySelector('[data-testid="message-subject"]') ||
      document.querySelector('[role="main"] [role="heading"]');
    const subject = subjectEl ? subjectEl.textContent.trim() : '';

    let senderEmail = '';
    let displayName = '';
    const senderCandidates = document.querySelectorAll(
      '[data-testid="sender-info"] span, [aria-label*="@"], span[title*="@"]'
    );
    for (const el of senderCandidates) {
      const raw = (el.getAttribute('title') || el.getAttribute('aria-label') || el.textContent || '').trim();
      const match = raw.match(/[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}/);
      if (match) {
        senderEmail = match[0].toLowerCase();
        displayName = raw.replace(match[0], '').replace(/[<>()]/g, '').trim();
        break;
      }
    }

    const bodyEl =
      document.querySelector('[aria-label="Message body"]') ||
      document.querySelector('[data-testid="message-body"]') ||
      document.querySelector('[role="document"]');
    const bodyText = bodyEl ? bodyEl.innerText.trim() : '';

    const extractedLinks = [];
    if (bodyEl) {
      bodyEl.querySelectorAll('a[href]').forEach((a) => {
        const href = (a.getAttribute('href') || '').trim();
        if (href.startsWith('http://') || href.startsWith('https://')) {
          extractedLinks.push({
            href,
            display_text: (a.textContent || '').trim().slice(0, 300),
          });
        }
      });
    }

    // Extract attachment filenames from Outlook Web attachment items
    const attachmentsMeta = [];
    document.querySelectorAll('[data-testid="attachment-item"], [aria-label*="Attachment"]').forEach((el) => {
      const fname = (el.getAttribute('title') || el.textContent || '').trim().split('\n')[0];
      if (fname && !attachmentsMeta.some((a) => a.filename === fname)) {
        attachmentsMeta.push({ filename: fname.slice(0, 120), content_type: 'unknown', size_bytes: 0 });
      }
    });

    if (!subject && !senderEmail && !bodyText) {
      sendResponse({
        ok: false,
        reason: 'No opened email detected in Outlook Web. Open a specific email and try again.',
      });
      return false;
    }

    sendResponse({
      ok: true,
      source: 'outlook',
      data: {
        sender_email: senderEmail,
        display_name: displayName,
        reply_to: '',
        subject,
        body: bodyText.slice(0, 45000),
        headers: '',
        extracted_links: extractedLinks.slice(0, 100),
        attachments_metadata: attachmentsMeta.slice(0, 20),
      },
    });
  } catch (err) {
    sendResponse({ ok: false, reason: `Outlook extraction error: ${err.message}` });
  }
  return false;
});
