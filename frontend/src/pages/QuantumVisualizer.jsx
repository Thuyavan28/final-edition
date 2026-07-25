import { useState, useEffect, useMemo, useCallback } from 'react'
import { Zap, Atom, ArrowRight, Play, RotateCcw } from 'lucide-react'
import { api } from '../services/api'
import { ScatterChart, Scatter, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend, BarChart, Bar, Cell } from 'recharts'

const DEFAULT_FEATURES = { amount_ratio: 1.0, distance_log: 0.5, velocity_risk: 0.1, merchant_risk: 0.2 }
const PRESETS = [
  { name: 'Normal Transaction', features: { amount_ratio: 1.0, distance_log: 0.5, velocity_risk: 0.05, merchant_risk: 0.2 }, color: '#36b9ab' },
  { name: 'Account Takeover', features: { amount_ratio: 8.5, distance_log: 6.2, velocity_risk: 0.85, merchant_risk: 0.9 }, color: '#d9435f' },
  { name: 'Edge Case (Ambiguous)', features: { amount_ratio: 3.2, distance_log: 2.1, velocity_risk: 0.4, merchant_risk: 0.8 }, color: '#f5a623' },
  { name: 'Velocity Attack', features: { amount_ratio: 1.5, distance_log: 0.3, velocity_risk: 0.95, merchant_risk: 0.55 }, color: '#6758d7' },
]

