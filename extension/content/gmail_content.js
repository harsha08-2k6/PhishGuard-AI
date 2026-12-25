// Separate Gmail Web DOM extractor. Only runs when explicitly requested by user action.
chrome.runtime.onMessage.addListener((message, _sender, sendResponse) => {
  if (!message || message.type !== 'EXTRACT_GMAIL_EMAIL') {
    return false;
  }

  try {
    const subjectEl = document.querySelector('h2.hP') || document.querySelector('[data-legacy-thread-id] h2');
    const subject = subjectEl ? subjectEl.textContent.trim() : '';

    const senderEl =
      document.querySelector('span.gD[email]') ||
      document.querySelector('[data-message-id] [email]');
    const senderEmail = senderEl ? (senderEl.getAttribute('email') || '').trim() : '';
    const displayName = senderEl
      ? (senderEl.getAttribute('name') || senderEl.textContent || '').trim()
      : '';

    // Check expanded Gmail details table for Reply-To if user opened the details popover
    let replyTo = '';
    document.querySelectorAll('table.ajC tr').forEach((row) => {
      const label = (row.textContent || '').toLowerCase();
      if (label.includes('reply-to')) {
        const match = (row.textContent || '').match(/[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}/);
        if (match) replyTo = match[0].toLowerCase();
      }
    });

    const bodyEl =
      document.querySelector('div.a3s.aiL') ||
      document.querySelector('div.a3s') ||
      document.querySelector('[data-message-id] .ii.gt');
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

    // Extract attachment filenames from Gmail attachment chips (never executes attachments)
    const attachmentsMeta = [];
    document.querySelectorAll('span.aV3, div.aZo span[title]').forEach((el) => {
      const fname = (el.getAttribute('title') || el.textContent || '').trim();
      if (fname && !attachmentsMeta.some((a) => a.filename === fname)) {
        attachmentsMeta.push({ filename: fname, content_type: 'unknown', size_bytes: 0 });
      }
    });

    if (!subject && !senderEmail && !bodyText) {
      sendResponse({
        ok: false,
        reason: 'No opened email detected in Gmail. Open a specific email message and try again.',
      });
      return false;
    }

    sendResponse({
      ok: true,
      source: 'gmail',
      data: {
        sender_email: senderEmail,
        display_name: displayName,
        reply_to: replyTo,
        subject,
        body: bodyText.slice(0, 45000),
        headers: '',
        extracted_links: extractedLinks.slice(0, 100),
        attachments_metadata: attachmentsMeta.slice(0, 20),
      },
    });
  } catch (err) {
    sendResponse({ ok: false, reason: `Gmail extraction error: ${err.message}` });
  }
  return false;
});
