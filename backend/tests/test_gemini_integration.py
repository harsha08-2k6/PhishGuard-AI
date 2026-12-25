"""Optional live Gemini API integration test (skipped when credentials are absent)."""

import os
import sys
from pathlib import Path

import pytest
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# Load backend/.env or root .env if present
load_dotenv(PROJECT_ROOT / ".env")
load_dotenv(BACKEND_DIR / ".env")

from ai_modules.llm.client import LLMClient, LLMConfig  # noqa: E402

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "").strip()


@pytest.mark.skipif(
    not GEMINI_API_KEY or not GEMINI_MODEL,
    reason="GEMINI_API_KEY and GEMINI_MODEL must be set in backend/.env to run live Gemini test.",
)
def test_live_gemini_text_and_json_generation():
    client = LLMClient(
        LLMConfig(
            provider="gemini",
            api_key=GEMINI_API_KEY,
            model=GEMINI_MODEL,
            temperature=0.1,
            timeout_seconds=30,
        )
    )
    res = client.generate("Reply with one short sentence confirming connectivity.")
    assert res.provider == "gemini"
    assert res.used_fallback is False
    assert len(res.text.strip()) > 0

    json_res = client.generate_json('Return JSON with key "status" set to "ok".')
    assert json_res["provider"] == "gemini"
    assert json_res["used_fallback"] is False
    assert isinstance(json_res["data"], dict)
