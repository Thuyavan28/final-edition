# Quantum Bank — Ultimate Edition (v4)
## What Changed from Winning Edition v3

### Version Bump
- Backend: `3.0.0` → `4.0.0`
- Frontend: `3.0.0` → `4.0.0`

### New Backend Modules (`backend/app/services/`)

| File | Purpose |
|---|---|
| `simulation_engine.py` | 6 pre-built attack scenarios (Account Takeover, Impossible Travel, Velocity Fraud, Money Mule Network, High-Risk Merchant, Night Large Transaction) with full pipeline execution and step-by-step timing |
| `explainability.py` | Feature attribution engine that computes per-feature risk contributions with direction, impact, percentage, and human-readable explanations |
| `llm_copilot.py` | Multi-provider LLM integration (Ollama → OpenAI → Gemini → Fallback) that generates 3-bullet investigation reports around structured evidence |
| `quantum_visualizer.py` | Quantum circuit description API, classical vs quantum feature space 2D projection, and quantum state snapshot computation |

### New API Endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/simulate/scenarios` | List available attack scenarios |
| `POST` | `/api/simulate` | Run full attack simulation with optional parameter overrides |
| `POST` | `/api/explain` | Get feature attribution for a scored transaction |
| `POST` | `/api/llm/investigate` | Get LLM-generated investigation report |
| `GET` | `/api/quantum/circuit` | Get quantum circuit diagram data (gates, layers, qubits) |
| `GET` | `/api/quantum/feature-space` | Get classical vs quantum 2D projection with separation scores |
| `POST` | `/api/quantum/state` | Get quantum state vector snapshot for given features |

### Updated Endpoints
- `POST /api/score` now includes `explainability` and `llm_copilot` fields in response

### New Frontend Pages

| File | Purpose |
|---|---|
| `pages/FraudSimulator.jsx` | Interactive attack simulator with 6 scenarios, parameter overrides, full pipeline animation, SHAP chart, and LLM report |
| `pages/QuantumVisualizer.jsx` | Quantum circuit diagram with gate chips, classical vs quantum feature space scatter plots, separation comparison |

### New Frontend Components

| File | Purpose |
|---|---|
| `components/PipelineAnimator.jsx` | Animated vertical pipeline flow showing each stage completing with timing, model scores, and status |
| `components/SHAPChart.jsx` | Feature attribution bar chart with positive/negative contributors, percentages, and explanations |
| `components/LLMCopilot.jsx` | LLM investigation report display with provider badge, latency, and fallback notice |

### Updated Frontend Files

| File | Change |
|---|---|
| `App.jsx` | Added `simulator` and `quantum` routes, new page imports, updated topbar |
| `Sidebar.jsx` | Added Attack Simulator and Quantum Visual nav items, version badge updated to v4 |
| `api.js` | Added 6 new API functions: `simulateScenarios`, `simulate`, `explain`, `llmInvestigate`, `quantumCircuit`, `quantumFeatureSpace`, `quantumState` |
| `styles.css` | Added ~400 lines of new CSS for simulator, pipeline animator, SHAP chart, LLM copilot, quantum visualizer, evidence section |
| `package.json` | Version bump to 4.0.0 |

### New Infrastructure Files

| File | Purpose |
|---|---|
| `docker-compose.yml` | Full-stack Docker setup (backend + frontend) |
| `requirements.txt` | Added `shap>=0.45` dependency |

### Preserved from v3
- All 15+ existing API endpoints
- All 7 existing pages
- All trained models and metrics
- Two-stage stacking architecture
- Peer-group cold-start baselines
- Case management + TP/FP feedback
- PSI drift monitoring
- Adaptive policy tiers
- 15 test scenarios
- Full reports package
- Business rules engine
- Graph intelligence cache
- Device fingerprinting
- Security middleware

### LLM Provider Setup (Optional)
Set one of these environment variables:
```bash
# Ollama (local, recommended for demos)
# Just install Ollama and pull llama3.1 — auto-detected

# OpenAI
set OPENAI_API_KEY=sk-...

# Gemini
set GEMINI_API_KEY=...

# Or force a specific provider
set LLM_PROVIDER=ollama
```
