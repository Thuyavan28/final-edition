import { Activity, Atom, DatabaseZap, GitBranch, LayoutDashboard, Microscope, ShieldAlert, Zap, Eye } from 'lucide-react'

const items = [
  ['dashboard', LayoutDashboard, 'Overview'],
  ['simulator', Zap, 'Attack Simulator'],
  ['demo', Microscope, 'Live Demo'],
  ['transactions', Activity, 'Transactions'],
  ['cases', ShieldAlert, 'Cases'],
  ['models', Atom, 'Models'],
  ['quantum', Eye, 'Quantum Visual'],
  ['monitoring', DatabaseZap, 'Monitoring'],
  ['graph', GitBranch, 'Graph'],
]

export default function Sidebar({ active, onChange }) {
  return <aside className="sidebar">
    <div className="brand"><div>Q</div><span><strong>Quantum Bank</strong><small>Fraud Intelligence</small></span></div>
    <nav>{items.map(([key, Icon, label]) => <button key={key} className={active === key ? 'active' : ''} onClick={() => onChange(key)}><Icon size={18}/><span>{label}</span></button>)}</nav>
    <div className="engine-status"><i/><div><strong>Ultimate Edition v4</strong><span>SHAP, LLM, Simulator, Quantum Viz</span></div></div>
  </aside>
}
