"""Isolated tests for unified /api/extension/* Website, Gmail, and Outlook workflows."""

import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

TEST_DB_PATH = Path(__file__).parent / "test_unified_extension.db"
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


def test_website_gmail_outlook_and_cross_platform_correlation(client: TestClient):
    auth = client.post("/api/v1/auth/token", json={"email": "employee.a@meridian.local"})
    assert auth.status_code == 200
    token = auth.json()["data"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # A. Website Analyse -> GET /api/extension/analysis/{id} -> Report
    web_ana = client.post(
        "/api/extension/analyse/website",
        headers=headers,
        json={
            "url": "https://login.verify.account.rnicrosoft-fixture.test/auth",
            "page_title": "Microsoft Sign In",
            "source": "browser_extension",
            "use_llm": False,
        },
    )
    assert web_ana.status_code == 200
    w_data = web_ana.json()["data"]
    assert w_data["report_type"] == "WEBSITE"
    assert w_data["classification"] in ("PHISHING", "SUSPICIOUS")
    assert w_data["final_recommendation"] in ("Avoid this website.", "Use caution and verify the website.")

    fetched_web = client.get(f"/api/extension/analysis/{w_data['analysis_id']}")
    assert fetched_web.status_code == 200
    assert fetched_web.json()["data"]["analyzed_url"] == "https://login.verify.account.rnicrosoft-fixture.test/auth"

    web_rep = client.post(
        "/api/extension/report/website",
        headers=headers,
        json={
            "url": "https://login.verify.account.rnicrosoft-fixture.test/auth",
            "page_title": "Microsoft Sign In",
            "source": "browser_extension",
            "analysis_id": w_data["analysis_id"],
            "use_llm": False,
        },
    )
    assert web_rep.status_code == 201
    assert web_rep.json()["data"]["report_type"] == "WEBSITE"

    # B. Gmail Email Analyse -> Report (sharing the same suspicious domain -> Campaign!)
    gmail_ana = client.post(
        "/api/extension/analyse/email",
        headers=headers,
        json={
            "sender_email": "security@unrelated-mailer.test",
            "display_name": "Microsoft Security",
            "subject": "Verify your account",
            "body": "Please sign in to verify your account.",
            "extracted_links": [
                {
                    "href": "https://login.verify.account.rnicrosoft-fixture.test/auth",
                    "display_text": "https://account.microsoft.com/verify",
                }
            ],
            "source": "gmail",
            "use_llm": False,
        },
    )
    assert gmail_ana.status_code == 200
    g_data = gmail_ana.json()["data"]
    assert g_data["report_type"] == "EMAIL"
    assert g_data["source"] == "gmail"

    gmail_rep = client.post(
        "/api/extension/report/email",
        headers=headers,
        json={
            "sender_email": "security@unrelated-mailer.test",
            "display_name": "Microsoft Security",
            "subject": "Verify your account",
            "body": "Please sign in to verify your account.",
            "extracted_links": [
                {
                    "href": "https://login.verify.account.rnicrosoft-fixture.test/auth",
                    "display_text": "https://account.microsoft.com/verify",
                }
            ],
            "source": "gmail",
            "analysis_id": g_data["analysis_id"],
            "use_llm": False,
        },
    )
    assert gmail_rep.status_code == 201
    # Cross-platform campaign correlation between Website report and Gmail report
    assert gmail_rep.json()["data"]["campaign_correlation"]["campaign_detected"] is True

    # C. Outlook Email Analyse & Report
    outlook_rep = client.post(
        "/api/extension/report/email",
        headers=headers,
        json={
            "sender_email": "billing@acme-cloud.example",
            "display_name": "Acme Billing",
            "subject": "Receipt #201",
            "body": "Your receipt is attached.",
            "source": "outlook",
            "use_llm": False,
        },
    )
    assert outlook_rep.status_code == 201
    assert outlook_rep.json()["data"]["source_channel"] == "outlook"

    # E. Failure cases
    assert client.post("/api/extension/analyse/website", json={"url": "chrome://settings"}).status_code == 422
    assert client.post("/api/extension/analyse/email", json={"sender_email": "", "subject": "", "body": ""}).status_code == 422
    assert client.get("/api/extension/analysis/nonexistent-id").status_code == 404
    assert client.post(
        "/api/extension/report/website",
        headers={"Authorization": "Bearer bad:token:sig"},
        json={"url": "https://example.com"},
    ).status_code == 401


def test_website_dom_signals_ssrf_protection_and_email_attachments(client: TestClient):
    # 1. Website DOM signals: password field on HTTP + external form action -> PHISHING/SUSPICIOUS
    dom_res = client.post(
        "/api/extension/analyse/website",
        json={
            "url": "http://login-portal.test/signin",
            "page_title": "Sign In",
            "source": "browser_extension",
            "use_llm": False,
            "dom_signals": {
                "page_title": "Sign In",
                "meta_description": "Verify credentials",
                "has_password_field": True,
                "form_actions": ["https://external-collector.test/submit"],
                "external_links": ["https://external-collector.test/help"],
                "visible_text_excerpt": "Enter your username and password immediately.",
                "login_indicators": ["password_input_present", "login_keywords_visible"],
            },
        },
    )
    assert dom_res.status_code == 200
    d_data = dom_res.json()["data"]
    sig_keys = {s["signal_key"] for s in d_data["suspicious_signals"]}
    assert "password_form_on_http" in sig_keys
    assert "external_form_action" in sig_keys
    # SSRF protection must skip .test / private hostnames cleanly
    assert d_data["infrastructure"]["performed"] is False

    # 2. SSRF protection blocks 127.0.0.1 / 169.254.169.254
    from app.services.infra_enrichment import enrich_domain_infrastructure

    ssrf_local = enrich_domain_infrastructure("http://127.0.0.1:8000/admin", "127.0.0.1")
    assert ssrf_local["performed"] is False
    ssrf_meta = enrich_domain_infrastructure("http://169.254.169.254/latest/meta-data/", "169.254.169.254")
    assert ssrf_meta["performed"] is False

    # 3. Email dangerous attachment extension via extension
    att_res = client.post(
        "/api/extension/analyse/email",
        json={
            "sender_email": "docs@vendor-fixture.test",
            "subject": "Invoice attached",
            "body": "Please open the attached invoice.",
            "attachments_metadata": [{"filename": "invoice_2026.exe", "content_type": "unknown", "size_bytes": 0}],
            "source": "gmail",
            "use_llm": False,
        },
    )
    assert att_res.status_code == 200
    assert any(s["signal_key"] == "suspicious_attachment_extension" for s in att_res.json()["data"]["suspicious_signals"])
