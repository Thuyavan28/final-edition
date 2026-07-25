import { useState } from 'react'
import { AlertTriangle, CheckCircle2, Clock3, Fingerprint, ShieldCheck, Sparkles } from 'lucide-react'
import { api } from '../services/api'

const normalExample = { amount:1200, avg_daily_spend:2800, hour:15, trusted_device:true, distance_km:3, travel_time_hours:24, transactions_10min:1, transactions_1h:2, merchant_risk:0.15, failed_attempts:0, pin_attempts:1, session_risk:0.1, ip_risk:0.1, account_age_days:365, otp_status:'NOT_REQUIRED', biometric_status:'NOT_REQUIRED', customer_confirmation:'NOT_REQUESTED' }
const mediumExample = { ...normalExample, amount:4200, failed_attempts:3, pin_attempts:4, trusted_device:false, otp_status:'PENDING' }
const riskyExample = { amount:250000, avg_daily_spend:2800, hour:2, trusted_device:false, distance_km:2900, travel_time_hours:1, transactions_10min:8, transactions_1h:12, merchant_risk:0.9, failed_attempts:4, pin_attempts:5, session_risk:0.95, ip_risk:0.95, account_age_days:10, age_group:'26-35', income_bracket:'MIDDLE', account_type:'SAVINGS', otp_status:'FAILED', biometric_status:'FAILED', customer_confirmation:'NOT_REQUESTED' }

function Score({ label, value, skipped }) {
  const percent = Math.round((value || 0) * 100)
  return <div className="component-score"><span>{label}</span><strong>{skipped ? 'SKIPPED' : `${percent}%`}</strong><div><i style={{ width: skipped ? '0%' : `${percent}%` }} /></div></div>
}

