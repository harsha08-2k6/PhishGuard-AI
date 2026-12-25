"""Safe email preprocessing and .eml parsing using Python's standard email package."""

from dataclasses import dataclass, field
from email import policy
from email.parser import BytesParser
from email.utils import getaddresses, parseaddr
from html.parser import HTMLParser
import re
from typing import Dict, List, Optional


class _SafeHTMLTextAndLinkExtractor(HTMLParser):
    """Extracts plain text and <a href="...">display_text</a> pairs without executing HTML."""

    def __init__(self) -> None:
        super().__init__()
        self.text_parts: List[str] = []
        self.anchors: List[Dict[str, str]] = []
        self._in_anchor = False
        self._current_href = ""
        self._current_anchor_text: List[str] = []
        self._skip_tag = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, Optional[str]]]) -> None:
        lower = tag.lower()
        if lower in ("script", "style", "iframe", "object", "embed"):
            self._skip_tag = True
            return
        if lower == "a":
            self._in_anchor = True
            attr_dict = dict(attrs)
            self._current_href = (attr_dict.get("href") or "").strip()
            self._current_anchor_text = []

    def handle_endtag(self, tag: str) -> None:
        lower = tag.lower()
        if lower in ("script", "style", "iframe", "object", "embed"):
            self._skip_tag = False
            return
        if lower == "a" and self._in_anchor:
            display = " ".join("".join(self._current_anchor_text).split())
            if self._current_href:
                self.anchors.append({"href": self._current_href, "display_text": display})
            self._in_anchor = False
            self._current_href = ""
            self._current_anchor_text = []

    def handle_data(self, data: str) -> None:
        if self._skip_tag:
            return
        self.text_parts.append(data)
        if self._in_anchor:
            self._current_anchor_text.append(data)


@dataclass
class ParsedEmail:
    """Normalized, untrusted email representation for downstream analyzers."""

    sender_email: str
    sender_domain: str
    display_name: str
    reply_to_email: str
    reply_to_domain: str
    subject: str
    plain_text_body: str
    to_addresses: List[str] = field(default_factory=list)
    cc_addresses: List[str] = field(default_factory=list)
    date: str = ""
    message_id: str = ""
    received_headers: List[str] = field(default_factory=list)
    has_html_body: bool = False
    attachments_metadata: List[Dict[str, object]] = field(default_factory=list)
    raw_urls: List[str] = field(default_factory=list)
    anchor_links: List[Dict[str, str]] = field(default_factory=list)
    url_domains: List[str] = field(default_factory=list)
    auth_headers: Dict[str, str] = field(default_factory=dict)
    warnings: List[str] = field(default_factory=list)


_URL_REGEX = re.compile(r"https?://[^\s<>\"'\)\]]+", re.IGNORECASE)
_EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")


def normalize_email_address(raw_value: str) -> tuple[str, str, str]:
    """Return (display_name, normalized_email, domain) from a raw address string."""
    if not raw_value:
        return "", "", ""
    name, addr = parseaddr(raw_value.strip())
    email_addr = addr.strip().lower()
    domain = email_addr.split("@", 1)[1] if "@" in email_addr else ""
    return name.strip(), email_addr, domain


def _parse_address_list(raw_values: List[str]) -> List[str]:
    if not raw_values:
        return []
    return [addr.strip().lower() for _name, addr in getaddresses(raw_values) if addr and "@" in addr]


def extract_domain_from_url(url: str) -> str:
    """Safely extract lowercase hostname (without port) from a URL string."""
    match = re.match(r"^[a-zA-Z][a-zA-Z0-9+\-.]*://([^/?#]+)", url.strip())
    if not match:
        return ""
    host = match.group(1).lower()
    if "@" in host:
        host = host.rsplit("@", 1)[-1]
    if host.startswith("["):
        return host.split("]", 1)[0] + "]"
    return host.split(":", 1)[0]


def html_to_text_and_links(raw_html: str) -> tuple[str, List[Dict[str, str]]]:
    """Convert untrusted HTML to plain text and extract anchor href/display pairs."""
    extractor = _SafeHTMLTextAndLinkExtractor()
    extractor.feed(raw_html)
    extractor.close()
    text = " ".join("".join(extractor.text_parts).split())
    return text, extractor.anchors


def parse_auth_headers(headers_text: str) -> Dict[str, str]:
    """Parse SPF, DKIM, and DMARC status if present in raw email headers."""
    if not headers_text:
        return {}
    parsed: Dict[str, str] = {}
    for key in ("spf", "dkim", "dmarc"):
        match = re.search(rf"\b{key}=(pass|fail|softfail|neutral|none|temperror|permerror)\b", headers_text, re.I)
        if match:
            parsed[key] = match.group(1).lower()
    return parsed


def _extract_header_value(headers_text: str, name: str) -> str:
    if not headers_text:
        return ""
    match = re.search(rf"^{re.escape(name)}:\s*(.+)$", headers_text, re.I | re.MULTILINE)
    return match.group(1).strip() if match else ""


