"""Isolated tests for Chrome extension authentication, URL analysis, reporting, and cross-channel correlation."""

import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

TEST_DB_PATH = Path(__file__).parent / "test_extension_api.db"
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


def test_extension_auth_and_url_analysis(client: TestClient):
    # 1. Unknown user rejected
    bad_auth = client.post("/api/v1/auth/token", json={"email": "nobody@unknown.test"})
    assert bad_auth.status_code == 401

    # 2. Valid employee token issued
    auth = client.post("/api/v1/auth/token", json={"email": "employee.a@meridian.local"})
    assert auth.status_code == 200
    token = auth.json()["data"]["access_token"]
    user_name = auth.json()["data"]["user"]["name"]

    # 3. Invalid URL scheme rejected
    bad_url = client.post("/api/v1/analyze-url", json={"url": "chrome://extensions", "use_llm": False})
    assert bad_url.status_code == 422

    before_count = len(client.get("/api/v1/reports").json()["data"])
    ext_before = len(client.get("/api/v1/reports?source_channel=browser_extension").json()["data"])

    # 4. Safe URL analysis (does not create DB report)
    safe = client.post(
        "/api/v1/analyze-url",
        json={"url": "https://acme-cloud.example/docs", "page_title": "Acme Docs", "use_llm": False},
    )
    assert safe.status_code == 200
    assert safe.json()["data"]["classification"] == "LIKELY_LEGITIMATE"

    # 5. Controlled phishing simulation URL analysis
    phish = client.post(
        "/api/v1/analyze-url",
        json={
            "url": "http://198.51.100.42/paypa1/login?session=%20test",
            "page_title": "PayPal Security",
            "use_llm": False,
        },
    )
    assert phish.status_code == 200
    assert phish.json()["data"]["classification"] in ("PHISHING", "SUSPICIOUS")
    assert phish.json()["data"]["risk_score"] >= 30

    # Confirm /analyze-url did NOT create any report rows
    assert len(client.get("/api/v1/reports").json()["data"]) == before_count

    # 6. Invalid Bearer token rejected on /reports/url
    unauth = client.post(
        "/api/v1/reports/url",
        headers={"Authorization": "Bearer invalid:token:sig"},
        json={"url": "https://phish-ext-fixture.test/login", "use_llm": False},
    )
    assert unauth.status_code == 401

    # 7. Valid authenticated report from browser extension
    rep1 = client.post(
        "/api/v1/reports/url",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "url": "https://login.verify.account.paypa1-fixture.test/signin",
            "page_title": "Verify Account",
            "source_channel": "browser_extension",
            "use_llm": False,
        },
    )
    assert rep1.status_code == 201
    r1_data = rep1.json()["data"]
    assert r1_data["source_channel"] == "browser_extension"
    assert r1_data["duplicate_prevented"] is False

    # 8. Duplicate submission within 5 minutes is prevented
    rep_dup = client.post(
        "/api/v1/reports/url",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "url": "https://login.verify.account.paypa1-fixture.test/signin",
            "page_title": "Verify Account",
            "source_channel": "browser_extension",
            "use_llm": False,
        },
    )
    assert rep_dup.status_code == 201
    assert rep_dup.json()["data"]["duplicate_prevented"] is True
    assert rep_dup.json()["data"]["report_id"] == r1_data["report_id"]

    # 9. Cross-channel campaign correlation: email report sharing the same suspicious domain
    email_rep = client.post(
        "/api/v1/reports",
        json={
            "sender_email": "alert@unrelated-sender.test",
            "subject": "Account Verification",
            "body": "Verify your account at https://login.verify.account.paypa1-fixture.test/account",
            "headers": "Authentication-Results: spf=fail dmarc=fail",
            "use_llm": False,
        },
    )
    assert email_rep.status_code == 201
    assert email_rep.json()["data"]["campaign_correlation"]["campaign_detected"] is True
    assert "login.verify.account.paypa1-fixture.test" in email_rep.json()["data"]["campaign_correlation"]["shared_indicators"]

    # 10. Verify dashboard summary & channel filter
    ext_list = client.get("/api/v1/reports?source_channel=browser_extension").json()["data"]
    assert len(ext_list) == ext_before + 1
    assert ext_list[0]["reporter_name"] == user_name

    summary = client.get("/api/v1/dashboard/summary").json()["data"]
    assert summary["browser_extension_reports"] == ext_before + 1
    assert summary["active_campaigns"] >= 1