export default function RiskAnalysisPage({ onScored }) {
  const [form, setForm] = useState(normalExample)
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const update = (key, value, type='number') => setForm(current => ({ ...current, [key]: type === 'number' ? Number(value) : value }))
  const submit = async event => {
    event.preventDefault(); setLoading(true); setError('')
    try { const scored = await api.score(form); setResult(scored); onScored?.() } catch (err) { setError(err.message) } finally { setLoading(false) }
  }
  const timingEntries = result ? Object.entries(result.pipeline_timings_ms) : []
  return <section className="demo-layout">
    <form className="panel score-form" onSubmit={submit}>
      <div className="form-header"><div><h2>Judge-controlled transaction simulator</h2><p>Change any signal and watch the complete decision path.</p></div><div><button type="button" className="secondary" onClick={() => setForm(normalExample)}>Normal</button><button type="button" className="secondary" onClick={() => setForm(mediumExample)}>OTP case</button><button type="button" className="secondary" onClick={() => setForm(riskyExample)}>Attack</button></div></div>
      <div className="form-grid">
        <label>Amount (₹)<input type="number" value={form.amount} onChange={e => update('amount', e.target.value)}/></label>
        <label>Average daily spend<input type="number" value={form.avg_daily_spend ?? ''} placeholder="Leave blank for cold start" onChange={e => setForm(current => ({...current, avg_daily_spend: e.target.value ? Number(e.target.value) : null}))}/></label>
        <label>Transaction hour<input type="number" min="0" max="23" value={form.hour} onChange={e => update('hour', e.target.value)}/></label>
        <label>Trusted device<select value={String(form.trusted_device)} onChange={e => update('trusted_device', e.target.value === 'true', 'raw')}><option value="true">Yes</option><option value="false">No</option></select></label>
        <label>Distance (km)<input type="number" value={form.distance_km} onChange={e => update('distance_km', e.target.value)}/></label>
        <label>Travel time (hours)<input type="number" step="0.1" value={form.travel_time_hours} onChange={e => update('travel_time_hours', e.target.value)}/></label>
        <label>Transactions / 10 min<input type="number" value={form.transactions_10min} onChange={e => update('transactions_10min', e.target.value)}/></label>
        <label>Transactions / hour<input type="number" value={form.transactions_1h} onChange={e => update('transactions_1h', e.target.value)}/></label>
        <label>Merchant risk<input type="number" min="0" max="1" step="0.01" value={form.merchant_risk} onChange={e => update('merchant_risk', e.target.value)}/></label>
        <label>Failed PIN attempts<input type="number" value={form.failed_attempts} onChange={e => update('failed_attempts', e.target.value)}/></label>
        <label>Total PIN attempts<input type="number" value={form.pin_attempts} onChange={e => update('pin_attempts', e.target.value)}/></label>
        <label>Account age (days)<input type="number" value={form.account_age_days} onChange={e => update('account_age_days', e.target.value)}/></label>
        <label>OTP status<select value={form.otp_status} onChange={e => update('otp_status', e.target.value, 'raw')}>{['NOT_REQUIRED','PENDING','VERIFIED','FAILED','TIMEOUT'].map(x=><option key={x}>{x}</option>)}</select></label>
        <label>Biometric status<select value={form.biometric_status} onChange={e => update('biometric_status', e.target.value, 'raw')}>{['NOT_REQUIRED','PENDING','VERIFIED','FAILED'].map(x=><option key={x}>{x}</option>)}</select></label>
        <label>Customer confirmation<select value={form.customer_confirmation} onChange={e => update('customer_confirmation', e.target.value, 'raw')}>{['NOT_REQUESTED','PENDING','CONFIRMED','DENIED','NO_RESPONSE'].map(x=><option key={x}>{x}</option>)}</select></label>
      </div>
      <button className="primary wide" disabled={loading}>{loading ? 'Running complete pipeline…' : 'Analyse transaction'}</button>{error && <p className="error-text">{error}</p>}
    </form>
    <article className="panel result-panel">
      {!result ? <div className="empty-state"><ShieldCheck size={52}/><h3>Ready for a live transaction</h3><p>The result will expose rules, features, model scores, learned fusion, quantum escalation, decision, report and case creation.</p></div> : <>
        <div className={`result-top ${result.risk_level.toLowerCase()}`}><div><span>Final fraud risk</span><strong>{Math.round(result.final_fraud_score*100)}%</strong><small>{result.fraud_type.replaceAll('_',' ')} · {(result.fraud_type_confidence*100).toFixed(0)}% type confidence</small></div>{result.actions.transaction_approved ? <CheckCircle2 size={34}/> : <AlertTriangle size={34}/>}</div>
        <div className="baseline-card"><strong>{result.baseline.source.replaceAll('_',' ')}</strong><span>₹{Number(result.baseline.avg_daily_spend).toLocaleString('en-IN')} baseline · {(result.baseline.confidence*100).toFixed(0)}% confidence</span></div>
        <div className="component-grid">
          <Score label="XGBoost" value={result.model_scores.xgboost}/><Score label="AutoEncoder" value={result.model_scores.autoencoder}/><Score label="Graph AI" value={result.model_scores.graph}/><Score label="Classical SVM" value={result.model_scores.classical_svm}/><Score label="Quantum QSVC" value={result.model_scores.quantum} skipped={!result.quantum_shadow.invoked}/><Score label="Rule risk" value={result.model_scores.rules}/>
        </div>
        <div className="decision-card"><span>Decision engine</span><strong>{result.decision.replaceAll('_',' ')}</strong><small>{result.fraud_status.replaceAll('_',' ')}</small></div>
        {result.required_authentication.length > 0 && <div className="auth-required"><Fingerprint size={17}/>Required: {result.required_authentication.join(' + ')}</div>}
        <div className={`shadow-card ${result.quantum_shadow.invoked ? 'invoked' : ''}`}><Sparkles size={18}/><div><strong>Quantum shadow {result.quantum_shadow.invoked ? 'invoked' : 'skipped'}</strong><span>{result.quantum_shadow.reason}</span></div></div>
        <div className="pipeline"><h3>Live pipeline timings</h3>{timingEntries.map(([stage, value]) => <div key={stage}><Clock3 size={14}/><span>{stage.replaceAll('_',' ')}</span><strong>{Number(value).toFixed(3)} ms</strong></div>)}</div>
        <div className="evidence"><h3>Triggered evidence</h3>{result.evidence.map(item => <div key={item.code}><AlertTriangle size={15}/><p><strong>{item.code.replaceAll('_',' ')}</strong><span>{item.message}</span></p></div>)}</div>
        <div className="report"><h3>Investigation report</h3><p>{result.investigation_report.summary}</p><small>{result.investigation_report.model_analysis}</small></div>
        {result.case && <div className="case-created">Case created: <strong>{result.case.case_id}</strong></div>}
      </>}
    </article>
  </section>
}
