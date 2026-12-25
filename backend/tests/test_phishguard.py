"""Comprehensive PhishGuard AI evaluation suite covering Phase 13 test scenarios."""

import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

TEST_DB_PATH = Path(__file__).parent / "test_phishguard.db"
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB_PATH}"

from app.database.session import engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client
    engine.dispose()
    if TEST_DB_PATH.exists():
        TEST_DB_PATH.unlink()


def test_01_obvious_phishing_and_history_persistence(client: TestClient):
    res = client.post(
        "/api/v1/analyze-email",
        json={
            "sender_email": "alert@paypa1-verify-support.com",
            "display_name": "PayPal Security",
            "reply_to": "drop@external-attacker.net",
            "subject": "URGENT: Account suspended - Verify immediately",
            "body": '<p>Click <a href="http://198.51.100.10/login">https://www.paypal.com/verify</a> within 24 hours to enter your username and password.</p>',
            "headers": "Authentication-Results: spf=fail dkim=fail dmarc=fail",
            "use_llm": False,
        },
    )
    assert res.status_code == 200
    data = res.json()["data"]
    assert data["classification"] == "PHISHING"
    assert data["risk_score"] >= 65
    assert data["ml_classification"]["available"] is False
    assert data["relationship_graph"]["edge_count"] >= 3
    assert data["explanation"]["mode_used"] == "deterministic_fallback"

    # Verify persisted in /history and /history/{id}
    aid = data["analysis_id"]
    hist = client.get(f"/api/v1/history/{aid}")
    assert hist.status_code == 200
    assert hist.json()["data"]["classification"] == "PHISHING"


def test_02_professional_impersonation(client: TestClient):
    res = client.post(
        "/api/v1/analyze-email",
        json={
            "sender_email": "notifications@rnicrosoft-support.com",
            "display_name": "Microsoft Account Team",
            "subject": "Unusual sign-in activity detected",
            "body": "Please review your account security at https://rnicrosoft-support.com/review.",
            "use_llm": False,
        },
    )
    assert res.status_code == 200
    data = res.json()["data"]
    assert data["classification"] in ("PHISHING", "SUSPICIOUS")
    assert any("lookalike" in s["signal_key"] or "mismatch" in s["signal_key"] for s in data["suspicious_signals"])


def test_03_financial_fraud_attempt(client: TestClient):
    res = client.post(
        "/api/v1/analyze-email",
        json={
            "sender_email": "ceo.office@external-vendor-mail.org",
            "display_name": "CEO <ceo@company.com>",
            "reply_to": "wire-desk@quick-transfer.biz",
            "subject": "Confidential: Urgent Wire Transfer Approval",
            "body": "Please bypass normal approval and execute a wire transfer to the updated bank account today. Keep this strictly private.",
            "use_llm": False,
        },
    )
    assert res.status_code == 200
    data = res.json()["data"]
    assert data["classification"] == "PHISHING"
    assert data["semantic_analysis"]["intent"] in ("financial_transaction", "payment_approval")


def test_04_credential_collection_attempt(client: TestClient):
    res = client.post(
        "/api/v1/analyze-email",
        json={
            "sender_email": "helpdesk@bit.ly",
            "display_name": "IT Helpdesk",
            "subject": "Password Reset Required",
            "body": "Your password expired. Sign in at https://bit.ly/3xFakeReset to confirm your credentials.",
            "use_llm": False,
        },
    )
    assert res.status_code == 200
    data = res.json()["data"]
    assert data["classification"] in ("PHISHING", "SUSPICIOUS")


def test_05_legitimate_business_email(client: TestClient):
    res = client.post(
        "/api/v1/analyze-email",
        json={
            "sender_email": "billing@acme-cloud.example",
            "display_name": "Acme Cloud Billing",
            "reply_to": "billing@acme-cloud.example",
            "subject": "Monthly Invoice #1042",
            "body": "Your monthly invoice is available at https://acme-cloud.example/invoices/1042.",
            "headers": "Authentication-Results: spf=pass dkim=pass dmarc=pass",
            "use_llm": False,
        },
    )
    assert res.status_code == 200
    data = res.json()["data"]
    assert data["classification"] == "LIKELY_LEGITIMATE"
    assert data["risk_score"] < 30


