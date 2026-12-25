"""
Isolated test suite (test-only fixtures & mocked external HTTP responses).
Uses an isolated temporary SQLite database; never inserts test data into production DB.
"""

import os
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

TEST_DB_PATH = Path(__file__).parent / "test_isolated_platform.db"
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


@pytest.fixture()
def isolated_eml_fixture() -> bytes:
    """Test-only multipart .eml fixture with headers, HTML link, and attachment metadata."""
    return (
        b"From: Finance Desk <billing@fixture-vendor-pay.test>\r\n"
        b"To: analyst@org.test\r\n"
        b"Cc: audit@org.test\r\n"
        b"Reply-To: collect@fixture-external.test\r\n"
        b"Date: Mon, 14 Dec 2026 10:00:00 +0000\r\n"
        b"Message-ID: <fixture-123@fixture-vendor-pay.test>\r\n"
        b"Received: from mail.fixture-vendor-pay.test by mx.org.test; Mon, 14 Dec 2026 10:00:01 +0000\r\n"
        b"Authentication-Results: spf=fail dkim=none dmarc=fail\r\n"
        b"Subject: Fixture Invoice Verification\r\n"
        b"MIME-Version: 1.0\r\n"
        b"Content-Type: multipart/mixed; boundary=\"BOUNDARY\"\r\n"
        b"\r\n"
        b"--BOUNDARY\r\n"
        b"Content-Type: text/html; charset=\"utf-8\"\r\n"
        b"\r\n"
        b"<p>Review at <a href=\"https://evil-fixture.test/login\">https://org.test/portal</a>.</p>\r\n"
        b"--BOUNDARY\r\n"
        b"Content-Type: application/pdf; name=\"invoice.pdf\"\r\n"
        b"Content-Disposition: attachment; filename=\"invoice.pdf\"\r\n"
        b"\r\n"
        b"%PDF-1.4\r\n"
        b"--BOUNDARY--\r\n"
    )


def test_eml_upload_metadata_and_unavailable_intel(client: TestClient, isolated_eml_fixture: bytes):
    sources = client.get("/api/v1/intelligence/sources").json()["data"]
    assert len(sources) == 3
    assert {s["provider_name"] for s in sources} == {"openphish", "phishtank", "urlhaus"}

    up = client.post(
        "/api/v1/reports/upload",
        files={"file": ("test_case.eml", isolated_eml_fixture, "message/rfc822")},
        data={"use_llm": "false"},
    )
    assert up.status_code == 201
    data = up.json()["data"]
    parsed = data["parsed_email"]
    assert parsed["to_addresses"] == ["analyst@org.test"]
    assert parsed["cc_addresses"] == ["audit@org.test"]
    assert parsed["message_id"] == "<fixture-123@fixture-vendor-pay.test>"
    assert parsed["received_hops_count"] == 1
    assert len(parsed["attachments_metadata"]) == 1
    assert parsed["attachments_metadata"][0]["filename"] == "invoice.pdf"
    assert len(data["threat_intelligence"]["unavailable_sources"]) == 3


def test_mocked_openphish_feed_refresh_and_matching(client: TestClient):
    mock_resp = MagicMock()
    mock_resp.text = "https://phish-fixture-portal.test/signin\nhttp://another-bad.test/pay\n"
    mock_resp.raise_for_status.return_value = None

    mock_http = MagicMock()
    mock_http.__enter__.return_value = mock_http
    mock_http.get.return_value = mock_resp

    with patch("app.services.threat_intel_service.httpx.Client", return_value=mock_http):
        ref = client.post("/api/v1/intelligence/sources/openphish/refresh")
        assert ref.status_code == 200
        assert ref.json()["data"]["refreshed"] is True
        assert ref.json()["data"]["indicator_count"] >= 2

    # Submit a report referencing the OpenPhish URL
    rep = client.post(
        "/api/v1/reports",
        json={
            "sender_email": "notice@phish-fixture-portal.test",
            "subject": "Verify login",
            "body": "Sign in at https://phish-fixture-portal.test/signin",
            "use_llm": False,
        },
    )
    assert rep.status_code == 201
    data = rep.json()["data"]
    matches = data["threat_intelligence"]["phishing_matches"]
    assert any(m["provider"] == "openphish" for m in matches)


def test_urlhaus_malware_match_does_not_alone_label_phishing(client: TestClient):
    with patch("app.services.threat_intel_service._lookup_urlhaus") as mock_uh, patch(
        "app.core.config.Settings.URLHAUS_AUTH_KEY", new="test-urlhaus-key", create=True
    ):
        mock_uh.return_value = {"query_status": "ok", "threat": "malware_download", "urlhaus_reference": "https://urlhaus.abuse.ch/url/1/"}
        # Temporarily set URLHAUS_AUTH_KEY on settings instance via dependency override or patch
        from app.core.config import get_settings

        settings = get_settings()
        orig = settings.URLHAUS_AUTH_KEY
        settings.URLHAUS_AUTH_KEY = "test-urlhaus-key"
        try:
            rep = client.post(
                "/api/v1/reports",
                json={
                    "sender_email": "files@clean-sender.test",
                    "subject": "Shared archive",
                    "body": "Download file at https://clean-sender.test/archive.zip",
                    "use_llm": False,
                },
            )
            assert rep.status_code == 201
            data = rep.json()["data"]
            assert len(data["threat_intelligence"]["malware_matches"]) == 1
            # URLhaus alone must NOT classify as PHISHING
            assert data["classification"] != "PHISHING"
        finally:
            settings.URLHAUS_AUTH_KEY = orig


def test_campaign_correlation_and_admin_audit_logs(client: TestClient):
    # Two suspicious reports sharing a non-common suspicious URL domain -> campaign created
    r1 = client.post(
        "/api/v1/reports",
        json={
            "sender_email": "billing@vendor-alert-1.test",
            "reply_to": "pay@shared-campaign-fixture.test",
            "subject": "Invoice approval",
            "body": '<a href="https://shared-campaign-fixture.test/inv">https://unique-corp-portal.test/inv</a>',
            "headers": "Authentication-Results: spf=fail dmarc=fail",
            "use_llm": False,
        },
    ).json()["data"]
    assert r1["campaign_correlation"]["campaign_detected"] is False

    r2 = client.post(
        "/api/v1/reports",
        json={
            "sender_email": "it@vendor-alert-2.test",
            "reply_to": "support@shared-campaign-fixture.test",
            "subject": "Password reset",
            "body": '<a href="https://shared-campaign-fixture.test/pwd">https://unique-corp-portal.test/pwd</a>',
            "headers": "Authentication-Results: spf=fail dmarc=fail",
            "use_llm": False,
        },
    ).json()["data"]
    assert r2["campaign_correlation"]["campaign_detected"] is True
    cid = r2["campaign_correlation"]["campaign_id"]

    # Admin updates campaign status and audit log records it
    upd = client.patch(f"/api/v1/campaigns/{cid}/status", json={"status": "CONFIRMED"})
    assert upd.status_code == 200
    assert upd.json()["data"]["status"] == "CONFIRMED"

    audits = client.get("/api/v1/audit-logs").json()["data"]
    assert any(a["action"] == "UPDATE_CAMPAIGN_STATUS" and a["target_id"] == cid for a in audits)

    # Empty dashboard/trends/analysis endpoint check
    ana = client.get(f"/api/v1/reports/{r2['report_id']}/analysis")
    assert ana.status_code == 200
