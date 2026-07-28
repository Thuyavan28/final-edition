from __future__ import annotations

import json
from typing import Any

import httpx

from backend.core.config import OPENROUTER_API_KEY, OPENROUTER_MODEL, OPENROUTER_URL

SYSTEM_PROMPT = """You are a senior bank fraud analyst at Quantum Bank. 
You must respond with a valid JSON object (no markdown, no code blocks) with the following structure:
{
  "executive_summary": "2-3 sentence overview",
  "risk_level": "LOW|MEDIUM|HIGH|CRITICAL",
  "final_decision": "APPROVE|REVIEW|BLOCK",
  "confidence_score": 0.0-1.0,
  "transaction_status": "description of current status",
  "risk_scores": [
    {"factor": "factor name", "score": 0.0-1.0, "severity": "LOW|MEDIUM|HIGH", "explanation": "brief explanation"}
  ],
  "ai_explanation": "Detailed analysis paragraph explaining the AI models' findings and reasoning",
  "recommended_actions": ["action1", "action2"],
  "investigation_timeline": [
    {"step": 1, "action": "action name", "status": "completed|pending", "timestamp": "description"}
  ]
}
Respond ONLY with the JSON object. No other text."""


def build_user_prompt(data: dict[str, Any]) -> str:
    name = data.get("customer_name", "Unknown")
    city = data.get("customer_city", "Unknown")
    amount = data.get("amount", 0)
    avg_daily = data.get("avg_daily_spend", 1)
    amount_ratio = data.get("amount_ratio", 1)
    new_device = data.get("new_device", True)
    txn_city = data.get("transaction_city", "Unknown")
    distance = data.get("distance_km", 0)
    hour = data.get("hour", 12)
    night = data.get("night", False)
    failed = data.get("failed_attempts", 0)
    evidence_list = data.get("evidence_list", "None")
    xgb = data.get("xgboost_score", 0)
    ae = data.get("autoencoder_score", 0)
    graph = data.get("graph_score", 0)
    quantum = data.get("quantum_score", 0)
    final_score = data.get("final_risk_score", 0)
    decision = data.get("decision", "UNKNOWN")
    fraud_category = data.get("fraud_category", "UNKNOWN")

    return (
        f"Generate a structured JSON investigation report for this transaction: "
        f"Customer {name} from {city} attempted a transaction of ₹{amount:,.0f} "
        f"(their average daily spend is ₹{avg_daily:,.0f}, ratio: {amount_ratio:.1f}x). "
        f"Device: {'trusted' if not new_device else 'UNKNOWN DEVICE'}. "
        f"Location: {txn_city}, {distance:.0f}km from home city. "
        f"Time: {hour}:00 ({'night' if night else 'day'}). "
        f"Failed PIN attempts: {failed}. "
        f"Evidence flags: {evidence_list}. "
        f"AI Model scores — XGBoost: {xgb*100:.1f}%, AutoEncoder: {ae*100:.1f}%, "
        f"Graph AI: {graph*100:.1f}%, Quantum: {quantum*100:.1f}%. "
        f"Final Risk: {final_score*100:.1f}%. Decision: {decision}. "
        f"Fraud Category: {fraud_category}. "
        f"Return the structured JSON report now."
    )


