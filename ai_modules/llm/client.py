"""Provider-independent LLM client with Gemini, OpenAI-compatible, and mock providers."""

from dataclasses import dataclass, field
import json
import logging
import os
import time
from typing import Any, Dict, Optional

import httpx

from ai_modules.llm.response_parser import parse_structured_response

logger = logging.getLogger(__name__)


@dataclass
class LLMConfig:
    """Configuration for an LLM provider."""

    provider: str = "mock"  # mock | gemini | openai | openai_compatible
    api_key: str = ""
    model: str = "mock-llm-v1"
    base_url: str = ""
    temperature: float = 0.2
    timeout_seconds: int = 30
    max_tokens: int = 1024
    max_retries: int = 2

    @classmethod
    def from_env(cls) -> "LLMConfig":
        """Build LLMConfig from environment variables without hardcoding credentials."""
        provider = os.getenv("LLM_PROVIDER", "mock").strip().lower()
        if provider == "gemini":
            api_key = os.getenv("GEMINI_API_KEY", "") or os.getenv("LLM_API_KEY", "")
            model = os.getenv("GEMINI_MODEL", "") or os.getenv("LLM_MODEL", "")
        else:
            api_key = os.getenv("LLM_API_KEY", "")
            model = os.getenv("LLM_MODEL", "mock-llm-v1")

        return cls(
            provider=provider,
            api_key=api_key,
            model=model,
            base_url=os.getenv("LLM_BASE_URL", ""),
            temperature=float(os.getenv("LLM_TEMPERATURE", "0.2")),
            timeout_seconds=int(os.getenv("LLM_TIMEOUT_SECONDS", "30")),
        )


@dataclass
class LLMResponse:
    """Standardized response returned by any LLM provider."""

    text: str
    provider: str
    model: str
    used_fallback: bool = False
    raw: Dict[str, Any] = field(default_factory=dict)
    error: Optional[str] = None


class MockLLMProvider:
    """Deterministic local mock provider for testing without API keys."""

    def generate(
        self,
        prompt: str,
        system_prompt: str = "",
        temperature: float = 0.2,
        json_mode: bool = False,
    ) -> LLMResponse:
        if json_mode:
            payload = {
                "summary": f"Mock structured response for: {prompt[:80]}",
                "confidence_note": "Mock output for local development only.",
                "items": ["step_1", "step_2"],
            }
            text = json.dumps(payload, indent=2)
        else:
            if "Evidence:" in prompt:
                evidence_part = prompt.split("Evidence:", 1)[1].split("Question:", 1)[0].strip()
                preview = evidence_part.replace("\n", " ")[:280]
                text = f"[Mock LLM | temp={temperature}] Based on evidence: {preview}"
            else:
                preview = prompt.strip().replace("\n", " ")[:160]
                text = (
                    f"[Mock LLM | temp={temperature}] Processed prompt: '{preview}'. "
                    "Configure LLM_PROVIDER and API credentials in .env to use a live model."
                )
        return LLMResponse(
            text=text,
            provider="mock",
            model="mock-llm-v1",
            used_fallback=False,
        )


class GeminiProvider:
    """Native Google Gemini provider using the official google-genai SDK."""

    def __init__(self, config: LLMConfig):
        if not config.api_key:
            raise ValueError("GEMINI_API_KEY is required for GeminiProvider.")
        if not config.model:
            raise ValueError("GEMINI_MODEL is required for GeminiProvider.")
        self.config = config

    def generate(
        self,
        prompt: str,
        system_prompt: str = "",
        temperature: float = 0.2,
        json_mode: bool = False,
    ) -> LLMResponse:
        from google import genai
        from google.genai import types

        timeout_ms = max(int(self.config.timeout_seconds * 1000), 1000)
        client = genai.Client(
            api_key=self.config.api_key,
            http_options=types.HttpOptions(timeout=timeout_ms),
        )

        gen_config = types.GenerateContentConfig(
            temperature=temperature,
            max_output_tokens=self.config.max_tokens,
            system_instruction=system_prompt if system_prompt else None,
            response_mime_type="application/json" if json_mode else None,
        )

        last_exc: Optional[Exception] = None
        attempts = max(self.config.max_retries, 0) + 1

        for attempt in range(1, attempts + 1):
            try:
                response = client.models.generate_content(
                    model=self.config.model,
                    contents=prompt,
                    config=gen_config,
                )
                text = getattr(response, "text", None) or ""
                if not text and getattr(response, "candidates", None):
                    parts = response.candidates[0].content.parts
                    text = "".join(getattr(p, "text", "") for p in parts)

                return LLMResponse(
                    text=text,
                    provider="gemini",
                    model=self.config.model,
                    used_fallback=False,
                )
            except Exception as exc:
                last_exc = exc
                if attempt < attempts and self._is_retryable(exc):
                    backoff = 0.5 * (2 ** (attempt - 1))
                    logger.warning(
                        "Gemini attempt %d/%d failed (%s); retrying in %.1fs...",
                        attempt,
                        attempts,
                        exc,
                        backoff,
                    )
                    time.sleep(backoff)
                    continue
                raise

        raise RuntimeError(f"Gemini generation failed: {last_exc}")

    @staticmethod
    def _is_retryable(exc: Exception) -> bool:
        msg = str(exc).lower()
        return any(
            token in msg
            for token in ("429", "503", "504", "timeout", "unavailable", "rate", "resource_exhausted")
        )


