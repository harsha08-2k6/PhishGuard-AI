"""Demo service demonstrating backend-to-AI-module integration."""

import logging
import sys
from pathlib import Path
from typing import Optional

from app.core.config import Settings
from app.schemas.common import DemoResponseData

logger = logging.getLogger("hackathon_app")

# Ensure project root is importable so backend services can import ai_modules
PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


class DemoService:
    """Handles generic demo requests and optional LLM module calls."""

    # Cybersecurity modes -> (Cyber prompt template, template kwarg)
    _CYBER_MODES = {
        "soc_analysis": ("soc_log_analyzer", "logs"),
        "vuln_audit": ("code_vulnerability_auditor", "code"),
        "phishing_check": ("phishing_email_detector", "email_content"),
    }

    def run_demo(
        self,
        prompt: str,
        mode: str,
        settings: Settings,
        temperature: Optional[float] = None,
    ) -> DemoResponseData:
        if mode == "llm":
            return self._run_llm_demo(prompt, settings, temperature)

        if mode in self._CYBER_MODES:
            return self._run_cyber_demo(prompt, mode, settings, temperature)

        if mode in ("ioc_extract", "security_audit"):
            return self._run_deterministic_security_demo(prompt, mode, settings)

        if mode == "rag_check":
            return DemoResponseData(
                mode="rag_check",
                input_prompt=prompt,
                output=f"RAG pipeline ready (chunk_size={settings.CHUNK_SIZE}, top_k={settings.TOP_K_RETRIEVAL}).",
                provider=settings.LLM_PROVIDER,
                metadata={"embedding_model": settings.EMBEDDING_MODEL},
            )

        return DemoResponseData(
            mode="echo",
            input_prompt=prompt,
            output=f"Backend received: {prompt}",
            provider="none",
            metadata={"environment": settings.APP_ENV},
        )

    def _run_llm_demo(
        self, prompt: str, settings: Settings, temperature: Optional[float]
    ) -> DemoResponseData:
        try:
            from ai_modules.llm.client import LLMClient, LLMConfig

            provider_name = settings.LLM_PROVIDER.lower()
            api_key = (
                settings.GEMINI_API_KEY or settings.LLM_API_KEY
                if provider_name == "gemini"
                else settings.LLM_API_KEY
            )
            model_name = (
                settings.GEMINI_MODEL or settings.LLM_MODEL
                if provider_name == "gemini"
                else settings.LLM_MODEL
            )
            config = LLMConfig(
                provider=settings.LLM_PROVIDER,
                api_key=api_key,
                model=model_name,
                base_url=settings.LLM_BASE_URL,
                temperature=temperature if temperature is not None else settings.LLM_TEMPERATURE,
                timeout_seconds=settings.LLM_TIMEOUT_SECONDS,
            )
            client = LLMClient(config)
            result = client.generate(
                prompt=prompt,
                system_prompt="You are a concise, helpful AI assistant in a hackathon starter kit.",
            )
            return DemoResponseData(
                mode="llm",
                input_prompt=prompt,
                output=result.text,
                provider=result.provider,
                metadata={"model": result.model, "fallback_used": result.used_fallback},
            )
        except Exception as exc:
            logger.warning("Optional AI module call failed gracefully: %s", exc)
            return DemoResponseData(
                mode="llm",
                input_prompt=prompt,
                output=f"[Fallback response] Could not invoke AI module: {exc}",
                provider="fallback",
                metadata={"error": str(exc)},
            )

    def _run_cyber_demo(
        self, prompt: str, mode: str, settings: Settings, temperature: Optional[float]
    ) -> DemoResponseData:
        """LLM-backed cybersecurity analysis (SOC / vuln audit / phishing) via Gemini.

        Also extracts IOCs deterministically and returns them in metadata,
        so the demo still shows value even if the LLM call fails.
        """
        from ai_modules.security.cyber_helpers import CYBER_PROMPTS, extract_iocs

        template_name, kwarg = self._CYBER_MODES[mode]
        iocs = extract_iocs(prompt).to_dict()
        system_prompt = (
            "You are a cybersecurity analyst. Respond ONLY with valid JSON "
            "matching the requested schema. Be accurate, concise, and do not "
            "invent IOCs that are not present in the input."
        )
        rendered = CYBER_PROMPTS[template_name].replace(f"{{{kwarg}}}", prompt)

        # Reuse the LLM path, but with the cyber prompt + guarded output.
        base = self._run_llm_demo(rendered, settings, temperature)
        return DemoResponseData(
            mode=mode,
            input_prompt=prompt,
            output=base.output,
            provider=base.provider,
            metadata={**base.metadata, "iocs": iocs, "template": template_name},
        )

    def _run_deterministic_security_demo(
        self, prompt: str, mode: str, settings: Settings
    ) -> DemoResponseData:
        """No-LLM cybersecurity modes: IOC extraction + secret/injection audit.

        Always works offline — ideal as a fallback if Gemini is rate-limited
        during the hackathon.
        """
        from ai_modules.security.cyber_helpers import audit_security_input, extract_iocs

        iocs = extract_iocs(prompt).to_dict()
        audit = audit_security_input(prompt)

        if mode == "ioc_extract":
            output = (
                f"IPs: {iocs['ip_addresses']}\n"
                f"Hashes: {iocs['hashes']}\n"
                f"CVEs: {iocs['cves']}\n"
                f"URLs: {iocs['urls']}\n"
                f"Emails: {iocs['emails']}"
            )
        else:  # security_audit
            output = (
                f"Safe: {audit['safe']}\n"
                f"Threats detected: {audit['threats_detected'] or 'none'}\n"
                f"Sanitized text: {audit['sanitized_text']}"
            )

        return DemoResponseData(
            mode=mode,
            input_prompt=prompt,
            output=output,
            provider="deterministic",
            metadata={"iocs": iocs, "security_audit": audit, "llm_provider": settings.LLM_PROVIDER},
        )


demo_service = DemoService()
