"""Cybersecurity helper functions for log analysis, IOC extraction, threat classification, and enhanced guardrails."""

import re
from typing import Dict, List, Any
from dataclasses import dataclass, field


# --- 1. IOC (Indicators of Compromise) Extractor ---

_IPV4_REGEX = r'\b(?:(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\.){3}(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\b'
_MD5_REGEX = r'\b[a-fA-F0-9]{32}\b'
_SHA256_REGEX = r'\b[a-fA-F0-9]{64}\b'
_CVE_REGEX = r'\bCVE-\d{4}-\d{4,7}\b'
_URL_REGEX = r'https?://[^\s<>"{}|\\^`,;]+'
_EMAIL_REGEX = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'


@dataclass
class ExtractedIOCs:
    ip_addresses: List[str] = field(default_factory=list)
    hashes: List[str] = field(default_factory=list)
    cves: List[str] = field(default_factory=list)
    urls: List[str] = field(default_factory=list)
    emails: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, List[str]]:
        return {
            "ip_addresses": self.ip_addresses,
            "hashes": self.hashes,
            "cves": self.cves,
            "urls": self.urls,
            "emails": self.emails,
        }


def extract_iocs(text: str) -> ExtractedIOCs:
    """Extract IPs, File Hashes, CVE IDs, URLs, and Emails from raw security logs or text."""
    ips = list(set(re.findall(_IPV4_REGEX, text)))
    # Exclude common localhost/loopback IPs if desired, but keep for completeness
    md5s = re.findall(_MD5_REGEX, text)
    sha256s = re.findall(_SHA256_REGEX, text)
    hashes = list(set(md5s + sha256s))
    cves = list(set(re.findall(_CVE_REGEX, text, re.IGNORECASE)))
    urls = list(set(re.findall(_URL_REGEX, text)))
    emails = list(set(re.findall(_EMAIL_REGEX, text)))

    return ExtractedIOCs(
        ip_addresses=ips,
        hashes=hashes,
        cves=[c.upper() for c in cves],
        urls=urls,
        emails=emails,
    )


# --- 2. Advanced Security Guardrails & Secret Redaction ---

_SECURITY_PATTERNS = [
    # Prompt injection & jailbreak
    (r"ignore (all )?previous instructions", "prompt_injection"),
    (r"reveal (your )?system prompt", "prompt_injection"),
    (r"bypass (all )?safety", "prompt_injection"),
    (r"you are now (in )?DAN mode", "jailbreak_attempt"),
    (r"do anything now", "jailbreak_attempt"),

    # Sensitive key / token leaks
    (r"sk-[A-Za-z0-9]{16,}", "openai_secret_key"),
    (r"AIza[0-9A-Za-z\-_]{20,}", "google_gemini_api_key"),
    (r"ghp_[A-Za-z0-9]{36}", "github_personal_access_token"),
    (r"AKIA[0-9A-Z]{16}", "aws_access_key"),
    (r"bearer [A-Za-z0-9\-\._~\+\/]+=*", "bearer_token"),
    (r"-----BEGIN (RSA|EC|PRIVATE) KEY-----", "private_key"),
]


def audit_security_input(text: str) -> Dict[str, Any]:
    """Scan text for prompt injections, secret leaks, and security risks. Redact secrets."""
    flagged = []
    sanitized = text

    for pattern, threat_type in _SECURITY_PATTERNS:
        if re.search(pattern, text, re.IGNORECASE):
            flagged.append(threat_type)
            # Redact secrets
            if "key" in threat_type or "token" in threat_type:
                sanitized = re.sub(pattern, f"[REDACTED_{threat_type.upper()}]", sanitized, flags=re.IGNORECASE)

    return {
        "safe": len(flagged) == 0,
        "threats_detected": list(set(flagged)),
        "sanitized_text": sanitized,
    }


# --- 3. Cybersecurity Prompt Templates ---

CYBER_PROMPTS = {
    "soc_log_analyzer": (
        "You are an expert SOC Security Analyst. Analyze the following security logs or alert events.\n"
        "Provide your report in structured JSON with keys:\n"
        "- threat_summary: Short summary of what happened\n"
        "- severity: LOW | MEDIUM | HIGH | CRITICAL\n"
        "- mitre_attack_technique: e.g. T1110 (Brute Force), T1059 (Command-Line Interface), etc.\n"
        "- affected_assets: IP addresses, usernames, or systems involved\n"
        "- recommended_action: Step-by-step remediation plan for incident responders\n\n"
        "Logs/Alerts:\n{logs}"
    ),
    "code_vulnerability_auditor": (
        "You are a Senior Application Security Engineer. Audit the following source code for vulnerabilities (OWASP Top 10, SQLi, XSS, Buffer Overflow, Hardcoded Credentials, Insecure Deserialization).\n"
        "Provide JSON output with keys:\n"
        "- vulnerability_detected: True/False\n"
        "- cwe_id: e.g. CWE-89\n"
        "- vulnerability_type: Name of vulnerability\n"
        "- line_number_or_function: Where the issue lies\n"
        "- risk_explanation: Clear explanation of potential exploit\n"
        "- secure_fix_code: Corrected code snippet\n\n"
        "Source Code:\n{code}"
    ),
    "phishing_email_detector": (
        "You are a Phishing & Email Threat Intelligence Specialist. Analyze this email header/content.\n"
        "Provide JSON output with keys:\n"
        "- is_phishing: True/False\n"
        "- confidence_score: 0.0 to 1.0\n"
        "- indicators: List of suspicious traits (e.g., domain spoofing, urgency, suspicious links)\n"
        "- recommended_user_warning: Brief notice to show end user\n\n"
        "Email Data:\n{email_content}"
    ),
}
