import { Activity, Database, LockKeyhole, RadioTower } from 'lucide-react'

export default function MonitoringPage({ data }) {
  if (!data) return <div className="loading-inline">Loading monitoring controls…</div>
  return <section className="models-page">
    <section className="stats-grid">
      <article className="stat-card"><RadioTower/><span>Drift status</span><strong>{data.drift.overall_status}</strong><small>Maximum PSI {data.drift.max_psi}</small></article>
      <article className="stat-card"><Activity/><span>Runtime requests</span><strong>{data.latency.runtime.requests}</strong><small>P95 {data.latency.runtime.p95_decision_latency_ms} ms</small></article>
      <article className="stat-card"><Database/><span>Graph cache</span><strong>{data.cache.backend}</strong><small>{data.cache.entities.users} users cached</small></article>
      <article className="stat-card"><LockKeyhole/><span>Compliance</span><strong>DESIGN ALIGNED</strong><small>Not a certification claim</small></article>
    </section>
    <section className="grid-two">
      <article className="panel"><div className="panel-title"><h2>Feature drift monitor</h2><p>Population Stability Index against the training baseline</p></div><div className="drift-list">{data.drift.features.map(item => <div key={item.feature}><span>{item.feature.replaceAll('_',' ')}</span><div><i style={{width:`${Math.min(100,item.psi*300)}%`}}/></div><strong>{item.psi} · {item.status}</strong></div>)}</div><p className="disclosure">{data.drift.note}</p></article>
      <article className="panel"><div className="panel-title"><h2>Latency controls</h2><p>Local measurements and production target budgets</p></div><div className="latency-list"><div><span>Classical local benchmark</span><strong>{data.latency.training_benchmark.measured_local_classical_ms_per_transaction.toFixed(3)} ms</strong></div><div><span>With quantum benchmark</span><strong>{data.latency.training_benchmark.measured_local_with_quantum_ms_per_transaction.toFixed(3)} ms</strong></div>{Object.entries(data.latency.training_benchmark.target_sla_ms).map(([key,value])=><div key={key}><span>{key.replaceAll('_',' ')}</span><strong>&lt; {value} ms</strong></div>)}</div><p className="disclosure">{data.latency.training_benchmark.disclosure}</p></article>
    </section>
    <article className="panel"><div className="panel-title"><h2>Security and regulatory design controls</h2><p>Claims are intentionally limited to prototype design alignment.</p></div><div className="control-grid">{data.compliance.controls.map(item => <div key={item.framework}><strong>{item.framework}</strong><p>{item.implementation}</p></div>)}</div><div className="warning-note">{data.compliance.disclaimer}</div></article>
  </section>
}
