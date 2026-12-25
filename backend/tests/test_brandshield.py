"""Isolated backend tests for BrandShield Intelligence API (/api/v1/brandshield)."""

import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

TEST_DB_PATH = Path(__file__).parent / "test_isolated_brandshield.db"
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB_PATH}"

from app.database.session import engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(scope="module")
def client():
    if TEST_DB_PATH.exists():
        TEST_DB_PATH.unlink()
    with TestClient(app) as test_client:
        yield test_client
    engine.dispose()
    if TEST_DB_PATH.exists():
        TEST_DB_PATH.unlink()


def test_brandshield_empty_state(client):
    res = client.get("/api/v1/brandshield")
    assert res.status_code == 200
    data = res.json()["data"]
    assert data["summary"]["submissions_inspected"] == 0
    assert data["summary"]["brand_lookalike_signals"] == 0
    assert data["summary"]["high_severity_impersonations"] == 0
    assert data["summary"]["punycode_unicode_hits"] == 0
    assert data["records"] == []
    assert data["inspected_submissions"] == []


def test_brandshield_legitimate_microsoft_and_google_not_flagged(client):
    res1 = client.post(
        "/api/v1/reports",
        json={
            "sender_email": "notifications@microsoft.com",
            "display_name": "Microsoft",
            "subject": "Monthly security digest",
            "body": "Visit https://microsoft.com/security for details.",
            "use_llm": False,
        },
    )
    assert res1.status_code == 201

    res2 = client.post(
        "/api/v1/reports",
        json={
            "sender_email": "no-reply@google.com",
            "display_name": "Google",
            "subject": "Account update",
            "body": "Review settings at https://google.com/account.",
            "use_llm": False,
        },
    )
    assert res2.status_code == 201

    bs = client.get("/api/v1/brandshield").json()["data"]
    assert bs["summary"]["submissions_inspected"] == 2
    assert bs["summary"]["brand_lookalike_signals"] == 0
    assert len(bs["inspected_submissions"]) == 2


def test_brandshield_detects_lookalike_punycode_and_multi_source(client):
    # 1. Lookalike domain + display-name impersonation via web portal
    r_look = client.post(
        "/api/v1/reports",
        json={
            "sender_email": "security@micros0ft-verify.com",
            "display_name": "Microsoft Security",
            "subject": "Urgent Microsoft account verification",
            "body": "Verify now at https://micros0ft.com/login",
            "use_llm": False,
        },
    )
    assert r_look.status_code == 201

    # 2. Punycode domain via extension website analysis preview
    r_puny = client.post(
        "/api/extension/analyse/website",
        json={
            "url": "https://xn--pple-43d.com/signin",
            "page_title": "Sign In",
            "source": "browser_extension",
            "use_llm": False,
        },
    )
    assert r_puny.status_code == 200

    bs = client.get("/api/v1/brandshield").json()["data"]
    assert bs["summary"]["submissions_inspected"] == 4
    assert bs["summary"]["brand_lookalike_signals"] >= 2
    assert bs["summary"]["high_severity_impersonations"] >= 1
    assert bs["summary"]["punycode_unicode_hits"] >= 1

    # Verify filter params work
    puny_only = client.get("/api/v1/brandshield", params={"search": "xn--"}).json()["data"]
    assert len(puny_only["records"]) >= 1
    assert any("xn--" in r["detected_domain"] for r in puny_only["records"])


def test_active_shield_background_scan_and_soc_telemetry(client):
    # 1. Normal website scan via Active Shield
    normal = client.post(
        "/api/extension/analyse/website",
        json={
            "url": "https://example.org/docs",
            "page_title": "Example Docs",
            "source": "active_shield",
            "use_llm": False,
        },
    )
    assert normal.status_code == 200
    assert normal.json()["data"]["active_shield_classification"] == "No known threat detected"

    # 2. Suspicious lookalike website scan via Active Shield
    look = client.post(
        "/api/extension/analyse/website",
        json={
            "url": "https://paypa1-secure-login.com/verify",
            "page_title": "PayPal Verification",
            "source": "active_shield",
            "use_llm": False,
        },
    )
    assert look.status_code == 200
    look_data = look.json()["data"]
    assert look_data["brandshield"] is not None
    assert "paypal" in look_data["brandshield"]["suspected_brand"].lower()

    # 3. Verify SOC Active Shield telemetry endpoint reflects real DB records
    telemetry = client.get("/api/v1/active-shield").json()["data"]
    assert telemetry["summary"]["background_scans"] >= 2
    assert telemetry["summary"]["brand_impersonations"] >= 1
    assert any(s["source"] == "active_shield" for s in telemetry["recent_scans"])
