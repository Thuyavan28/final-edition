from __future__ import annotations

import json
import os
import time
from typing import Any

import httpx


LLM_PROVIDERS = {
    "ollama": {"url": "http://localhost:11434/api/generate", "model": "llama3.1"},
    "openai": {"url": "https://api.openai.com/v1/chat/completions", "model": "gpt-4o-mini"},
    "gemini": {"url": "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent", "model": "gemini-2.0-flash"},
}

INVESTIGATION_PROMPT = """You are a senior fraud analyst AI copilot for Quantum Bank.

Given the following structured fraud analysis data, generate a concise 3-bullet investigation report.
Each bullet must be actionable and evidence-based. Never contradict the model's decision.
Do NOT make up facts — only interpret the data provided.

TRANSACTION DATA:
- Transaction ID: {transaction_id}
- Amount: INR {amount:,.0f}
- User: {user_id}
- Merchant: {merchant_id} ({merchant_category})
- Location: {home_city} -> {transaction_city}
- Hour: {hour}:00
- Device trust: {device_trust_score:.2f}, New device: {new_device}

MODEL SCORES:
- XGBoost: {xgboost:.3f}
- AutoEncoder: {autoencoder:.3f}
- Graph Intelligence: {graph:.3f}
- Business Rules: {rules:.3f}
- Quantum Shadow: {quantum}
- Fusion Score: {fusion_score:.3f}

EVIDENCE TRIGGERS:
{evidence_list}

DECISION: {decision}
RISK LEVEL: {risk_level}
FRAUD TYPE: {fraud_type} ({fraud_type_confidence:.0%} confidence)

Generate exactly 3 bullets:
1. Primary risk assessment (what the models detected)
2. Key contributing factors (top 2-3 signals)
3. Recommended immediate action (based on the decision)
"""