def parse_email_fields(
    sender_email: str = "",
    display_name: str = "",
    reply_to: str = "",
    subject: str = "",
    body: str = "",
    headers: str = "",
    to_addresses: Optional[List[str]] = None,
    cc_addresses: Optional[List[str]] = None,
    date: str = "",
    message_id: str = "",
    received_headers: Optional[List[str]] = None,
    attachments_metadata: Optional[List[Dict[str, object]]] = None,
) -> ParsedEmail:
    """Validate, normalize, and extract URLs/domains/metadata from structured email inputs."""
    warnings: List[str] = []

    parsed_name, norm_sender, sender_domain = normalize_email_address(sender_email)
    final_display = (display_name or parsed_name).strip()
    if not norm_sender or not _EMAIL_REGEX.match(norm_sender):
        warnings.append("Sender email address is missing or malformed.")

    _, norm_reply_to, reply_to_domain = normalize_email_address(reply_to)
    if reply_to and (not norm_reply_to or not _EMAIL_REGEX.match(norm_reply_to)):
        warnings.append("Reply-To address is malformed.")

    raw_body = (body or "").strip()
    if not raw_body:
        warnings.append("Email body is empty.")

    has_html = bool("<" in raw_body and ">" in raw_body and re.search(r"<(html|body|p|a|div|br)\b", raw_body, re.I))
    anchor_links: List[Dict[str, str]] = []
    if has_html:
        plain_text, anchor_links = html_to_text_and_links(raw_body)
    else:
        plain_text = " ".join(raw_body.split())

    text_urls = _URL_REGEX.findall(raw_body)
    href_urls = [a["href"] for a in anchor_links if a.get("href", "").lower().startswith(("http://", "https://"))]
    all_urls = list(dict.fromkeys(text_urls + href_urls))
    url_domains = list(dict.fromkeys(d for d in (extract_domain_from_url(u) for u in all_urls) if d))

    auth_headers = parse_auth_headers(headers)
    final_date = date or _extract_header_value(headers, "Date")
    final_msg_id = message_id or _extract_header_value(headers, "Message-ID")
    final_received = received_headers if received_headers is not None else re.findall(
        r"^Received:\s*(.+)$", headers or "", re.I | re.MULTILINE
    )

    final_to = to_addresses if to_addresses is not None else _parse_address_list(
        [_extract_header_value(headers, "To")]
    )
    final_cc = cc_addresses if cc_addresses is not None else _parse_address_list(
        [_extract_header_value(headers, "Cc")]
    )

    return ParsedEmail(
        sender_email=norm_sender,
        sender_domain=sender_domain,
        display_name=final_display,
        reply_to_email=norm_reply_to,
        reply_to_domain=reply_to_domain,
        subject=(subject or "").strip(),
        plain_text_body=plain_text,
        to_addresses=final_to,
        cc_addresses=final_cc,
        date=final_date,
        message_id=final_msg_id,
        received_headers=final_received,
        has_html_body=has_html,
        attachments_metadata=attachments_metadata or [],
        raw_urls=all_urls,
        anchor_links=anchor_links,
        url_domains=url_domains,
        auth_headers=auth_headers,
        warnings=warnings,
    )


def parse_raw_eml(raw_bytes: bytes) -> ParsedEmail:
    """Safely parse a raw .eml file without executing attachments or scripts."""
    msg = BytesParser(policy=policy.default).parsebytes(raw_bytes)
    from_header = str(msg.get("From", ""))
    reply_to_header = str(msg.get("Reply-To", ""))
    subject = str(msg.get("Subject", ""))
    date_header = str(msg.get("Date", ""))
    message_id = str(msg.get("Message-ID", ""))
    to_addrs = _parse_address_list([str(v) for v in msg.get_all("To", [])])
    cc_addrs = _parse_address_list([str(v) for v in msg.get_all("Cc", [])])
    received_list = [str(v).strip() for v in msg.get_all("Received", [])]

    header_lines = [f"{k}: {v}" for k, v in msg.items()]
    headers_text = "\n".join(header_lines)

    plain_parts: List[str] = []
    html_parts: List[str] = []
    attachments_meta: List[Dict[str, object]] = []

    if msg.is_multipart():
        for part in msg.walk():
            disp = part.get_content_disposition()
            filename = part.get_filename()
            if disp == "attachment" or filename:
                payload = part.get_payload(decode=True) or b""
                attachments_meta.append({
                    "filename": str(filename or "unnamed_attachment"),
                    "content_type": part.get_content_type(),
                    "size_bytes": len(payload),
                })
                continue
            ctype = part.get_content_type()
            try:
                content = part.get_content()
            except Exception:
                continue
            if isinstance(content, bytes):
                content = content.decode("utf-8", errors="replace")
            if ctype == "text/html":
                html_parts.append(str(content))
            elif ctype == "text/plain":
                plain_parts.append(str(content))
    else:
        try:
            content = msg.get_content()
        except Exception:
            content = ""
        if msg.get_content_type() == "text/html":
            html_parts.append(str(content))
        else:
            plain_parts.append(str(content))

    combined_body = "\n".join(html_parts) if html_parts else "\n".join(plain_parts)
    display_name, _, _ = normalize_email_address(from_header)

    return parse_email_fields(
        sender_email=from_header,
        display_name=display_name,
        reply_to=reply_to_header,
        subject=subject,
        body=combined_body,
        headers=headers_text,
        to_addresses=to_addrs,
        cc_addresses=cc_addrs,
        date=date_header,
        message_id=message_id,
        received_headers=received_list,
        attachments_metadata=attachments_meta,
    )