def test_06_legitimate_urgent_communication(client: TestClient):
    res = client.post(
        "/api/v1/analyze-email",
        json={
            "sender_email": "ops@acme-cloud.example",
            "display_name": "Acme Operations",
            "reply_to": "ops@acme-cloud.example",
            "subject": "Urgent: Scheduled Maintenance Window Tonight",
            "body": "Action required: our database cluster will undergo urgent maintenance tonight at 23:00 UTC. Check status at https://acme-cloud.example/status.",
            "headers": "Authentication-Results: spf=pass dkim=pass dmarc=pass",
            "use_llm": False,
        },
    )
    assert res.status_code == 200
    data = res.json()["data"]
    # Urgent language alone without spoofing/malicious links should not be PHISHING
    assert data["classification"] in ("LIKELY_LEGITIMATE", "SUSPICIOUS")
    assert data["classification"] != "PHISHING"


def test_07_missing_sender_and_inconclusive(client: TestClient):
    res = client.post(
        "/api/v1/analyze-email",
        json={
            "sender_email": "",
            "subject": "Follow up",
            "body": "Please call me back regarding Tuesday.",
            "use_llm": False,
        },
    )
    assert res.status_code == 200
    data = res.json()["data"]
    assert data["classification"] == "INCONCLUSIVE"


def test_08_conflicting_auth_and_link_mismatch(client: TestClient):
    res = client.post(
        "/api/v1/analyze-email",
        json={
            "sender_email": "support@trusted-partner.example",
            "display_name": "Trusted Partner",
            "subject": "Shared Document",
            "body": 'Open <a href="http://192.0.2.55/doc">https://trusted-partner.example/doc</a>.',
            "headers": "Authentication-Results: spf=pass dkim=pass dmarc=pass",
            "use_llm": False,
        },
    )
    assert res.status_code == 200
    data = res.json()["data"]
    assert len(data["conflicting_evidence"]) >= 1


def test_09_email_without_urls(client: TestClient):
    res = client.post(
        "/api/v1/analyze-email",
        json={
            "sender_email": "alice@northstar.example",
            "display_name": "Alice",
            "subject": "Meeting Notes",
            "body": "Thanks for joining today's sync. Let's catch up next Monday.",
            "use_llm": False,
        },
    )
    assert res.status_code == 200
    data = res.json()["data"]
    assert data["url_analysis"]["total_urls"] == 0
    assert data["classification"] == "LIKELY_LEGITIMATE"


def test_10_malformed_inputs_and_eml_validation(client: TestClient):
    empty_res = client.post("/api/v1/analyze-email", json={"sender_email": "", "subject": "", "body": ""})
    assert empty_res.status_code == 422

    bad_file = client.post(
        "/api/v1/analyze-eml",
        files={"file": ("malware.exe", b"MZ...", "application/octet-stream")},
    )
    assert bad_file.status_code == 400

    valid_eml = (
        b"From: Billing <billing@acme.example>\r\n"
        b"Subject: Receipt\r\n"
        b"\r\n"
        b"Thank you for your payment.\r\n"
    )
    eml_res = client.post(
        "/api/v1/analyze-eml",
        files={"file": ("sample.eml", valid_eml, "message/rfc822")},
        data={"use_llm": "false"},
    )
    assert eml_res.status_code == 200
    assert eml_res.json()["data"]["parsed_email"]["sender_email"] == "billing@acme.example"

    stats_res = client.get("/api/v1/statistics")
    assert stats_res.status_code == 200
    assert stats_res.json()["data"]["total_analyses"] >= 9
