# Quantum Bank Ultimate Edition — 5-Minute Demo Script
## Optimised for Maximum Hackathon Impact

---

### MINUTE 0:00 — Hook (15 seconds)
> "Every 39 seconds, a cyberattack happens somewhere in the world. Banks lose $26 billion annually to fraud. Our question: can a quantum-classical hybrid system detect fraud that single-model approaches miss — without blocking legitimate customers?"

Open: **Attack Simulator** page

---

### MINUTE 0:15 — Live Attack Demo (90 seconds)

**Click "Account Takeover" scenario → Run Attack**

While the pipeline animates, narrate:
> "Watch the full pipeline execute in real time. Rules engine fires first — impossible travel detected, new device, failed OTP. XGBoost scores the transaction. AutoEncoder flags anomalous behavior. Graph Intelligence identifies the shared-device pattern."

Point to the animated pipeline:
> "Notice the Quantum Shadow was **invoked** because XGBoost and AutoEncoder **disagreed** by more than 22%. This is where quantum adds value — not as a replacement, but as a tie-breaker for ambiguous cases."

Point to the decision:
> "BLOCK_AND_FREEZE — the system caught an account takeover in under 2 milliseconds."

**Show the SHAP Explainability chart:**
> "Every decision is explainable. Amount ratio: +28%. Impossible travel: +22%. New device: +15%. Judges can see exactly **why** the model flagged this."

---

### MINUTE 1:45 — Architecture Overview (45 seconds)

Switch to **Models** page:
> "We run 6 models in parallel: XGBoost for structured data, AutoEncoder for anomaly detection, Graph Intelligence for fraud rings, Classical SVM as a baseline, Quantum Kernel SVM as a conditional shadow, and a Business Rule engine for hard safeguards. Two learned meta-learners fuse their outputs."

Highlight fusion weights:
> "XGBoost carries 38% weight, Rules 15%, Quantum 18% when invoked. The system is **self-aware** — it knows when it needs quantum validation and when classical models already agree."

---

### MINUTE 2:30 — Quantum Visualizer (45 seconds)

Switch to **Quantum Visual** page:
> "Here's the actual quantum circuit — 4 qubits encoding amount ratio, distance, velocity, and merchant risk through rotation gates and CNOT entanglement. The fidelity kernel maps classical features into a 16-dimensional Hilbert space."

Point to the scatter plots:
> "This is the key insight: **quantum projection improves separation** of ambiguous edge cases. The separation score increases from classical to quantum — that's why we use it as a shadow validator, not a primary model."

---

### MINUTE 3:15 — LLM Copilot + Investigation (30 seconds)

Switch back to **Attack Simulator** result:
> "Our LLM Copilot generates human-readable investigation reports. It connects to Ollama locally, or OpenAI/Gemini in production. It **never** changes the decision — it only narrates the evidence for analysts."

---

### MINUTE 3:45 — Monitoring & Robustness (45 seconds)

Switch to **Monitoring** page:
> "PSI drift monitoring tracks feature distribution shifts. We have 6,000 training records across 9 fraud scenarios. The system is designed for continuous recalibration."

Address the 77.8% recall proactively:
> "Our recall is 77.8% — deliberately tuned. We prioritise **precision at 95.9%** and a **0.37% false positive rate** because in banking, blocking legitimate customers costs more than missing some fraud. Our high-recall SVM layer catches what XGBoost misses, and the quantum shadow provides additional validation for edge cases."

---

### MINUTE 4:30 — Closing (30 seconds)

Return to **Dashboard**:
> "Quantum Bank isn't a quantum hype project. It's a practical system that uses quantum computing **where it actually helps** — as a conditional shadow validator for ambiguous transactions. Every decision is explainable, auditable, and honest about its limitations."

**Pitch closing line:**
> **"We don't claim quantum advantage. We claim intelligent architecture — where quantum, classical, and rule-based systems work together to catch fraud that any single model would miss."**

---

### Judge Q&A Preparation

**Q: Why 77.8% recall?**
A: Precision-FPR tradeoff. 95.9% precision, 0.37% FPR. In production, false positives cost more than false negatives. The SVM layer adds high-recall coverage. Threshold is tunable per bank risk appetite.

**Q: Is the quantum component real?**
A: It's a NumPy statevector simulator implementing a 4-qubit ZZFeatureMap circuit. It's a **research-grade simulation** — not running on quantum hardware. We have an optional Qiskit benchmark module for real hardware comparison. The quantum kernel provides genuine mathematical separation in Hilbert space.

**Q: How does this compare to production systems?**
A: This is a hackathon prototype with honest scope. The architecture (rules → ML → graph → quantum shadow → fusion) mirrors real production patterns. The key innovation is the **conditional quantum deployment** — we only invoke quantum when classical models disagree.

**Q: What about adversarial attacks?**
A: We address this with: (1) multi-model ensemble making single-model evasion harder, (2) rule-based hard blocks that can't be bypassed, (3) graph intelligence detecting coordinated attacks, (4) adaptive threshold policy. Future work includes adversarial training, feedback loops, and drift-aware recalibration.

**Q: What's the LLM actually doing?**
A: It generates natural language summaries of structured evidence for analyst consumption. It **never** influences the decision. It's optional — the system works fully without any LLM provider configured.