class OpenAICompatibleProvider:
    """Calls any OpenAI-compatible /chat/completions endpoint via HTTP."""

    def __init__(self, config: LLMConfig):
        self.config = config
        self.base_url = (config.base_url or "https://api.openai.com/v1").rstrip("/")

    def generate(
        self,
        prompt: str,
        system_prompt: str = "",
        temperature: float = 0.2,
        json_mode: bool = False,
    ) -> LLMResponse:
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        payload: Dict[str, Any] = {
            "model": self.config.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": self.config.max_tokens,
        }
        if json_mode:
            payload["response_format"] = {"type": "json_object"}

        headers = {
            "Authorization": f"Bearer {self.config.api_key}",
            "Content-Type": "application/json",
        }

        with httpx.Client(timeout=self.config.timeout_seconds) as client:
            resp = client.post(f"{self.base_url}/chat/completions", json=payload, headers=headers)
            resp.raise_for_status()
            data = resp.json()

        content = data["choices"][0]["message"]["content"]
        return LLMResponse(
            text=content,
            provider=self.config.provider,
            model=self.config.model,
            used_fallback=False,
            raw=data,
        )


class LLMClient:
    """Unified interface for generating text and structured JSON from LLMs."""

    def __init__(self, config: Optional[LLMConfig] = None):
        self.config = config or LLMConfig()
        self._mock = MockLLMProvider()

    def generate(
        self,
        prompt: str,
        system_prompt: str = "",
        temperature: Optional[float] = None,
        json_mode: bool = False,
    ) -> LLMResponse:
        """Generate a response, falling back safely to MockLLMProvider on missing credentials or error."""
        temp = self.config.temperature if temperature is None else temperature
        provider_name = (self.config.provider or "mock").lower()

        if provider_name == "mock" or not self.config.api_key:
            if provider_name != "mock" and not self.config.api_key:
                logger.info("No API key configured for '%s'; using MockLLMProvider.", provider_name)
            fallback = self._mock.generate(prompt, system_prompt, temp, json_mode=json_mode)
            if provider_name != "mock":
                fallback.used_fallback = True
                fallback.error = f"Missing API key for provider '{provider_name}'."
            return fallback

        try:
            if provider_name == "gemini":
                provider = GeminiProvider(self.config)
            else:
                provider = OpenAICompatibleProvider(self.config)
            return provider.generate(prompt, system_prompt, temp, json_mode=json_mode)
        except httpx.TimeoutException as exc:
            logger.warning("LLM request timed out (%ss): %s", self.config.timeout_seconds, exc)
            fallback = self._mock.generate(prompt, system_prompt, temp, json_mode=json_mode)
            fallback.used_fallback = True
            fallback.error = f"Timeout after {self.config.timeout_seconds}s"
            return fallback
        except Exception as exc:
            logger.warning("LLM request failed, using mock fallback: %s", exc)
            fallback = self._mock.generate(prompt, system_prompt, temp, json_mode=json_mode)
            fallback.used_fallback = True
            fallback.error = str(exc)
            return fallback

    def generate_json(
        self,
        prompt: str,
        system_prompt: str = "",
        temperature: Optional[float] = None,
    ) -> Dict[str, Any]:
        """Generate and parse a structured JSON object."""
        response = self.generate(
            prompt=prompt,
            system_prompt=system_prompt,
            temperature=temperature,
            json_mode=True,
        )
        parsed = parse_structured_response(response.text)
        return {
            "data": parsed,
            "provider": response.provider,
            "used_fallback": response.used_fallback,
            "error": response.error,
        }
