import { useEffect, useState } from 'react'
import { AlertTriangle } from 'lucide-react'
import Sidebar from './components/Sidebar'
import DashboardPage from './pages/DashboardPage'
import RiskAnalysisPage from './pages/RiskAnalysisPage'
import TransactionsPage from './pages/TransactionsPage'
import ModelsPage from './pages/ModelsPage'
import GraphPage from './pages/GraphPage'
import CasesPage from './pages/CasesPage'
import MonitoringPage from './pages/MonitoringPage'
import FraudSimulator from './pages/FraudSimulator'
import QuantumVisualizer from './pages/QuantumVisualizer'
import { api } from './services/api'

export default function App() {
  const [active, setActive] = useState('dashboard')
  const [dashboard, setDashboard] = useState(null)
  const [architecture, setArchitecture] = useState(null)
  const [graph, setGraph] = useState(null)
  const [transactions, setTransactions] = useState([])
  const [cases, setCases] = useState([])
  const [monitoring, setMonitoring] = useState(null)
  const [search, setSearch] = useState('')
  const [risk, setRisk] = useState('')
  const [error, setError] = useState('')

  const refreshCore = () => Promise.all([api.dashboard(), api.architecture(), api.graph()])
    .then(([d, a, g]) => { setDashboard(d); setArchitecture(a); setGraph(g) })
    .catch(err => setError(err.message))

  useEffect(() => { refreshCore() }, [])
  useEffect(() => {
    if (active === 'transactions') api.transactions({ limit: 150, ...(search ? { search } : {}), ...(risk ? { risk } : {}) }).then(setTransactions).catch(err => setError(err.message))
    if (active === 'cases') api.cases().then(setCases).catch(err => setError(err.message))
    if (active === 'monitoring') Promise.all([api.drift(), api.latency(), api.compliance(), api.graphCache()]).then(([drift, latency, compliance, cache]) => setMonitoring({ drift, latency, compliance, cache })).catch(err => setError(err.message))
  }, [active, search, risk])

  const afterDemo = () => { refreshCore(); api.cases().then(setCases).catch(() => {}) }
  const refreshCases = () => api.cases().then(setCases)

  if (error) return <div className="fatal"><AlertTriangle/><h2>Backend connection failed</h2><p>{error}</p><code>Run run-backend.bat and open http://localhost:8000/docs</code></div>
  if (!dashboard || !architecture || !graph) return <div className="loading"><div/><strong>Loading trained fraud intelligence models</strong></div>

  const titles = {
    dashboard: 'Fraud intelligence command centre',
    simulator: 'Live fraud attack simulator',
    demo: 'Live explainable transaction pipeline',
    transactions: 'Transaction monitor',
    cases: 'Investigator case management',
    models: 'Model evidence and quantum benchmark',
    monitoring: 'Drift, latency and compliance controls',
    graph: 'Fraud relationship intelligence',
    quantum: 'Quantum feature space visualizer',
  }
  return <div className="app-shell"><Sidebar active={active} onChange={setActive}/><main>
    <header className="topbar"><div><span>Quantum Bank / Security Operations</span><h1>{titles[active]}</h1></div><button onClick={() => setActive('simulator')}>Run attack demo</button></header>
    <div className="content">
      {active === 'dashboard' && <DashboardPage data={dashboard}/>}
      {active === 'simulator' && <FraudSimulator onScored={afterDemo}/>}
      {active === 'demo' && <RiskAnalysisPage onScored={afterDemo}/>}
      {active === 'transactions' && <TransactionsPage rows={transactions} search={search} setSearch={setSearch} risk={risk} setRisk={setRisk}/>}
      {active === 'cases' && <CasesPage cases={cases} refresh={refreshCases}/>}
      {active === 'models' && <ModelsPage architecture={architecture} metrics={dashboard.metrics}/>}
      {active === 'monitoring' && <MonitoringPage data={monitoring}/>}
      {active === 'graph' && <GraphPage graph={graph}/>}
      {active === 'quantum' && <QuantumVisualizer/>}
    </div>
  </main></div>
}
