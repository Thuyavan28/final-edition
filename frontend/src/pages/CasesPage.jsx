import { useState } from 'react'
import { CheckCircle2, MessageSquarePlus, UserRoundCheck } from 'lucide-react'
import { api } from '../services/api'

export default function CasesPage({ cases, refresh }) {
  const [selected, setSelected] = useState(null)
  const [investigator, setInvestigator] = useState('Analyst Janani')
  const [note, setNote] = useState('')
  const update = async payload => {
    if (!selected) return
    await api.updateCase(selected.case_id, payload)
    await refresh()
    setSelected(current => ({ ...current, ...payload }))
    setNote('')
  }
  const label = async analystLabel => {
    if (!selected) return
    await api.feedback({ transaction_id: selected.transaction_id, label: analystLabel, analyst: investigator, notes: note })
    await update({ analyst_label: analystLabel, status: 'RESOLVED', note: note || `Marked ${analystLabel}` })
  }
  return <section className="case-layout">
    <article className="panel case-list"><div className="panel-title"><h2>Fraud investigation queue</h2><p>Assign, annotate, label and close alerts.</p></div>{cases.length === 0 ? <div className="empty-mini">Run a high-risk demo to create a case.</div> : cases.map(item => <button key={item.case_id} className={selected?.case_id === item.case_id ? 'selected' : ''} onClick={() => setSelected(item)}><div><strong>{item.case_id}</strong><span>{item.fraud_type.replaceAll('_',' ')} · {item.transaction_id}</span></div><div><em className={`badge ${item.risk_level.toLowerCase()}`}>{item.risk_level}</em><small>{item.status}</small></div></button>)}</article>
    <article className="panel case-detail">{!selected ? <div className="empty-state"><UserRoundCheck size={48}/><h3>Select an investigation case</h3><p>Case operations feed analyst labels back into the retraining queue.</p></div> : <>
      <div className="case-heading"><div><span>{selected.case_id}</span><h2>{selected.fraud_type.replaceAll('_',' ')}</h2><p>{selected.summary}</p></div><em className={`badge ${selected.risk_level.toLowerCase()}`}>{selected.risk_level}</em></div>
      <div className="case-kpis"><div><span>Fraud score</span><strong>{Math.round(selected.fraud_score*100)}%</strong></div><div><span>Status</span><strong>{selected.status}</strong></div><div><span>Analyst label</span><strong>{selected.analyst_label}</strong></div></div>
      <div className="case-actions"><label>Investigator<input value={investigator} onChange={e=>setInvestigator(e.target.value)}/></label><button onClick={() => update({ investigator, status:'INVESTIGATING' })}>Assign case</button></div>
      <div className="evidence"><h3>Evidence</h3>{selected.evidence.map(item => <div key={item.code}><CheckCircle2 size={15}/><p><strong>{item.code.replaceAll('_',' ')}</strong><span>{item.message}</span></p></div>)}</div>
      <label className="note-box">Investigator note<textarea value={note} onChange={e=>setNote(e.target.value)} placeholder="Record evidence, customer contact or decision rationale"/></label>
      <div className="case-buttons"><button className="secondary" onClick={() => update({ note, status:'INVESTIGATING' })}><MessageSquarePlus size={16}/>Add note</button><button className="good" onClick={() => label('TRUE_POSITIVE')}>True fraud</button><button className="warn" onClick={() => label('FALSE_POSITIVE')}>False positive</button><button onClick={() => update({ status:'CLOSED', note: note || 'Case closed' })}>Close</button></div>
      <div className="timeline-list"><h3>Case notes</h3>{selected.notes?.map((item,index)=><div key={index}><strong>{item.author}</strong><span>{new Date(item.created_at).toLocaleString()}</span><p>{item.note}</p></div>)}</div>
    </>}</article>
  </section>
}
