"""Investigation explanation generator using optional LLM with deterministic fallback."""

import json
from pathlib import Path
import sys
from typing import Any, Dict, List, Optional

from app.services.email_parser import ParsedEmail

PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ai_modules.llm.client import LLMClient, LLMConfig  # noqa: E402

_EXPLANATION_SYSTEM_PROMPT = """You are a senior SOC analyst writing a concise, factual phishing investigation summary.
RULES:
1. Explain ONLY the findings supplied in the JSON context. Never invent security findings.
2. NEVER override the Evidence Correlator's classification or risk_score.
3. Clearly separate confirmed observations, suspicious signals/hypotheses, conflicting evidence, and unavailable information.
4. Recommend safe next actions (never tell the user to open suspicious links or execute attachments).
5. Return ONLY valid JSON:
{
  "summary": "2-3 sentence objective explanation",
  "recommended_actions": ["action 1", "action 2", "action 3"]
}"""


def _deterministic_explanation(
    parsed: ParsedEmail,
    correlation: Dict[str, Any],
    semantic_report: Dict[str, Any],
) -> Dict[str, Any]:
    classification = correlation["classification"]
    risk_score = correlation["risk_score"]
    sig_titles = [s["title"] for s in correlation.get("suspicious_signals", [])]
    unavail_count = len(correlation.get("unavailable_information", []))

    if classification == "PHISHING":
        summary = (
            f"Classified as PHISHING (heuristic score {risk_score}/100). "
            f"Key technical/behavioral signals: {', '.join(sig_titles[:3]) or semantic_report.get('intent')}. "
            f"Note: {unavail_count} information item(s) were unavailable."
        )
        actions = [
            "Do not click any links, reply to the sender, or open attachments.",
            "Report and quarantine the email through your organization's security team.",
            "Verify any claimed request via an independent, known-good phone number or portal.",
        ]
    elif classification == "SUSPICIOUS":
        summary = (
            f"Classified as SUSPICIOUS (heuristic score {risk_score}/100). "
            f"Observed signals ({', '.join(sig_titles[:3]) or semantic_report.get('requested_action')}) require out-of-band verification. "
            f"Note: {unavail_count} information item(s) were unavailable."
        )
        actions = [
            "Verify the sender's request through a separate trusted channel before acting.",
            "Inspect full mail headers (SPF/DKIM/DMARC) if not already provided.",
            "Avoid entering credentials or approving payments via links in this email.",
        ]
    elif classification == "INCONCLUSIVE":
        summary = (
            f"Classified as INCONCLUSIVE (heuristic score {risk_score}/100). "
            "Critical sender or message context is missing or incomplete; cannot reliably assess legitimacy."
        )
        actions = [
            "Obtain the full email headers and complete message body before making a determination.",
            "Confirm the sender's identity out-of-band if the message requests any action.",
        ]
    else:
        summary = (
            f"Classified as LIKELY_LEGITIMATE (heuristic score {risk_score}/100). "
            "No high-severity technical spoofing or URL obfuscation signals were observed, though automated checks cannot guarantee safety."
        )
        actions = [
            "Proceed with normal caution and verify unexpected requests out-of-band.",
            "Check full authentication headers if the email involves sensitive data or payments.",
        ]

    return {
        "summary": summary,
        "recommended_actions": actions,
        "mode_used": "deterministic_fallback",
        "limitation": "Explanation generated deterministically (no live LLM call).",
    }


def generate_explanation(
    parsed: ParsedEmail,
    semantic_report: Dict[str, Any],
    identity_report: Dict[str, Any],
    url_report: Dict[str, Any],
    graph_report: Dict[str, Any],
    correlation: Dict[str, Any],
    use_llm: bool = True,
    llm_client: Optional[LLMClient] = None,
) -> Dict[str, Any]:
    """Generate an investigation summary using optional LLM or deterministic fallback."""
    client = llm_client or LLMClient(LLMConfig.from_env())
    provider_name = (client.config.provider or "mock").lower()

    if not use_llm or provider_name == "mock" or not client.config.api_key:
        return _deterministic_explanation(parsed, correlation, semantic_report)

    context_payload = {
        "sender": parsed.sender_email,
        "reply_to": parsed.reply_to_email,
        "subject": parsed.subject,
        "classification": correlation["classification"],
        "risk_score": correlation["risk_score"],
        "intent": semantic_report.get("intent"),
        "requested_action": semantic_report.get("requested_action"),
        "social_engineering_signals": semantic_report.get("social_engineering_signals"),
        "suspicious_signals": correlation.get("suspicious_signals", []),
        "confirmed_observations": correlation.get("confirmed_observations", []),
        "conflicting_evidence": correlation.get("conflicting_evidence", []),
        "unavailable_information": correlation.get("unavailable_information", []),
        "graph_inconsistencies": graph_report.get("inconsistencies", []),
        "url_count": url_report.get("total_urls", 0),
    }

    res = client.generate_json(
        prompt=f"Investigation Context:\n{json.dumps(context_payload, indent=2)}",
        system_prompt=_EXPLANATION_SYSTEM_PROMPT,
    )
    if res.get("used_fallback") or res.get("provider") == "mock":
        fallback = _deterministic_explanation(parsed, correlation, semantic_report)
        fallback["limitation"] = f"LLM unavailable ({res.get('error', 'fallback')}); used deterministic explanation."
        return fallback

    data = res.get("data", {})
    if not isinstance(data, dict) or data.get("parse_error") or not data.get("summary"):
        fallback = _deterministic_explanation(parsed, correlation, semantic_report)
        fallback["limitation"] = "LLM explanation JSON invalid; used deterministic explanation."
        return fallback

    actions: List[str] = [str(a) for a in data.get("recommended_actions", []) if str(a).strip()][:5]
    if not actions:
        actions = _deterministic_explanation(parsed, correlation, semantic_report)["recommended_actions"]

    return {
        "summary": str(data["summary"]),
        "recommended_actions": actions,
        "mode_used": res.get("provider", "gemini"),
        "limitation": None,
    }
