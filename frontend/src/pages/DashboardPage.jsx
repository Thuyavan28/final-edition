import { Area, AreaChart, Bar, BarChart, CartesianGrid, Cell, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import StatCard from '../components/StatCard'

const money = value => new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 0 }).format(value || 0)
const number = value => new Intl.NumberFormat('en-IN').format(value || 0)
const palette = ['#2fba83', '#f5b942', '#f37745', '#d9435f']

export default function DashboardPage({ data }) {
  const summary = data.summary
  return <>
    <section className="hero-strip"><div><span>WINNING QUESTION</span><h2>How do we detect fraud in real time while keeping genuine users unblocked?</h2><p>Rule-first filtering, specialist AI models, quantum shadow validation, adaptive authentication and investigator feedback.</p></div><div className="metric-proof"><strong>{summary.f1}%</strong><span>Ensemble F1</span><small>{summary.false_positive_rate}% false-positive rate</small></div></section>
    <section className="stats-grid six">
      <StatCard label="Transactions analysed" value={number(summary.total_transactions)} note="Uploaded + controlled synthetic corpus" />
      <StatCard label="Fraud recall" value={`${summary.recall}%`} note="Untouched stratified test set" />
      <StatCard label="Precision" value={`${summary.precision}%`} note="Quality of fraud alerts" />
      <StatCard label="False positive rate" value={`${summary.false_positive_rate}%`} note="Genuine users incorrectly flagged" />
      <StatCard label="Amount protected" value={money(summary.amount_protected)} note="Dataset-level estimate" />
      <StatCard label="Decision latency" value={`${Number(summary.average_latency_ms).toFixed(2)} ms`} note="Local prototype telemetry" />
    </section>
    <section className="grid-two">
      <article className="panel chart-panel"><div className="panel-title"><h2>24-hour transaction trend</h2><p>Volume, labelled fraud and high-risk flags</p></div><div className="chart-box"><ResponsiveContainer width="100%" height="100%"><AreaChart data={data.trend}><CartesianGrid strokeDasharray="4 4" vertical={false}/><XAxis dataKey="time"/><YAxis/><Tooltip/><Area dataKey="total" stroke="#6658d3" fill="#ded9ff"/><Area dataKey="flagged" stroke="#d9435f" fill="#ffdce3"/></AreaChart></ResponsiveContainer></div></article>
      <article className="panel"><div className="panel-title"><h2>Risk distribution</h2><p>Policy tiers: approve, OTP, biometric, block</p></div><div className="donut-row"><div className="donut"><ResponsiveContainer width="100%" height="100%"><PieChart><Pie data={data.risk_distribution} dataKey="value" innerRadius={58} outerRadius={88}>{data.risk_distribution.map((item, i) => <Cell key={item.name} fill={palette[i]}/>)}</Pie><Tooltip/></PieChart></ResponsiveContainer></div><div className="legend">{data.risk_distribution.map((item, i) => <div key={item.name}><i style={{background: palette[i]}}/><span>{item.name}</span><strong>{number(item.value)}</strong></div>)}</div></div></article>
    </section>
    <section className="grid-two">
      <article className="panel"><div className="panel-title"><h2>Model comparison</h2><p>Individual models versus the final shadow ensemble</p></div><div className="chart-box compact"><ResponsiveContainer width="100%" height="100%"><BarChart data={data.model_performance}><CartesianGrid strokeDasharray="3 3" vertical={false}/><XAxis dataKey="name" interval={0} angle={-16} textAnchor="end" height={70}/><YAxis domain={[0,100]}/><Tooltip/><Bar dataKey="f1" fill="#6658d3" radius={[5,5,0,0]}/><Bar dataKey="recall" fill="#45bda3" radius={[5,5,0,0]}/></BarChart></ResponsiveContainer></div></article>
      <article className="panel"><div className="panel-title"><h2>Top fraud categories</h2><p>Classification layer for investigators</p></div><div className="fraud-type-list">{data.fraud_types.map(item => <div key={item.name}><span>{item.name.replaceAll('_',' ')}</span><strong>{number(item.value)}</strong><i style={{width: `${Math.min(100, item.value)}%`}}/></div>)}</div></article>
    </section>
    <section className="grid-two">
      <article className="panel"><div className="panel-title"><h2>Recent fraud alerts</h2><p>Operational cases created from high and critical decisions</p></div><div className="alert-list">{data.recent_alerts.map(item => <div className="alert-row" key={item.transaction_id}><div><strong>{item.transaction_id}</strong><span>{item.fraud_type.replaceAll('_',' ')} · {item.time}</span></div><div><b>{money(item.amount)}</b><em className={`badge ${item.risk_level.toLowerCase()}`}>{item.risk_level}</em></div></div>)}</div></article>
      <article className="panel"><div className="panel-title"><h2>Learned fusion weights</h2><p>Normalised absolute meta-learner coefficients</p></div><div className="weight-list">{Object.entries(data.fusion.full_weights).map(([name, value]) => <div key={name}><span>{name.replaceAll('_',' ')}</span><div><i style={{width:`${value*100}%`}}/></div><strong>{(value*100).toFixed(1)}%</strong></div>)}</div><p className="disclosure">QSVC is invoked only for ambiguous or very-high-value cases. Test invocation rate: {(data.fusion.shadow_invocation_rate*100).toFixed(1)}%.</p></article>
    </section>
  </>
}
