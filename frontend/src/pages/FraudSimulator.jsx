import { useState, useEffect, useCallback } from 'react'
import { Zap, Shield, Play, AlertTriangle, CheckCircle, Clock, SkipForward, Brain } from 'lucide-react'
import { api } from '../services/api'
import PipelineAnimator from '../components/PipelineAnimator'
import SHAPChart from '../components/SHAPChart'
import LLMCopilot from '../components/LLMCopilot'

const STAGE_ICONS = {
  rules_filter: Shield,
  model_scoring: Brain,
  quantum_shadow: Zap,
  risk_fusion: AlertTriangle,
  decision: CheckCircle,
  investigation: Clock,
}

export default function FraudSimulator({ onScored }) {
  const [scenarios, setScenarios] = useState([])
  const [selected, setSelected] = useState(null)
  const [overrides, setOverrides] = useState({})
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    api.simulateScenarios()
      .then(setScenarios)
      .catch(err => setError(err.message))
  }, [])

  const runAttack = useCallback(async () => {
    if (!selected) return
    setLoading(true)
    setResult(null)
    setError('')
    try {
      const body = { scenario_id: selected, overrides: Object.keys(overrides).length > 0 ? overrides : null }
      const res = await api.simulate(body)
      setResult(res)
      if (onScored) onScored()
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }, [selected, overrides, onScored])

  const handleOverride = (key, value) => {
    setOverrides(prev => ({ ...prev, [key]: value }))
  }

  return (
    <div className="simulator-page">
      <div className="sim-header">
        <div className="sim-title-row">
          <div>
            <h2>Live Fraud Attack Simulator</h2>
            <p>Select a scenario or customise parameters, then run the full pipeline in real time</p>
          </div>
          <span className="badge critical">INTERACTIVE DEMO</span>
        </div>
      </div>

      <div className="sim-grid">
        <div className="sim-panel">
          <h3>Attack Scenarios</h3>
          <div className="scenario-list">
            {scenarios.map(s => (
              <button
                key={s.id}
                className={`scenario-card ${selected === s.id ? 'selected' : ''}`}
                onClick={() => { setSelected(s.id); setOverrides({}); setResult(null) }}
              >
                <span className="scenario-cat">{s.category}</span>
                <strong>{s.name}</strong>
                <span>{s.description}</span>
              </button>
            ))}
          </div>

          {selected && (
            <div className="override-section">
              <h3>Override Parameters</h3>
              <div className="override-grid">
                {[
                  { key: 'amount', label: 'Amount (INR)', type: 'number', default: scenarios.find(s => s.id === selected)?.name },
                  { key: 'hour', label: 'Hour (0-23)', type: 'number' },
                  { key: 'distance_km', label: 'Distance (km)', type: 'number' },
                  { key: 'travel_time_hours', label: 'Travel Time (hrs)', type: 'number' },
                  { key: 'transactions_1h', label: 'Txns / 1 hour', type: 'number' },
                  { key: 'transactions_10min', label: 'Txns / 10 min', type: 'number' },
                  { key: 'pin_attempts', label: 'PIN Attempts', type: 'number' },
                  { key: 'failed_attempts', label: 'Failed Attempts', type: 'number' },
                  { key: 'merchant_risk', label: 'Merchant Risk (0-1)', type: 'number', step: '0.05' },
                  { key: 'device_trust_score', label: 'Device Trust (0-1)', type: 'number', step: '0.05' },
                ].map(field => (
                  <label key={field.key}>
                    <span>{field.label}</span>
                    <input
                      type={field.type}
                      step={field.step || '1'}
                      placeholder={field.default || ''}
                      onChange={e => handleOverride(field.key, field.type === 'number' ? parseFloat(e.target.value) || undefined : e.target.value)}
                    />
                  </label>
                ))}
              </div>
              <button className="btn-run-attack" onClick={runAttack} disabled={loading}>
                {loading ? <><Clock size={16} /> Running...</> : <><Play size={16} /> Run Attack</>}
              </button>
            </div>
          )}
        </div>

        <div className="sim-results">
          {loading && (
            <div className="sim-loading">
              <div className="spinner" />
              <p>Executing full fraud detection pipeline...</p>
            </div>
          )}

          {error && (
            <div className="sim-error">
              <AlertTriangle /> {error}
            </div>
          )}

          {result && (
            <div className="sim-result-content">
              <div className="result-header">
                <div>
                  <h3>{result.scenario_name}</h3>
                  <span className="badge critical">{result.scenario_category}</span>
                </div>
                <div className="result-score-big">
                  <span className={`score ${result.risk_level?.toLowerCase()}`}>{(result.final_fraud_score * 100).toFixed(1)}%</span>
                  <span className="label">{result.risk_level}</span>
                </div>
              </div>

              <PipelineAnimator steps={result.pipeline_steps} />

              <div className="result-decision-bar">
                <span className={`decision-badge ${result.decision?.toLowerCase().replace(/_/g, '-')}`}>
                  {result.decision?.replace(/_/g, ' ')}
                </span>
                <span className="fraud-type">
                  {result.fraud_type} ({(result.fraud_type_confidence * 100).toFixed(0)}% confidence)
                </span>
                <span className="total-time">
                  Total pipeline: {result.total_pipeline_ms}ms
                </span>
              </div>

              {result.explainability && <SHAPChart explanation={result.explainability} />}

              {result.llm_investigation && <LLMCopilot report={result.llm_investigation} />}

              {result.quantum_shadow && (
                <div className="quantum-status-card">
                  <Zap size={18} />
                  <div>
                    <strong>Quantum Shadow: {result.quantum_shadow.invoked ? 'INVOKED' : 'Not invoked'}</strong>
                    <span>{result.quantum_shadow.reason}</span>
                  </div>
                  {result.quantum_shadow.invoked && (
                    <span className="badge quantum">Score: {result.model_scores?.quantum?.toFixed(3)}</span>
                  )}
                  {!result.quantum_shadow.invoked && (
                    <span className="badge normal">Skipped — classical models agreed</span>
                  )}
                </div>
              )}

              <div className="model-scores-grid">
                {Object.entries(result.model_scores || {}).map(([name, score]) => (
                  <div key={name} className="model-score-item">
                    <span className="model-name">{name.replace(/_/g, ' ')}</span>
                    <div className="score-bar-bg">
                      <div className="score-bar-fill" style={{ width: `${(score || 0) * 100}%` }} />
                    </div>
                    <span className="model-score-val">{score !== null ? (score * 100).toFixed(1) + '%' : 'N/A'}</span>
                  </div>
                ))}
              </div>

              {result.evidence && result.evidence.length > 0 && (
                <div className="evidence-section">
                  <h4>Evidence Triggers ({result.evidence.length})</h4>
                  <div className="evidence-list">
                    {result.evidence.map((e, i) => (
                      <div key={i} className={`evidence-item ${e.severity?.toLowerCase()}`}>
                        <span className="ev-code">{e.code}</span>
                        <span className="ev-msg">{e.message}</span>
                        <span className="ev-val">{String(e.value)}</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