export default function QuantumVisualizer() {
  const [circuit, setCircuit] = useState(null)
  const [featureSpace, setFeatureSpace] = useState(null)
  const [loading, setLoading] = useState(true)
  const [features, setFeatures] = useState(DEFAULT_FEATURES)
  const [quantumState, setQuantumState] = useState(null)
  const [encoding, setEncoding] = useState(false)
  const [selectedGate, setSelectedGate] = useState(null)

  useEffect(() => {
    Promise.all([api.quantumCircuit(), api.quantumFeatureSpace()])
      .then(([c, f]) => { setCircuit(c); setFeatureSpace(f) })
      .catch(() => {})
      .finally(() => setLoading(false))
  }, [])

  const encodeTransaction = useCallback(async () => {
    setEncoding(true)
    try {
      const state = await api.quantumState({ features: [features.amount_ratio, features.distance_log, features.velocity_risk, features.merchant_risk] })
      setQuantumState(state)
    } catch (e) {
      console.error(e)
    } finally {
      setEncoding(false)
    }
  }, [features])

  const applyPreset = (preset) => {
    setFeatures(preset.features)
    setQuantumState(null)
  }

  const classicalData = useMemo(() => {
    if (!featureSpace) return []
    return [
      ...featureSpace.classical.normal.map(p => ({ x: p[0], y: p[1], type: 'Normal' })),
      ...featureSpace.classical.fraud.map(p => ({ x: p[0], y: p[1], type: 'Fraud' })),
      { x: features.amount_ratio, y: features.distance_log, type: 'Your Input' },
    ]
  }, [featureSpace, features])

  const quantumData = useMemo(() => {
    if (!featureSpace) return []
    return [
      ...featureSpace.quantum.normal.map(p => ({ x: p[0], y: p[1], type: 'Normal' })),
      ...featureSpace.quantum.fraud.map(p => ({ x: p[0], y: p[1], type: 'Fraud' })),
    ]
  }, [featureSpace])

  const stateProbData = useMemo(() => {
    if (!quantumState) return []
    return quantumState.probabilities.map((p, i) => ({
      state: i.toString(2).padStart(4, '0'),
      probability: p,
      isHigh: p > 0.1,
    }))
  }, [quantumState])

  if (loading) return <div className="loading"><div /><strong>Loading quantum visualizer...</strong></div>

  return (
    <div className="quantum-viz-page">
      <div className="quantum-header">
        <Atom size={28} />
        <div>
          <h2>Quantum Feature Space Explorer</h2>
          <p>Input fraud features, watch them encode through the quantum circuit, and see the resulting state in Hilbert space</p>
        </div>
      </div>

      <div className="qv-input-section">
        <div className="qv-presets">
          <span className="qv-preset-label">Quick Presets:</span>
          {PRESETS.map(p => (
            <button key={p.name} className="qv-preset-btn" onClick={() => applyPreset(p)} style={{ borderColor: p.color }}>
              <span className="qv-preset-dot" style={{ background: p.color }} />
              {p.name}
            </button>
          ))}
        </div>

        <div className="qv-feature-inputs">
          {[
            { key: 'amount_ratio', label: 'Amount Ratio', min: 0, max: 25, step: 0.1, desc: 'Transaction / Daily Average' },
            { key: 'distance_log', label: 'Distance (log)', min: 0, max: 10, step: 0.1, desc: 'ln(1 + distance_km)' },
            { key: 'velocity_risk', label: 'Velocity Risk', min: 0, max: 1, step: 0.05, desc: 'Txns frequency anomaly' },
            { key: 'merchant_risk', label: 'Merchant Risk', min: 0, max: 1, step: 0.05, desc: 'Merchant fraud history' },
          ].map(f => (
            <div key={f.key} className="qv-input-group">
              <div className="qv-input-header">
                <label>{f.label}</label>
                <span className="qv-input-val">{features[f.key].toFixed(2)}</span>
              </div>
              <input
                type="range"
                min={f.min} max={f.max} step={f.step}
                value={features[f.key]}
                onChange={e => setFeatures(prev => ({ ...prev, [f.key]: parseFloat(e.target.value) }))}
                className="qv-slider"
              />
              <span className="qv-input-desc">{f.desc}</span>
            </div>
          ))}
        </div>

        <button className="btn-encode" onClick={encodeTransaction} disabled={encoding}>
          {encoding ? <><RotateCcw size={16} className="spin" /> Encoding...</> : <><Play size={16} /> Encode Through Quantum Circuit</>}
        </button>
      </div>

      <div className="qv-circuit-interactive">
        <h3><Atom size={20} /> Quantum Circuit — {circuit?.title}</h3>
        <p className="circuit-desc">{circuit?.description}</p>

        <div className="qv-qubit-wires">
          {[0,1,2,3].map(q => (
            <div key={q} className="qv-wire-row">
              <span className="qv-qubit-label">|q{q}⟩</span>
              <span className="qv-feature-label">{circuit?.feature_names?.[q]}</span>
              <div className="qv-wire-line">
                {circuit?.layers?.map((layer, li) => {
                  const gatesOnQubit = layer.gates.filter(g => g.qubit === q || g.control === q || g.target === q)
                  return gatesOnQubit.map((gate, gi) => {
                    const gateId = `${li}-${gi}-${q}`
                    const isSelected = selectedGate === gateId
                    return (
                      <button
                        key={gateId}
                        className={`qv-gate-node ${gate.gate.startsWith('CNOT') ? 'cnot' : gate.gate.startsWith('RY') ? 'ry' : 'rz'} ${isSelected ? 'selected' : ''}`}
                        onClick={() => setSelectedGate(isSelected ? null : gateId)}
                        title={gate.description || gate.gate}
                      >
                        {gate.gate.startsWith('CNOT') ? '⊕' : gate.gate.startsWith('RY') ? 'Ry' : 'Rz'}
                      </button>
                    )
                  })
                })}
              </div>
            </div>
          ))}
        </div>

        {selectedGate && (
          <div className="qv-gate-detail">
            {(() => {
              const parts = selectedGate.split('-')
              const layer = circuit.layers[parseInt(parts[0])]
              const gate = layer.gates[parseInt(parts[1])]
              return (
                <div>
                  <strong>{gate.gate}</strong> on Qubit {gate.qubit ?? `${gate.control}→${gate.target}`}
                  <p>{gate.description || layer.description}</p>
                  {gate.input && <span className="qv-gate-input">Input feature: <b>{gate.input}</b> = {features[gate.input]?.toFixed(3)}</span>}
                </div>
              )
            })()}
          </div>
        )}

        <div className="qv-circuit-info">
          <div><strong>Output:</strong> {circuit?.output}</div>
          <div><strong>Kernel:</strong> {circuit?.kernel_method}</div>
        </div>
      </div>

      {quantumState && (
        <div className="qv-state-section">
          <h3><Zap size={20} /> Quantum State After Encoding</h3>
          <div className="qv-state-grid">
            <div className="qv-state-probs">
              <h4>Basis State Probabilities |⟨b|ψ⟩|²</h4>
              <ResponsiveContainer width="100%" height={280}>
                <BarChart data={stateProbData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e8eaf0" />
                  <XAxis dataKey="state" tick={{ fontSize: 9 }} />
                  <YAxis tick={{ fontSize: 10 }} />
                  <Tooltip formatter={(v) => `${(v * 100).toFixed(1)}%`} />
                  <Bar dataKey="probability" radius={[4, 4, 0, 0]}>
                    {stateProbData.map((entry, i) => (
                      <Cell key={i} fill={entry.isHigh ? '#6758d7' : '#d4d8e3'} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
              <div className="qv-state-stats">
                <span>Norm: {quantumState.state_norm}</span>
                <span>Total P: {quantumState.total_probability}</span>
                <span>States: {quantumState.num_states}</span>
              </div>
            </div>

            <div className="qv-state-detail">
              <h4>Feature Encoding</h4>
              <div className="qv-encoded-features">
                {quantumState.features_scaled.map((v, i) => (
                  <div key={i} className="qv-encoded-feat">
                    <span className="qv-ef-name">{circuit?.feature_names?.[i]}</span>
                    <span className="qv-ef-raw">{Object.values(features)[i].toFixed(3)}</span>
                    <ArrowRight size={14} className="qv-ef-arrow" />
                    <span className="qv-ef-scaled">{v.toFixed(4)} rad</span>
                  </div>
                ))}
              </div>

              <h4>Statevector (first 8 of 16)</h4>
              <div className="qv-statevector">
                {quantumState.statevector_real.slice(0, 8).map((re, i) => {
                  const im = quantumState.statevector_imag[i]
                  const prob = quantumState.probabilities[i]
                  return (
                    <div key={i} className="qv-sv-item">
                      <span className="qv-sv-basis">|{i.toString(2).padStart(4, '0')}⟩</span>
                      <span className="qv-sv-complex">{re >= 0 ? '+' : ''}{re.toFixed(3)}{im >= 0 ? '+' : ''}{im.toFixed(3)}i</span>
                      <div className="qv-sv-prob-bar">
                        <div className="qv-sv-prob-fill" style={{ width: `${prob * 100}%` }} />
                      </div>
                      <span className="qv-sv-prob-val">{(prob * 100).toFixed(1)}%</span>
                    </div>
                  )
                })}
              </div>
            </div>
          </div>
        </div>
      )}

      {featureSpace && (
        <div className="feature-space-section">
          <h3><Zap size={20} /> Classical vs Quantum Feature Space</h3>
          <p>{featureSpace.description}</p>

          <div className="charts-grid">
            <div className="chart-panel">
              <h4>Classical RBF Space (PCA 2D)</h4>
              <p>{featureSpace.classical.method} — Separation: {featureSpace.classical.separation_score}</p>
              <ResponsiveContainer width="100%" height={300}>
                <ScatterChart>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e8eaf0" />
                  <XAxis dataKey="x" name="PC1" tick={{ fontSize: 11 }} />
                  <YAxis dataKey="y" name="PC2" tick={{ fontSize: 11 }} />
                  <Tooltip cursor={{ strokeDasharray: '3 3' }} />
                  <Legend />
                  <Scatter name="Normal" data={classicalData.filter(d => d.type === 'Normal')} fill="#36b9ab" opacity={0.7} />
                  <Scatter name="Fraud" data={classicalData.filter(d => d.type === 'Fraud')} fill="#d9435f" opacity={0.7} />
                  <Scatter name="Your Input" data={classicalData.filter(d => d.type === 'Your Input')} fill="#f5a623" shape="star" />
                </ScatterChart>
              </ResponsiveContainer>
            </div>

            <div className="chart-panel">
              <h4>Quantum Hilbert Space (Fidelity 2D)</h4>
              <p>{featureSpace.quantum.method} — Separation: {featureSpace.quantum.separation_score}</p>
              <ResponsiveContainer width="100%" height={300}>
                <ScatterChart>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e8eaf0" />
                  <XAxis dataKey="x" name="Q1" tick={{ fontSize: 11 }} />
                  <YAxis dataKey="y" name="Q2" tick={{ fontSize: 11 }} />
                  <Tooltip cursor={{ strokeDasharray: '3 3' }} />
                  <Legend />
                  <Scatter name="Normal" data={quantumData.filter(d => d.type === 'Normal')} fill="#36b9ab" opacity={0.7} />
                  <Scatter name="Fraud" data={quantumData.filter(d => d.type === 'Fraud')} fill="#d9435f" opacity={0.7} />
                </ScatterChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="comparison-bar">
            <div className="comp-item">
              <span className="comp-label">Classical Separation</span>
              <div className="comp-bar-bg"><div className="comp-bar-fill classical" style={{ width: `${Math.min(featureSpace.comparison.classical_separation * 100, 100)}%` }} /></div>
              <span className="comp-val">{featureSpace.comparison.classical_separation}</span>
            </div>
            <ArrowRight size={20} className="comp-arrow" />
            <div className="comp-item">
              <span className="comp-label">Quantum Separation</span>
              <div className="comp-bar-bg"><div className="comp-bar-fill quantum" style={{ width: `${Math.min(featureSpace.comparison.quantum_separation * 100, 100)}%` }} /></div>
              <span className="comp-val">{featureSpace.comparison.quantum_separation}</span>
            </div>
            <div className={`comp-advantage ${featureSpace.comparison.advantage >= 0 ? 'positive' : 'negative'}`}>
              Advantage: {featureSpace.comparison.advantage >= 0 ? '+' : ''}{featureSpace.comparison.advantage}
            </div>
          </div>

          <div className="features-used">
            <strong>Quantum Features:</strong>
            {featureSpace.features_used.map(f => <span key={f} className="feature-tag">{f}</span>)}
          </div>
        </div>
      )}
    </div>
  )
}