class LLMCopilotService:
    def __init__(self) -> None:
        self._provider = self._detect_provider()
        self._api_key = os.environ.get("OPENAI_API_KEY", "") or os.environ.get("GEMINI_API_KEY", "")
        self._timeout = 15.0

    def _detect_provider(self) -> str:
        if os.environ.get("LLM_PROVIDER"):
            return os.environ["LLM_PROVIDER"].lower()
        try:
            with httpx.Client(timeout=2.0) as client:
                resp = client.get("http://localhost:11434/api/tags")
                if resp.status_code == 200:
                    return "ollama"
        except Exception:
            pass
        if os.environ.get("OPENAI_API_KEY"):
            return "openai"
        if os.environ.get("GEMINI_API_KEY"):
            return "gemini"
        return "fallback"

    def generate_investigation(self, transaction_data: dict[str, Any], model_scores: dict[str, Any], assessment: dict[str, Any]) -> dict[str, Any]:
        evidence_list = "\n".join(
            f"- [{e.get('severity', 'INFO')}] {e.get('message', 'N/A')} (value: {e.get('value', 'N/A')})"
            for e in assessment.get("evidence", [])
        ) or "- No evidence triggers"

        prompt = INVESTIGATION_PROMPT.format(
            transaction_id=transaction_data.get("transaction_id", "UNKNOWN"),
            amount=transaction_data.get("amount", 0),
            user_id=transaction_data.get("user_id", "UNKNOWN"),
            merchant_id=transaction_data.get("merchant_id", "UNKNOWN"),
            merchant_category=transaction_data.get("merchant_category", "UNKNOWN"),
            home_city=transaction_data.get("home_city", "UNKNOWN"),
            transaction_city=transaction_data.get("transaction_city", "UNKNOWN"),
            hour=transaction_data.get("hour", 12),
            device_trust_score=transaction_data.get("device_trust_score", 0.5),
            new_device=transaction_data.get("new_device", 0),
            xgboost=model_scores.get("xgboost", 0),
            autoencoder=model_scores.get("autoencoder", 0),
            graph=model_scores.get("graph", 0),
            rules=model_scores.get("rules", 0),
            quantum=f"{model_scores['quantum']:.3f}" if model_scores.get("quantum") is not None else "not invoked",
            fusion_score=assessment.get("final_fraud_score", 0),
            evidence_list=evidence_list,
            decision=assessment.get("decision", "UNKNOWN"),
            risk_level=assessment.get("risk_level", "UNKNOWN"),
            fraud_type=assessment.get("fraud_type", "UNKNOWN"),
            fraud_type_confidence=assessment.get("fraud_type_confidence", 0),
        )

        start = time.perf_counter()
        result = self._call_llm(prompt)
        latency_ms = round(1000 * (time.perf_counter() - start), 2)

        return {
            "provider": self._provider,
            "latency_ms": latency_ms,
            "bullets": result["bullets"],
            "raw_response": result.get("raw", ""),
            "fallback": result.get("fallback", False),
        }

    def _call_llm(self, prompt: str) -> dict[str, Any]:
        if self._provider == "ollama":
            return self._call_ollama(prompt)
        elif self._provider == "openai":
            return self._call_openai(prompt)
        elif self._provider == "gemini":
            return self._call_gemini(prompt)
        return self._fallback_response(prompt)

    def _call_ollama(self, prompt: str) -> dict[str, Any]:
        try:
            with httpx.Client(timeout=self._timeout) as client:
                resp = client.post(
                    LLM_PROVIDERS["ollama"]["url"],
                    json={"model": LLM_PROVIDERS["ollama"]["model"], "prompt": prompt, "stream": False},
                )
                resp.raise_for_status()
                text = resp.json().get("response", "")
                return {"bullets": self._parse_bullets(text), "raw": text}
        except Exception as e:
            return self._fallback_response(prompt, str(e))

    def _call_openai(self, prompt: str) -> dict[str, Any]:
        if not self._api_key:
            return self._fallback_response(prompt, "No OPENAI_API_KEY set")
        try:
            with httpx.Client(timeout=self._timeout) as client:
                resp = client.post(
                    LLM_PROVIDERS["openai"]["url"],
                    headers={"Authorization": f"Bearer {self._api_key}"},
                    json={
                        "model": LLM_PROVIDERS["openai"]["model"],
                        "messages": [{"role": "user", "content": prompt}],
                        "temperature": 0.3,
                        "max_tokens": 500,
                    },
                )
                resp.raise_for_status()
                text = resp.json()["choices"][0]["message"]["content"]
                return {"bullets": self._parse_bullets(text), "raw": text}
        except Exception as e:
            return self._fallback_response(prompt, str(e))

    def _call_gemini(self, prompt: str) -> dict[str, Any]:
        if not self._api_key:
            return self._fallback_response(prompt, "No GEMINI_API_KEY set")
        try:
            url = LLM_PROVIDERS["gemini"]["url"].format(model=LLM_PROVIDERS["gemini"]["model"])
            with httpx.Client(timeout=self._timeout) as client:
                resp = client.post(
                    url,
                    params={"key": self._api_key},
                    json={"contents": [{"parts": [{"text": prompt}]}]},
                )
                resp.raise_for_status()
                text = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
                return {"bullets": self._parse_bullets(text), "raw": text}
        except Exception as e:
            return self._fallback_response(prompt, str(e))

    @staticmethod
    def _fallback_response(prompt: str, error: str = "") -> dict[str, Any]:
        return {
            "bullets": [
                "Models flagged elevated risk signals requiring further investigation.",
                "Key factors: transaction anomalies detected across multiple model components.",
                "Recommend: Apply additional verification before approving this transaction.",
            ],
            "raw": f"[Fallback mode] {error}" if error else "[Fallback mode] No LLM provider available",
            "fallback": True,
        }

    @staticmethod
    def _parse_bullets(text: str) -> list[str]:
        bullets = []
        for line in text.strip().split("\n"):
            line = line.strip()
            if not line:
                continue
            if line.startswith(("- ", "* ", "• ")):
                line = line[2:]
            import re
            match = re.match(r"^\d+[\.\)]\s*(.+)", line)
            if match:
                line = match.group(1)
            if len(line) > 10:
                bullets.append(line.rstrip("."))
        if len(bullets) < 3:
            bullets = bullets + ["Additional review recommended."] * (3 - len(bullets))
        return bullets[:3]