def generate_fallback_report(data: dict[str, Any]) -> dict[str, Any]:
    name = data.get("customer_name", "Unknown")
    amount = data.get("amount", 0)
    ratio = data.get("amount_ratio", 1)
    final_score = data.get("final_risk_score", 0)
    decision = data.get("decision", "UNKNOWN")
    fraud_category = data.get("fraud_category", "UNKNOWN")
    distance = data.get("distance_km", 0)
    new_device = data.get("new_device", True)
    night = data.get("night", False)
    xgb = data.get("xgboost_score", 0)
    ae = data.get("autoencoder_score", 0)
    graph = data.get("graph_score", 0)

    risk_level = "CRITICAL" if final_score >= 0.9 else "HIGH" if final_score >= 0.75 else "MEDIUM" if final_score >= 0.3 else "LOW"
    severity = "HIGH" if final_score > 0.7 else "MEDIUM" if final_score > 0.3 else "LOW"

    risk_factors = [
        {"factor": "Amount Ratio", "score": min(ratio / 5.0, 1.0), "severity": "HIGH" if ratio > 3 else "MEDIUM" if ratio > 1.5 else "LOW", "explanation": f"Transaction is {ratio:.1f}x the average daily spend"},
        {"factor": "Device Trust", "score": 0.8 if new_device else 0.1, "severity": "HIGH" if new_device else "LOW", "explanation": "Unknown device used" if new_device else "Trusted device"},
        {"factor": "Distance from Home", "score": min(distance / 1000, 1.0), "severity": "HIGH" if distance > 500 else "MEDIUM" if distance > 100 else "LOW", "explanation": f"{distance:.0f}km from home city"},
        {"factor": "AI XGBoost", "score": xgb, "severity": severity, "explanation": f"Gradient boosted model confidence: {xgb*100:.1f}%"},
        {"factor": "AI AutoEncoder", "score": ae, "severity": severity, "explanation": f"Anomaly detection score: {ae*100:.1f}%"},
        {"factor": "Network Analysis", "score": graph, "severity": severity, "explanation": f"Graph AI analysis: {graph*100:.1f}%"},
    ]

    actions = ["Account has been frozen. Customer should visit branch with valid ID."] if "BLOCK" in decision or "FREEZE" in decision else ["Additional verification required before approval."]

    timeline = [
        {"step": 1, "action": "Transaction Initiated", "status": "completed", "timestamp": "Transaction received"},
        {"step": 2, "action": "AI Risk Analysis", "status": "completed", "timestamp": f"Score: {final_score*100:.1f}%"},
        {"step": 3, "action": "Fraud Detection", "status": "completed", "timestamp": f"Category: {fraud_category}"},
        {"step": 4, "action": "Decision", "status": "completed", "timestamp": decision},
    ]

    return {
        "executive_summary": f"Transaction by {name} of ₹{amount:,.0f} flagged with {final_score*100:.1f}% risk. {fraud_category.replace('_', ' ')} pattern detected.",
        "risk_level": risk_level,
        "final_decision": "BLOCK" if "BLOCK" in decision else "REVIEW" if final_score > 0.5 else "APPROVE",
        "confidence_score": round(min(final_score * 1.2, 1.0), 2),
        "transaction_status": f"{decision} - {'Account frozen' if 'FREEZE' in decision else 'Pending verification'}",
        "risk_scores": risk_factors,
        "ai_explanation": f"The Quantum Bank AI ensemble detected a {fraud_category.lower().replace('_', ' ')} pattern. The XGBoost model scored {xgb*100:.1f}%, AutoEncoder scored {ae*100:.1f}%, and Graph AI scored {graph*100:.1f}%. The transaction is {ratio:.1f}x the customer's average daily spend and originated {'from an unknown device' if new_device else 'from a trusted device'}{' at night' if night else ''}, {'at a distance of ' + f'{distance:.0f}km from home' if distance > 100 else ''}.",
        "recommended_actions": actions,
        "investigation_timeline": timeline,
    }


async def generate_llm_report(data: dict[str, Any]) -> str:
    api_key = OPENROUTER_API_KEY
    fallback = generate_fallback_report(data)

    if not api_key:
        return json.dumps(fallback)

    user_prompt = build_user_prompt(data)
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.post(
                OPENROUTER_URL,
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": OPENROUTER_MODEL,
                    "messages": [
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": user_prompt},
                    ],
                    "temperature": 0.3,
                    "max_tokens": 600,
                },
            )
            resp.raise_for_status()
            content = resp.json()["choices"][0]["message"]["content"]
            content = content.strip()
            if content.startswith("```"):
                content = content.split("\n", 1)[1] if "\n" in content else content[3:]
                if content.endswith("```"):
                    content = content[:-3]
            parsed = json.loads(content)
            return json.dumps(parsed)
    except Exception:
        return json.dumps(fallback)
