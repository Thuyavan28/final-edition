import { useState, useEffect, useRef } from 'react';
import { BrowserRouter, Routes, Route, Navigate, useNavigate, useLocation, useParams } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import {
  BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, PieChart, Pie, Cell,
  LineChart, Line, CartesianGrid, Legend, RadarChart, Radar, PolarGrid,
  PolarAngleAxis, PolarRadiusAxis, AreaChart, Area
} from 'recharts';
import {
  LayoutDashboard, ArrowUpDown, Users, ShieldAlert, BarChart3, Activity, LogOut,
  Bell, Eye, AlertTriangle, CheckCircle, XCircle, Clock, Lock, Unlock, Ban,
  TrendingUp, TrendingDown, Wifi, Database, Cpu, Loader2,
  ChevronLeft, ChevronRight, FileSearch, Zap, Brain, Fingerprint, ShieldCheck, MessageSquare, Target, ClipboardList
} from 'lucide-react';
import { authAPI, adminAPI } from './services/api';

const fmt = (n) => new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 0 }).format(n);
const pageVariants = { initial: { opacity: 0, y: 12 }, animate: { opacity: 1, y: 0 }, exit: { opacity: 0, y: -12 } };

function SkeletonCard({ className = '' }) {
  return (
    <div className={`relative overflow-hidden rounded-2xl bg-white/[0.03] border border-white/[0.08] ${className}`}>
      <div className="animate-pulse p-5 space-y-3">
        <div className="h-4 bg-white/10 rounded w-1/3" />
        <div className="h-8 bg-white/10 rounded w-2/3" />
        <div className="h-3 bg-white/10 rounded w-1/2" />
      </div>
      <div className="absolute inset-0 -translate-x-full animate-[shimmer_2s_infinite] bg-gradient-to-r from-transparent via-white/[0.04] to-transparent" />
    </div>
  );
}

function SkeletonTable({ rows = 5, cols = 6 }) {
  return (
    <div className="space-y-2">
      {Array.from({ length: rows }).map((_, i) => (
        <div key={i} className="relative overflow-hidden rounded-xl bg-white/[0.03] border border-white/[0.06] p-3">
          <div className="animate-pulse flex items-center gap-4">
            {Array.from({ length: cols }).map((_, j) => (
              <div key={j} className={`h-3 bg-white/10 rounded ${j === 0 ? 'w-20' : j === cols - 1 ? 'w-16' : 'flex-1'}`} />
            ))}
          </div>
          <div className="absolute inset-0 -translate-x-full animate-[shimmer_2s_infinite] bg-gradient-to-r from-transparent via-white/[0.04] to-transparent" />
        </div>
      ))}
    </div>
  );
}

function SkeletonChart({ height = 250 }) {
  return (
    <div className="relative overflow-hidden rounded-2xl bg-white/[0.03] border border-white/[0.08] p-5">
      <div className="animate-pulse space-y-3">
        <div className="h-4 bg-white/10 rounded w-1/4" />
        <div className="bg-white/5 rounded-xl" style={{ height }} />
      </div>
      <div className="absolute inset-0 -translate-x-full animate-[shimmer_2s_infinite] bg-gradient-to-r from-transparent via-white/[0.04] to-transparent" />
    </div>
  );
}

function Spinner({ text = 'Loading...' }) {
  return (
    <div className="flex flex-col items-center justify-center py-20 gap-4">
      <div className="relative">
        <div className="w-10 h-10 rounded-full border-2 border-blue-500/30 border-t-blue-500 animate-spin" />
        <div className="absolute inset-0 w-10 h-10 rounded-full border-2 border-purple-500/20 border-b-purple-500 animate-spin" style={{ animationDirection: 'reverse', animationDuration: '1.5s' }} />
      </div>
      <p className="text-gray-400 text-sm">{text}</p>
    </div>
  );
}

const decisionColors = {
  APPROVE: 'bg-green-500/20 text-green-400 border border-green-500/30',
  REQUIRE_OTP: 'bg-yellow-500/20 text-yellow-400 border border-yellow-500/30',
  OTP_REQUIRED: 'bg-yellow-500/20 text-yellow-400 border border-yellow-500/30',
  REQUIRE_BIOMETRIC: 'bg-orange-500/20 text-orange-400 border border-orange-500/30',
  BIOMETRIC_REQUIRED: 'bg-orange-500/20 text-orange-400 border border-orange-500/30',
  BLOCK_AND_FREEZE: 'bg-red-500/20 text-red-400 border border-red-500/30',
  FRAUD_BLOCKED: 'bg-red-500/20 text-red-400 border border-red-500/30',
  PENDING_OTP: 'bg-yellow-500/20 text-yellow-400 border border-yellow-500/30',
  PENDING_BIOMETRIC: 'bg-orange-500/20 text-orange-400 border border-orange-500/30',
  COMPLETED: 'bg-green-500/20 text-green-400 border border-green-500/30',
};
const rowBg = {
  APPROVE: 'bg-green-500/[0.03]', COMPLETED: 'bg-green-500/[0.03]',
  REQUIRE_OTP: 'bg-yellow-500/[0.03]', OTP_REQUIRED: 'bg-yellow-500/[0.03]',
  REQUIRE_BIOMETRIC: 'bg-orange-500/[0.03]', BIOMETRIC_REQUIRED: 'bg-orange-500/[0.03]',
  BLOCK_AND_FREEZE: 'bg-red-500/[0.03]', FRAUD_BLOCKED: 'bg-red-500/[0.03]',
};
const PIE_COLORS = ['#10b981', '#f59e0b', '#f97316', '#ef4444', '#8b5cf6', '#06b6d4'];
const tooltipStyle = { contentStyle: { background: 'rgba(15,23,42,0.95)', border: '1px solid rgba(255,255,255,0.1)', borderRadius: 12, color: '#fff', fontSize: 12 } };

function parseLLMReport(llmReport) {
  if (!llmReport) return null;
  if (typeof llmReport === 'object') return llmReport;
  try { return JSON.parse(llmReport); } catch {}
  try { const m = llmReport.match(/\{[\s\S]*\}/); if (m) return JSON.parse(m[0]); } catch {}
  return null;
}

function RiskBadge({ score }) {
  const pct = ((score || 0) * 100).toFixed(1);
  const c = score > 0.7 ? 'text-red-400 bg-red-500/15 border-red-500/30' : score > 0.3 ? 'text-yellow-400 bg-yellow-500/15 border-yellow-500/30' : 'text-green-400 bg-green-500/15 border-green-500/30';
  return <span className={`px-2 py-0.5 rounded-lg text-xs font-medium border ${c}`}>{pct}%</span>;
}

function AdminLogin({ onLogin }) {
  const [email, setEmail] = useState('admin@quantumbank.com');
  const [password, setPassword] = useState('admin123');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const nav = useNavigate();
  const handleSubmit = async (e) => {
    e.preventDefault(); setLoading(true); setError('');
    try { const { data } = await authAPI.login({ email, password }); onLogin(data.access_token, data.admin); nav('/dashboard'); }
    catch (err) { setError(err.response?.data?.detail || 'Login failed'); }
    finally { setLoading(false); }
  };
  return (
    <div className="min-h-screen bg-[#050816] flex items-center justify-center p-4 relative overflow-hidden">
      <div className="absolute inset-0 overflow-hidden pointer-events-none">
        <div className="absolute top-1/3 left-1/4 w-96 h-96 bg-blue-500/8 rounded-full blur-[120px] animate-pulse" />
        <div className="absolute bottom-1/3 right-1/4 w-96 h-96 bg-purple-500/8 rounded-full blur-[120px] animate-pulse" style={{ animationDelay: '1s' }} />
      </div>
      <motion.div initial={{ opacity: 0, scale: 0.95 }} animate={{ opacity: 1, scale: 1 }} className="w-full max-w-sm relative z-10">
        <div className="text-center mb-8">
          <motion.div initial={{ scale: 0 }} animate={{ scale: 1 }} transition={{ type: 'spring', duration: 0.8 }}
            className="w-16 h-16 rounded-2xl bg-gradient-to-br from-blue-500 via-purple-500 to-indigo-600 flex items-center justify-center mx-auto shadow-lg shadow-purple-500/25">
            <span className="text-white text-xl font-bold">QB</span>
          </motion.div>
          <h1 className="text-white text-2xl font-bold mt-4 tracking-tight">Admin Portal</h1>
          <p className="text-gray-500 text-sm mt-1">Quantum Bank Control Centre</p>
        </div>
        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="text-gray-400 text-xs block mb-1.5 font-medium">Email</label>
            <input type="email" value={email} onChange={e => setEmail(e.target.value)} className="w-full bg-white/[0.03] border border-white/[0.08] rounded-xl px-4 py-3 text-white text-sm focus:outline-none focus:border-blue-500/50 transition-all" />
          </div>
          <div>
            <label className="text-gray-400 text-xs block mb-1.5 font-medium">Password</label>
            <input type="password" value={password} onChange={e => setPassword(e.target.value)} className="w-full bg-white/[0.03] border border-white/[0.08] rounded-xl px-4 py-3 text-white text-sm focus:outline-none focus:border-blue-500/50 transition-all" />
          </div>
          {error && <p className="text-red-400 text-sm bg-red-500/10 border border-red-500/20 rounded-lg px-3 py-2">{error}</p>}
          <button type="submit" disabled={loading} className="w-full py-3 rounded-xl bg-gradient-to-r from-blue-500 to-purple-600 text-white font-semibold text-sm disabled:opacity-50 hover:shadow-lg hover:shadow-purple-500/25 transition-all">
            {loading ? <span className="flex items-center justify-center gap-2"><Loader2 className="w-4 h-4 animate-spin" /> Signing in...</span> : 'Sign In'}
          </button>
        </form>
        <p className="text-gray-600 text-xs text-center mt-4">Demo: admin@quantumbank.com / admin123</p>
      </motion.div>
    </div>
  );
}

function Sidebar({ admin, onLogout, collapsed, onToggle }) {
  const location = useLocation();
  const nav = useNavigate();
  const items = [
    { icon: LayoutDashboard, label: 'Dashboard', path: '/dashboard' },
    { icon: ArrowUpDown, label: 'Transactions', path: '/transactions' },
    { icon: Users, label: 'Customers', path: '/customers' },
    { icon: ShieldAlert, label: 'Fraud Cases', path: '/cases' },
    { icon: FileSearch, label: 'Investigations', path: '/investigations' },
    { icon: BarChart3, label: 'Analytics', path: '/analytics' },
    { icon: Activity, label: 'System Health', path: '/health' },
    { icon: ClipboardList, label: 'Audit Logs', path: '/audit-logs' },
  ];
  return (
    <motion.div animate={{ width: collapsed ? 72 : 256 }} transition={{ duration: 0.2 }} className="h-screen bg-[#080c15] border-r border-white/[0.06] flex flex-col fixed left-0 top-0 z-30">
      <div className="p-4 border-b border-white/[0.06] flex items-center gap-3">
        <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-blue-500 to-purple-600 flex items-center justify-center flex-shrink-0 shadow-lg shadow-purple-500/20">
          <span className="text-white text-sm font-bold">QB</span>
        </div>
        {!collapsed && <div><p className="text-white text-sm font-bold tracking-tight">Quantum Bank</p><p className="text-gray-500 text-[10px]">Admin Portal</p></div>}
      </div>
      <nav className="flex-1 p-2.5 space-y-0.5 mt-2">
        {items.map(item => {
          const active = location.pathname === item.path || (item.path !== '/dashboard' && location.pathname.startsWith(item.path));
          return (
            <button key={item.path} onClick={() => nav(item.path)}
              className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm transition-all ${active ? 'bg-blue-500/15 text-blue-400 shadow-sm shadow-blue-500/10' : 'text-gray-400 hover:bg-white/[0.04] hover:text-white'} ${collapsed ? 'justify-center' : ''}`}>
              <item.icon className="w-[18px] h-[18px] flex-shrink-0" />
              {!collapsed && <span className="font-medium">{item.label}</span>}
            </button>
          );
        })}
      </nav>
      <div className="p-2.5 border-t border-white/[0.06]">
        {!collapsed && (
          <div className="flex items-center gap-3 px-3 py-2 mb-2">
            <div className="w-8 h-8 rounded-full bg-gradient-to-br from-blue-500 to-purple-600 flex items-center justify-center flex-shrink-0">
              <span className="text-white text-xs font-bold">{admin?.full_name?.[0] || 'A'}</span>
            </div>
            <div className="flex-1 min-w-0">
              <p className="text-white text-sm truncate font-medium">{admin?.full_name || 'Admin'}</p>
              <p className="text-gray-500 text-[10px] truncate">{admin?.role || 'SUPER_ADMIN'}</p>
            </div>
          </div>
        )}
        <div className="flex items-center gap-2">
          <button onClick={onToggle} className="flex-1 flex items-center justify-center gap-2 px-3 py-2 rounded-xl bg-white/[0.03] border border-white/[0.06] text-gray-400 hover:text-white hover:bg-white/[0.06] transition text-xs">
            {collapsed ? <ChevronRight className="w-3.5 h-3.5" /> : <><ChevronLeft className="w-3.5 h-3.5" /> <span>Collapse</span></>}
          </button>
          {!collapsed && (
            <button onClick={onLogout} className="px-3 py-2 rounded-xl bg-red-500/10 border border-red-500/20 text-red-400 hover:bg-red-500/20 transition text-xs flex items-center gap-1.5">
              <LogOut className="w-3.5 h-3.5" /> Logout
            </button>
          )}
        </div>
      </div>
    </motion.div>
  );
}

function AdminLayout({ admin, onLogout, children }) {
  const [collapsed, setCollapsed] = useState(false);
  return (
    <div className="min-h-screen bg-[#050816]">
      <Sidebar admin={admin} onLogout={onLogout} collapsed={collapsed} onToggle={() => setCollapsed(c => !c)} />
      <motion.div animate={{ marginLeft: collapsed ? 72 : 256 }} transition={{ duration: 0.2 }} className="min-h-screen p-6">{children}</motion.div>
    </div>
  );
}

function KPI({ icon: Icon, label, value, trend, color = 'text-white', delay = 0 }) {
  return (
    <motion.div initial={{ opacity: 0, y: 15 }} animate={{ opacity: 1, y: 0 }} transition={{ delay }} className="backdrop-blur-xl bg-white/[0.03] border border-white/[0.08] rounded-2xl p-4 hover:border-white/[0.12] transition-colors">
      <div className="flex items-center justify-between mb-3">
        <div className="w-9 h-9 rounded-xl bg-white/[0.05] flex items-center justify-center"><Icon className="w-4 h-4 text-gray-400" /></div>
        {trend !== undefined && (
          <span className={`text-[10px] font-medium flex items-center gap-0.5 px-1.5 py-0.5 rounded-md ${trend >= 0 ? 'text-green-400 bg-green-500/10' : 'text-red-400 bg-red-500/10'}`}>
            {trend >= 0 ? <TrendingUp className="w-2.5 h-2.5" /> : <TrendingDown className="w-2.5 h-2.5" />}{Math.abs(trend)}%
          </span>
        )}
      </div>
      <p className={`text-2xl font-bold tracking-tight ${color}`}>{value}</p>
      <p className="text-gray-500 text-xs mt-1">{label}</p>
    </motion.div>
  );
}

function StructuredAIReport({ llmReport }) {
  const report = parseLLMReport(llmReport);
  if (!report) {
    if (!llmReport) return null;
    return (
      <div className="backdrop-blur-xl bg-white/[0.03] border border-white/[0.08] rounded-2xl p-5">
        <div className="flex items-center gap-2 mb-3"><Brain className="w-4 h-4 text-purple-400" /><h3 className="text-white font-semibold text-sm">AI Investigation Report</h3></div>
        <div className="bg-white/[0.03] rounded-xl p-4"><p className="text-gray-300 text-sm leading-relaxed whitespace-pre-wrap">{llmReport}</p></div>
      </div>
    );
  }
  const riskColor = report.risk_level === 'CRITICAL' ? 'text-red-400 bg-red-500/15 border-red-500/30' : report.risk_level === 'HIGH' ? 'text-orange-400 bg-orange-500/15 border-orange-500/30' : report.risk_level === 'MEDIUM' ? 'text-yellow-400 bg-yellow-500/15 border-yellow-500/30' : 'text-green-400 bg-green-500/15 border-green-500/30';
  return (
    <div className="backdrop-blur-xl bg-white/[0.03] border border-white/[0.08] rounded-2xl p-5">
      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center gap-2"><Brain className="w-4 h-4 text-purple-400" /><h3 className="text-white font-semibold text-sm">AI Investigation Report</h3></div>
        <div className="flex items-center gap-2">
          {report.risk_level && <span className={`px-2 py-0.5 rounded-lg text-xs font-medium border ${riskColor}`}>{report.risk_level}</span>}
          {report.confidence_score !== undefined && <span className="text-gray-400 text-xs">Confidence: {(report.confidence_score * 100).toFixed(0)}%</span>}
        </div>
      </div>
      {report.executive_summary && <div className="bg-blue-500/5 border border-blue-500/15 rounded-xl p-4 mb-4"><p className="text-blue-400 text-xs font-medium mb-1">Executive Summary</p><p className="text-gray-300 text-sm leading-relaxed">{report.executive_summary}</p></div>}
      {report.risk_scores?.length > 0 && (
        <div className="mb-4">
          <p className="text-gray-400 text-xs font-medium mb-2">Risk Factor Scores</p>
          <div className="grid grid-cols-2 gap-2">
            {report.risk_scores.map((rs, i) => (
              <div key={i} className="bg-white/[0.03] rounded-xl p-3">
                <div className="flex items-center justify-between mb-1.5">
                  <span className="text-gray-400 text-xs">{rs.factor || rs.category || 'Unknown'}</span>
                  <span className={`text-xs font-medium ${(rs.score || 0) > 0.7 ? 'text-red-400' : (rs.score || 0) > 0.3 ? 'text-yellow-400' : 'text-green-400'}`}>{((rs.score || 0) * 100).toFixed(0)}%</span>
                </div>
                <div className="w-full bg-white/10 rounded-full h-1.5"><div className={`h-1.5 rounded-full ${(rs.score || 0) > 0.7 ? 'bg-red-500' : (rs.score || 0) > 0.3 ? 'bg-yellow-500' : 'bg-green-500'}`} style={{ width: `${Math.min((rs.score || 0) * 100, 100)}%` }} /></div>
                {rs.reason && <p className="text-gray-500 text-[10px] mt-1">{rs.reason}</p>}
              </div>
            ))}
          </div>
        </div>
      )}
      {report.ai_explanation && <div className="mb-4"><p className="text-gray-400 text-xs font-medium mb-2">AI Analysis</p><p className="text-gray-300 text-sm leading-relaxed bg-white/[0.02] rounded-xl p-4 border border-white/[0.05]">{report.ai_explanation}</p></div>}
      {report.recommended_actions?.length > 0 && (
        <div className="mb-4">
          <p className="text-gray-400 text-xs font-medium mb-2">Recommended Actions</p>
          <div className="space-y-1.5">
            {report.recommended_actions.map((action, i) => (
              <div key={i} className="flex items-start gap-2 p-2.5 bg-yellow-500/5 border border-yellow-500/10 rounded-xl">
                <Zap className="w-3 h-3 text-yellow-400 mt-0.5 flex-shrink-0" />
                <span className="text-gray-300 text-xs">{typeof action === 'string' ? action : action.action || action.description || JSON.stringify(action)}</span>
              </div>
            ))}
          </div>
        </div>
      )}
      {report.investigation_timeline?.length > 0 && (
        <div>
          <p className="text-gray-400 text-xs font-medium mb-2">Investigation Timeline</p>
          <div className="space-y-2">
            {report.investigation_timeline.map((step, i) => (
              <div key={i} className="flex items-start gap-3 p-3 bg-white/[0.02] rounded-xl border border-white/[0.05]">
                <div className="w-5 h-5 rounded-full bg-blue-500/20 flex items-center justify-center flex-shrink-0 mt-0.5"><span className="text-blue-400 text-[10px] font-bold">{i + 1}</span></div>
                <div><p className="text-white text-xs font-medium">{step.phase || step.step || `Step ${i + 1}`}</p><p className="text-gray-400 text-[10px] mt-0.5">{step.description || step.detail || ''}</p></div>
              </div>
            ))}
          </div>
        </div>
      )}
      <p className="text-gray-600 text-[10px] mt-3 text-right">Generated by Mistral 7B via OpenRouter</p>
    </div>
  );
}

function LiveDashboard() {
  const [stats, setStats] = useState(null);
  const [transactions, setTransactions] = useState([]);
  const [analytics, setAnalytics] = useState(null);
  const [heatmap, setHeatmap] = useState(null);
  const [modelConf, setModelConf] = useState(null);
  const [loading, setLoading] = useState(true);
  const [wsConnected, setWsConnected] = useState(false);
  const wsRef = useRef(null);
  const nav = useNavigate();

  useEffect(() => {
    Promise.allSettled([adminAPI.getStats(), adminAPI.getTransactions({ limit: 50 }), adminAPI.getAnalytics(), adminAPI.getAnalyticsHeatmap(), adminAPI.getModelConfidence()])
      .then(([s, t, a, h, m]) => {
        if (s.status === 'fulfilled') setStats(s.value.data);
        if (t.status === 'fulfilled') setTransactions(t.value.data.transactions || []);
        if (a.status === 'fulfilled') setAnalytics(a.value.data);
        if (h.status === 'fulfilled') setHeatmap(h.value.data);
        if (m.status === 'fulfilled') setModelConf(m.value.data);
      })
      .catch(console.error).finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    const connect = () => {
      try {
        const ws = new WebSocket('ws://localhost:8000/ws/admin');
        ws.onopen = () => setWsConnected(true);
        ws.onclose = () => { setWsConnected(false); setTimeout(connect, 3000); };
        ws.onmessage = (e) => { try { const d = JSON.parse(e.data); if (d.event === 'new_transaction' || d.event === 'transaction_update') { setTransactions(prev => { const i = prev.findIndex(t => t.transaction_id === d.transaction_id); if (i >= 0) { const u = [...prev]; u[i] = { ...u[i], ...d }; return u; } return [{ ...d, id: d.transaction_id }, ...prev].slice(0, 50); }); } } catch {} };
        wsRef.current = ws;
      } catch {}
    };
    connect();
    return () => { if (wsRef.current) wsRef.current.close(); };
  }, []);

  if (loading) return <div><div className="h-8 w-48 bg-white/5 rounded-lg animate-pulse mb-6" /><div className="grid grid-cols-4 gap-4 mb-6">{Array.from({ length: 8 }).map((_, i) => <SkeletonCard key={i} />)}</div><SkeletonChart height={400} /></div>;
  if (!stats) return null;

  const kpis = [
    { icon: Users, label: 'Total Customers', value: stats.total_customers, trend: 5 },
    { icon: ArrowUpDown, label: 'Today Transactions', value: stats.today_transactions, trend: stats.transaction_trend },
    { icon: CheckCircle, label: 'Normal', value: stats.normal_transactions, color: 'text-green-400' },
    { icon: ShieldAlert, label: 'Suspicious', value: stats.suspicious_transactions, color: 'text-yellow-400' },
    { icon: XCircle, label: 'Fraud Blocked', value: stats.fraud_blocked, color: 'text-red-400' },
    { icon: Lock, label: 'Frozen Accounts', value: stats.frozen_accounts, color: 'text-red-400' },
    { icon: Clock, label: 'Pending OTP', value: stats.pending_otp, color: 'text-yellow-400' },
    { icon: TrendingUp, label: 'Revenue', value: fmt(stats.today_revenue), color: 'text-green-400' },
  ];
  const pieData = analytics?.decision_counts ? Object.entries(analytics.decision_counts).map(([k, v]) => ({ name: k.replace(/_/g, ' '), value: v })) : [];
  const fraudCategories = analytics?.category_counts ? Object.entries(analytics.category_counts).filter(([k]) => k !== 'NO_FRAUD').map(([k, v]) => ({ name: k.replace(/_/g, ' '), count: v })).sort((a, b) => b.count - a.count) : [];
  const dailyData = analytics?.daily_stats ? Object.entries(analytics.daily_stats).map(([date, v]) => ({ date: date.slice(5), total: v.total, fraud: v.fraud, normal: v.normal })) : [];
  const modelConfData = modelConf?.model_confidence || modelConf?.models || {};
  const modelBarData = Object.entries(modelConfData).map(([name, data]) => ({ name: name.replace(/_/g, ' ').trim(), avg: ((data.mean || data.avg_score || 0) * 100).toFixed(1), max: ((data.max || data.max_score || 0) * 100).toFixed(1) }));

  return (
    <motion.div variants={pageVariants} initial="initial" animate="animate">
      <div className="flex items-center justify-between mb-6">
        <div><h1 className="text-white text-2xl font-bold tracking-tight">Live Dashboard</h1><p className="text-gray-500 text-xs mt-0.5">Real-time fraud detection overview</p></div>
        <div className="flex items-center gap-2 px-3 py-1.5 rounded-xl bg-white/[0.03] border border-white/[0.08]">
          <div className={`w-2 h-2 rounded-full ${wsConnected ? 'bg-green-500 animate-pulse' : 'bg-red-500'}`} />
          <span className="text-gray-400 text-xs font-medium">{wsConnected ? 'LIVE' : 'OFFLINE'}</span>
        </div>
      </div>
      <div className="grid grid-cols-4 gap-4 mb-6">{kpis.map((kpi, i) => <KPI key={i} {...kpi} delay={i * 0.03} />)}</div>
      <div className="backdrop-blur-xl bg-white/[0.03] border border-white/[0.08] rounded-2xl overflow-hidden mb-6">
        <div className="p-4 border-b border-white/[0.06] flex items-center gap-2">
          <div className="w-2 h-2 rounded-full bg-green-500 animate-pulse" />
          <h2 className="text-white font-semibold text-sm">Live Transactions</h2>
          <span className="text-gray-500 text-xs ml-auto">{transactions.length} recent</span>
        </div>
        <div className="overflow-x-auto max-h-[400px] overflow-y-auto">
          <table className="w-full text-sm">
            <thead className="sticky top-0 bg-[#080c15]"><tr className="text-gray-500 text-[10px] uppercase tracking-wider">
              <th className="text-left p-3">Time</th><th className="text-left p-3">ID</th><th className="text-left p-3">Customer</th><th className="text-right p-3">Amount</th><th className="text-left p-3">Merchant</th><th className="text-center p-3">Risk</th><th className="text-center p-3">Decision</th><th className="text-center p-3">Action</th>
            </tr></thead>
            <tbody><AnimatePresence>{transactions.map((tx, i) => (
              <motion.tr key={tx.transaction_id || tx.id || i} initial={{ opacity: 0, x: -20 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: i < 10 ? i * 0.02 : 0 }} className={`border-t border-white/[0.04] ${rowBg[tx.decision] || rowBg[tx.status] || ''} hover:bg-white/[0.03] transition-colors`}>
                <td className="p-3 text-gray-400 text-xs">{tx.initiated_at ? new Date(tx.initiated_at).toLocaleTimeString('en-IN') : ''}</td>
                <td className="p-3 text-white text-xs font-mono">{tx.transaction_id}</td>
                <td className="p-3 text-white text-xs">{tx.customer_name}</td>
                <td className="p-3 text-right text-white text-xs font-semibold">{tx.amount ? fmt(tx.amount) : ''}</td>
                <td className="p-3 text-gray-300 text-xs">{tx.merchant_name || ''}</td>
                <td className="p-3"><RiskBadge score={tx.final_risk_score} /></td>
                <td className="p-3 text-center"><span className={`px-2 py-1 rounded-lg text-[10px] font-medium ${decisionColors[tx.decision] || 'bg-gray-500/20 text-gray-400 border border-gray-500/30'}`}>{(tx.decision || 'PENDING').replace(/_/g, ' ')}</span></td>
                <td className="p-3 text-center"><button onClick={() => nav(`/transaction/${tx.transaction_id}`)} className="text-blue-400 hover:text-blue-300 text-xs flex items-center gap-1 mx-auto px-2 py-1 rounded-lg hover:bg-blue-500/10 transition"><Eye className="w-3 h-3" /> View</button></td>
              </motion.tr>
            ))}</AnimatePresence></tbody>
          </table>
        </div>
        {transactions.length === 0 && <p className="text-gray-500 text-center py-8 text-sm">No transactions yet</p>}
      </div>
      <div className="grid grid-cols-4 gap-4 mb-6">
        <div className="col-span-1 backdrop-blur-xl bg-white/[0.03] border border-white/[0.08] rounded-2xl p-5">
          <h3 className="text-white font-semibold text-sm mb-3">Decision Distribution</h3>
          <ResponsiveContainer width="100%" height={200}><PieChart><Pie data={pieData} cx="50%" cy="50%" outerRadius={70} innerRadius={40} dataKey="value" paddingAngle={2}>{pieData.map((_, i) => <Cell key={i} fill={PIE_COLORS[i % PIE_COLORS.length]} />)}</Pie><Tooltip {...tooltipStyle} /></PieChart></ResponsiveContainer>
          <div className="flex flex-wrap gap-2 mt-2">{pieData.map((d, i) => <div key={i} className="flex items-center gap-1.5"><div className="w-2 h-2 rounded-full" style={{ background: PIE_COLORS[i % PIE_COLORS.length] }} /><span className="text-gray-400 text-[10px]">{d.name}</span></div>)}</div>
        </div>
        <div className="col-span-1 backdrop-blur-xl bg-white/[0.03] border border-white/[0.08] rounded-2xl p-5">
          <h3 className="text-white font-semibold text-sm mb-3">Fraud Categories</h3>
          <div className="space-y-2.5 max-h-[240px] overflow-y-auto">
            {fraudCategories.length > 0 ? fraudCategories.map((cat, i) => (
              <div key={i}><div className="flex items-center justify-between mb-1"><span className="text-gray-400 text-[10px] truncate w-24">{cat.name}</span><span className="text-white text-[10px] font-medium">{cat.count}</span></div>
              <div className="w-full bg-white/[0.05] rounded-full h-1.5"><div className="bg-gradient-to-r from-red-500 to-orange-500 h-1.5 rounded-full" style={{ width: `${(cat.count / Math.max(...fraudCategories.map(c => c.count), 1)) * 100}%` }} /></div></div>
            )) : <p className="text-gray-500 text-xs">No fraud detected</p>}
          </div>
        </div>
        <div className="col-span-2 backdrop-blur-xl bg-white/[0.03] border border-white/[0.08] rounded-2xl p-5">
          <h3 className="text-white font-semibold text-sm mb-3">Daily Transaction & Fraud Trend</h3>
          <ResponsiveContainer width="100%" height={220}><AreaChart data={dailyData}>
            <defs><linearGradient id="gradT" x1="0" y1="0" x2="0" y2="1"><stop offset="5%" stopColor="#3b82f6" stopOpacity={0.3} /><stop offset="95%" stopColor="#3b82f6" stopOpacity={0} /></linearGradient><linearGradient id="gradF" x1="0" y1="0" x2="0" y2="1"><stop offset="5%" stopColor="#ef4444" stopOpacity={0.3} /><stop offset="95%" stopColor="#ef4444" stopOpacity={0} /></linearGradient></defs>
            <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" /><XAxis dataKey="date" tick={{ fill: '#6b7280', fontSize: 10 }} axisLine={false} tickLine={false} /><YAxis tick={{ fill: '#6b7280', fontSize: 10 }} axisLine={false} tickLine={false} /><Tooltip {...tooltipStyle} />
            <Area type="monotone" dataKey="total" stroke="#3b82f6" fill="url(#gradT)" name="Total" strokeWidth={2} /><Area type="monotone" dataKey="fraud" stroke="#ef4444" fill="url(#gradF)" name="Fraud" strokeWidth={2} />
          </AreaChart></ResponsiveContainer>
        </div>
      </div>
      <div className="grid grid-cols-2 gap-4">
        {heatmap?.heatmap && <div className="backdrop-blur-xl bg-white/[0.03] border border-white/[0.08] rounded-2xl p-5">
          <h3 className="text-white font-semibold text-sm mb-3">Fraud Heatmap (Hour x Day)</h3>
          <div className="min-w-[400px]">
            <div className="flex gap-0.5 mb-1 ml-10">{Array.from({ length: 24 }).map((_, h) => <div key={h} className="flex-1 text-center text-[8px] text-gray-500">{h}</div>)}</div>
            {['Mon','Tue','Wed','Thu','Fri','Sat','Sun'].map((day, d) => (
              <div key={day} className="flex gap-0.5 mb-0.5">
                <span className="w-10 text-[9px] text-gray-500 flex items-center">{day}</span>
                {Array.from({ length: 24 }).map((_, h) => { const val = heatmap.heatmap[day]?.[h] || heatmap.heatmap[day]?.[String(h)] || 0; const maxVal = Math.max(...Object.values(heatmap.heatmap).flatMap(obj => Object.values(obj || {})), 1); return <div key={h} className="flex-1 aspect-square rounded-[2px]" style={{ background: val > 0 ? `rgba(239,68,68,${Math.max(val / maxVal, 0.15)})` : 'rgba(255,255,255,0.03)' }} title={`${day} ${h}:00 - ${val}`} />; })}
              </div>
            ))}
          </div>
        </div>}
        {modelBarData.length > 0 && <div className="backdrop-blur-xl bg-white/[0.03] border border-white/[0.08] rounded-2xl p-5">
          <h3 className="text-white font-semibold text-sm mb-3">Model Confidence</h3>
          <ResponsiveContainer width="100%" height={250}><BarChart data={modelBarData} layout="vertical"><CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" /><XAxis type="number" domain={[0, 100]} tick={{ fill: '#6b7280', fontSize: 10 }} axisLine={false} /><YAxis type="category" dataKey="name" tick={{ fill: '#9ca3af', fontSize: 10 }} width={90} axisLine={false} /><Tooltip {...tooltipStyle} /><Bar dataKey="avg" fill="#3b82f6" radius={[0, 4, 4, 0]} barSize={16} name="Avg %" /></BarChart></ResponsiveContainer>
        </div>}
      </div>
    </motion.div>
  );
}

function TransactionsPage() {
  const [transactions, setTransactions] = useState([]);
  const [filter, setFilter] = useState('all');
  const [loading, setLoading] = useState(true);
  const nav = useNavigate();
  useEffect(() => { setLoading(true); adminAPI.getTransactions({ limit: 100, status: filter === 'all' ? 'all' : filter }).then(({ data }) => setTransactions(data.transactions || [])).catch(console.error).finally(() => setLoading(false)); }, [filter]);
  return (
    <motion.div variants={pageVariants} initial="initial" animate="animate">
      <h1 className="text-white text-2xl font-bold tracking-tight mb-1">Transactions</h1>
      <p className="text-gray-500 text-xs mb-4">All transaction records</p>
      <div className="flex gap-2 mb-4">{['all', 'COMPLETED', 'PENDING_OTP', 'FRAUD_BLOCKED'].map(f => <button key={f} onClick={() => setFilter(f)} className={`px-4 py-2 rounded-xl text-xs font-medium transition-all ${filter === f ? 'bg-blue-500 text-white shadow-lg shadow-blue-500/25' : 'bg-white/[0.03] border border-white/[0.08] text-gray-400 hover:bg-white/[0.06]'}`}>{f === 'all' ? 'All' : f.replace(/_/g, ' ')}</button>)}</div>
      {loading ? <SkeletonTable rows={8} /> : (
        <div className="backdrop-blur-xl bg-white/[0.03] border border-white/[0.08] rounded-2xl overflow-hidden">
          <table className="w-full text-sm"><thead className="bg-[#080c15]"><tr className="text-gray-500 text-[10px] uppercase tracking-wider">
            <th className="text-left p-3">Time</th><th className="text-left p-3">ID</th><th className="text-left p-3">Customer</th><th className="text-right p-3">Amount</th><th className="text-center p-3">Risk</th><th className="text-center p-3">Decision</th><th className="text-center p-3">Action</th>
          </tr></thead><tbody>{transactions.map((tx, i) => (
            <tr key={tx.id || i} className="border-t border-white/[0.04] hover:bg-white/[0.03] transition-colors">
              <td className="p-3 text-gray-400 text-xs">{tx.initiated_at ? new Date(tx.initiated_at).toLocaleString('en-IN') : ''}</td>
              <td className="p-3 text-white text-xs font-mono">{tx.transaction_id}</td>
              <td className="p-3 text-white text-xs">{tx.customer_name}</td>
              <td className="p-3 text-right text-white text-xs font-medium">{fmt(tx.amount)}</td>
              <td className="p-3 text-center"><RiskBadge score={tx.final_risk_score} /></td>
              <td className="p-3 text-center"><span className={`px-2 py-1 rounded-lg text-[10px] font-medium ${decisionColors[tx.decision] || 'bg-gray-500/20 text-gray-400 border border-gray-500/30'}`}>{(tx.decision || 'PENDING').replace(/_/g, ' ')}</span></td>
              <td className="p-3 text-center"><button onClick={() => nav(`/transaction/${tx.transaction_id}`)} className="text-blue-400 hover:text-blue-300 px-2 py-1 rounded-lg hover:bg-blue-500/10 transition"><Eye className="w-4 h-4" /></button></td>
            </tr>
          ))}</tbody></table>
          {transactions.length === 0 && <p className="text-gray-500 text-center py-8 text-sm">No transactions</p>}
        </div>
      )}
    </motion.div>
  );
}

function TransactionDetailPage() {
  const { id } = useParams();
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);
  const [actionLoading, setActionLoading] = useState('');
  const [investigating, setInvestigating] = useState(false);
  const [timeline, setTimeline] = useState([]);
  const nav = useNavigate();

  useEffect(() => { adminAPI.getTransaction(id).then(({ data }) => setData(data)).catch((err) => setError(err.response?.data?.detail || 'Failed')); }, [id]);
  useEffect(() => { adminAPI.getTransactionTimeline(id).then(({ data }) => setTimeline(data.timeline || [])).catch(console.error); }, [id]);

  const handleUnfreeze = async (accountId, accountNum) => {
    if (!window.confirm(`Unfreeze account ${accountNum}?`)) return;
    setActionLoading('unfreeze');
    try { await adminAPI.unfreezeAccount(accountId, 'Unfrozen by admin'); setData(prev => ({ ...prev, account: { ...prev.account, is_frozen: false } })); }
    catch (err) { alert(err.response?.data?.detail || 'Failed'); }
    setActionLoading('');
  };

  const handleBlock = async (accountId, accountNum) => {
    const reason = window.prompt(`Permanently block ${accountNum}? Enter reason:`);
    if (reason === null) return;
    setActionLoading('block');
    try { await adminAPI.blockAccount(accountId, reason || 'Permanently blocked by admin'); setData(prev => ({ ...prev, account: { ...prev.account, is_frozen: true } })); }
    catch (err) { alert(err.response?.data?.detail || 'Failed'); }
    setActionLoading('');
  };

  const handleCreateInvestigation = async () => {
    setInvestigating(true);
    try {
      await adminAPI.createInvestigation({ case_id: data.fraud_case?.id, transaction_id: data.transaction?.transaction_id, priority: data.transaction?.final_risk_score > 0.7 ? 'CRITICAL' : 'HIGH' });
      alert('Investigation created successfully');
    } catch (err) { alert(err.response?.data?.detail || 'Failed to create investigation'); }
    setInvestigating(false);
  };

  if (error) return <div className="flex flex-col items-center justify-center py-20 gap-4"><AlertTriangle className="w-12 h-12 text-red-400" /><p className="text-red-400 text-lg font-semibold">Error</p><p className="text-gray-400 text-sm">{error}</p><button onClick={() => nav(-1)} className="mt-4 px-4 py-2 bg-blue-500 text-white rounded-lg text-sm">Go Back</button></div>;
  if (!data) return <Spinner text="Loading transaction details..." />;

  const tx = data.transaction; const customer = data.customer; const account = data.account; const rd = data.risk_details; const location = data.location; const fraudCase = data.fraud_case;

  return (
    <motion.div variants={pageVariants} initial="initial" animate="animate">
      <div className="flex items-center gap-3 mb-6">
        <button onClick={() => nav(-1)} className="w-10 h-10 rounded-xl bg-white/[0.03] border border-white/[0.08] flex items-center justify-center text-white hover:bg-white/[0.06] transition"><ChevronLeft className="w-4 h-4" /></button>
        <div><h1 className="text-white text-2xl font-bold tracking-tight">Transaction {tx.transaction_id}</h1><p className="text-gray-500 text-xs mt-0.5">Full fraud analysis and investigation details</p></div>
      </div>

      {(tx.decision === 'BLOCK_AND_FREEZE' || tx.status === 'FRAUD_BLOCKED') && (
        <motion.div initial={{ opacity: 0, y: -10 }} animate={{ opacity: 1, y: 0 }} className="bg-red-500/10 border border-red-500/30 rounded-2xl p-4 mb-4 flex items-center gap-4">
          <XCircle className="w-8 h-8 text-red-400 flex-shrink-0" />
          <div className="flex-1"><p className="text-red-400 font-semibold text-sm">Account Frozen - Fraud Detected</p><p className="text-gray-400 text-xs">Risk score: {(tx.final_risk_score * 100).toFixed(1)}%</p>{account?.freeze_reason && <p className="text-red-300 text-xs mt-1">{account.freeze_reason}</p>}</div>
          <div className="flex gap-2">
            {account?.is_frozen && <>
              <button disabled={actionLoading === 'unfreeze'} onClick={() => handleUnfreeze(account.id || tx.sender_account_id, account.account_number)} className="flex items-center gap-2 px-4 py-2 bg-green-500/20 text-green-400 rounded-xl hover:bg-green-500/30 transition text-xs font-medium disabled:opacity-50"><Unlock className="w-3.5 h-3.5" /> Unfreeze</button>
              <button disabled={actionLoading === 'block'} onClick={() => handleBlock(account.id || tx.sender_account_id, account.account_number)} className="flex items-center gap-2 px-4 py-2 bg-red-600 text-white rounded-xl hover:bg-red-700 transition text-xs font-medium disabled:opacity-50"><Ban className="w-3.5 h-3.5" /> Block</button>
            </>}
          </div>
        </motion.div>
      )}

      <div className="grid grid-cols-3 gap-4 mb-4">
        <div className="backdrop-blur-xl bg-white/[0.03] border border-white/[0.08] rounded-2xl p-5 col-span-2">
          <div className="flex items-center gap-3 mb-3">
            <span className={`px-3 py-1 rounded-xl text-xs font-medium ${decisionColors[tx.decision] || 'bg-gray-500/20 text-gray-400 border border-gray-500/30'}`}>{(tx.decision || 'PENDING').replace(/_/g, ' ')}</span>
            <span className="text-gray-400 text-xs">Risk: {tx.risk_tier}</span>
            <span className={`text-[10px] px-2 py-0.5 rounded-lg ${tx.status === 'FRAUD_BLOCKED' ? 'bg-red-500/20 text-red-400' : 'bg-gray-500/20 text-gray-400'}`}>{tx.status}</span>
          </div>
          <p className="text-white text-3xl font-bold">{fmt(tx.amount)}</p>
          <div className="grid grid-cols-2 gap-4 mt-3 text-sm">
            <div className="space-y-1">
              <p className="text-gray-400 text-xs">To: <span className="text-white">{tx.receiver_name} ({tx.receiver_upi_id})</span></p>
              <p className="text-gray-400 text-xs">From: <span className="text-white">{tx.sender_upi_id}</span></p>
              <p className="text-gray-400 text-xs">Merchant: <span className="text-white">{tx.merchant_name} ({tx.merchant_category})</span></p>
            </div>
            <div className="space-y-1">
              <p className="text-gray-500 text-xs">Initiated: {tx.initiated_at ? new Date(tx.initiated_at).toLocaleString('en-IN') : 'N/A'}</p>
              {tx.completed_at && <p className="text-gray-500 text-xs">Completed: {new Date(tx.completed_at).toLocaleString('en-IN')}</p>}
              <p className="text-gray-500 text-xs">Processing: {tx.processing_time_ms?.toFixed(1)}ms</p>
            </div>
          </div>
        </div>
        <div className="backdrop-blur-xl bg-white/[0.03] border border-white/[0.08] rounded-2xl p-5">
          <h3 className="text-white font-semibold text-sm mb-2">Customer</h3>
          {customer && <div className="text-sm space-y-1"><p className="text-gray-300 font-medium text-xs">{customer.full_name}</p><p className="text-gray-500 text-[10px]">{customer.email}</p><p className="text-gray-500 text-[10px]">{customer.phone}</p><p className="text-gray-500 text-[10px]">{customer.city}</p></div>}
          {account && <div className="text-sm space-y-1 mt-3 pt-3 border-t border-white/[0.06]">
            <p className="text-gray-500 text-[10px]">Account: {account.account_number}</p>
            <p className="text-gray-500 text-[10px]">Balance: <span className="text-white">{fmt(account.balance)}</span></p>
            <p className="text-gray-500 text-[10px]">Credit Score: {account.credit_score} | Risk: {account.risk_profile}</p>
            <span className={`text-[10px] px-2 py-0.5 rounded-lg ${account.is_frozen ? 'bg-red-500/20 text-red-400' : 'bg-green-500/20 text-green-400'}`}>{account.is_frozen ? 'FROZEN' : 'Active'}</span>
            {account.is_frozen && account.freeze_reason && <div className="p-2.5 bg-red-500/10 rounded-xl border border-red-500/20 mt-2"><p className="text-red-400 text-[10px] font-medium">Freeze Reason: {account.freeze_reason}</p></div>}
            {account.is_frozen && <div className="space-y-1.5 mt-2">
              <button disabled={actionLoading === 'unfreeze'} onClick={() => handleUnfreeze(account.id || '', account.account_number)} className="w-full flex items-center justify-center gap-1.5 px-3 py-1.5 bg-green-500/20 text-green-400 rounded-xl text-[10px] font-medium disabled:opacity-50"><Unlock className="w-3 h-3" /> Unfreeze</button>
              <button disabled={actionLoading === 'block'} onClick={() => handleBlock(account.id || '', account.account_number)} className="w-full flex items-center justify-center gap-1.5 px-3 py-1.5 bg-red-600 text-white rounded-xl text-[10px] font-medium disabled:opacity-50"><Ban className="w-3 h-3" /> Block</button>
            </div>}
          </div>}
        </div>
      </div>

      {rd && <div className="mb-4">
        <h3 className="text-white font-semibold text-sm mb-3">AI Model Outputs - 6 Model Ensemble</h3>
        <div className="grid grid-cols-3 gap-3">
          {[{ name: 'Rule Engine', score: rd.rule_engine_score, desc: 'Business rules' }, { name: 'XGBoost', score: rd.xgboost_score, desc: 'Gradient boosted trees' }, { name: 'AutoEncoder', score: rd.autoencoder_score, desc: 'Neural anomaly detection' }, { name: 'Graph AI', score: rd.graph_ai_score, desc: 'Network analysis' }, { name: 'Classical SVM', score: rd.classical_svm_score, desc: 'Support vector machine' }, { name: 'Quantum Shadow', score: rd.quantum_score, optional: true, invoked: rd.quantum_invoked, desc: 'Quantum kernel' }].map(m => (
            <div key={m.name} className={`backdrop-blur-xl bg-white/[0.03] border border-white/[0.08] rounded-2xl p-4 ${m.optional && !m.invoked ? 'opacity-50' : ''}`}>
              <div className="flex items-center justify-between mb-1"><p className="text-gray-400 text-xs">{m.name}</p>{m.optional && <span className="text-[9px] px-1.5 py-0.5 rounded-md bg-purple-500/20 text-purple-400">{m.invoked ? 'ACTIVE' : 'IDLE'}</span>}</div>
              <p className="text-gray-600 text-[9px] mb-2">{m.desc}</p>
              {m.score != null ? <><p className="text-white text-xl font-bold">{(m.score * 100).toFixed(1)}%</p><div className="w-full bg-white/10 rounded-full h-1.5 mt-2"><div className={`h-1.5 rounded-full ${m.score > 0.7 ? 'bg-red-500' : m.score > 0.3 ? 'bg-yellow-500' : 'bg-green-500'}`} style={{ width: `${Math.min(m.score * 100, 100)}%` }} /></div></> : <p className="text-gray-600 text-xs">NOT INVOKED</p>}
            </div>
          ))}
        </div>
      </div>}

      {rd && <div className="grid grid-cols-2 gap-4 mb-4">
        <div className="backdrop-blur-xl bg-white/[0.03] border border-white/[0.08] rounded-2xl p-5">
          <h3 className="text-white font-semibold text-sm mb-3">Risk Fusion</h3>
          <div className="flex items-center gap-6">
            <div className="relative w-20 h-20"><svg className="w-20 h-20" viewBox="0 0 36 36"><circle cx="18" cy="18" r="16" fill="none" stroke="rgba(255,255,255,0.06)" strokeWidth="2" /><circle cx="18" cy="18" r="16" fill="none" stroke={tx.final_risk_score > 0.7 ? '#ef4444' : tx.final_risk_score > 0.3 ? '#f59e0b' : '#10b981'} strokeWidth="3" strokeDasharray={100} strokeDashoffset={100 - tx.final_risk_score * 100} strokeLinecap="round" transform="rotate(-90 18 18)" /><text x="18" y="22" textAnchor="middle" fill="white" fontSize="10" fontWeight="bold">{(tx.final_risk_score * 100).toFixed(0)}%</text></svg></div>
            <div className="space-y-1.5">
              <p className="text-gray-400 text-xs">Core Fusion: <span className="text-white">{(rd.core_fusion_score * 100).toFixed(1)}%</span></p>
              <p className="text-gray-400 text-xs">Final Risk: <span className={`font-medium ${tx.final_risk_score > 0.7 ? 'text-red-400' : tx.final_risk_score > 0.3 ? 'text-yellow-400' : 'text-green-400'}`}>{(tx.final_risk_score * 100).toFixed(1)}%</span></p>
              {tx.fraud_category && tx.fraud_category !== 'NO_FRAUD_PATTERN' && <p className="text-red-400 text-[10px] font-medium">Type: {tx.fraud_category.replace(/_/g, ' ')}</p>}
            </div>
          </div>
          {rd.quantum_reason && <div className="mt-3 p-2.5 bg-purple-500/10 rounded-xl border border-purple-500/20"><p className="text-purple-400 text-[10px] font-medium">Quantum: {rd.quantum_reason}</p></div>}
        </div>
        <div className="backdrop-blur-xl bg-white/[0.03] border border-white/[0.08] rounded-2xl p-5">
          <h3 className="text-white font-semibold text-sm mb-3">Risk Factors</h3>
          <div className="space-y-2">
            {[{ label: 'Amount Ratio', value: rd.amount_ratio }, { label: 'Distance', value: null, raw: rd.distance_km }, { label: 'Impossible Travel', flag: rd.impossible_travel }, { label: 'Night Txn', flag: rd.night_transaction }, { label: 'Velocity', value: rd.velocity_risk }, { label: 'Device Risk', value: rd.device_risk }, { label: 'Behavioral', value: rd.behavioral_risk }].map(f => (
              <div key={f.label} className="flex items-center justify-between">
                <span className="text-gray-400 text-xs">{f.label}</span>
                {f.flag != null ? <span className={`text-[10px] font-medium ${f.flag ? 'text-red-400' : 'text-green-400'}`}>{f.flag ? 'YES' : 'NO'}</span> : f.raw != null ? <span className="text-white text-xs">{f.raw?.toFixed(1)}km</span> : <div className="flex items-center gap-2"><div className="w-16 bg-white/10 rounded-full h-1.5"><div className={`h-1.5 rounded-full ${(f.value || 0) > 0.5 ? 'bg-red-500' : (f.value || 0) > 0.2 ? 'bg-yellow-500' : 'bg-green-500'}`} style={{ width: `${Math.min((f.value || 0) * 100, 100)}%` }} /></div><span className="text-white text-[10px] w-8 text-right">{((f.value || 0) * 100).toFixed(0)}%</span></div>}
              </div>
            ))}
          </div>
        </div>
      </div>}

      {location && <div className="backdrop-blur-xl bg-white/[0.03] border border-white/[0.08] rounded-2xl p-5 mb-4">
        <h3 className="text-white font-semibold text-sm mb-2">Location & Device</h3>
        <div className="grid grid-cols-4 gap-4">
          <div><p className="text-gray-500 text-[10px]">IP</p><p className="text-white text-xs">{location.ip_address || 'N/A'}</p></div>
          <div><p className="text-gray-500 text-[10px]">Location</p><p className="text-white text-xs">{location.city || 'Unknown'}{location.state ? `, ${location.state}` : ''}</p></div>
          <div><p className="text-gray-500 text-[10px]">Distance from Home</p><p className={`text-xs font-medium ${(location.distance_from_home_km || 0) > 500 ? 'text-red-400' : 'text-white'}`}>{location.distance_from_home_km?.toFixed(1) || '0'}km</p></div>
          <div><p className="text-gray-500 text-[10px]">Security</p><div className="flex gap-1.5 mt-0.5">{location.is_vpn && <span className="text-[10px] px-1.5 py-0.5 rounded-md bg-orange-500/20 text-orange-400">VPN</span>}{location.is_tor && <span className="text-[10px] px-1.5 py-0.5 rounded-md bg-red-500/20 text-red-400">TOR</span>}{!location.is_vpn && !location.is_tor && <span className="text-[10px] text-green-400">Clean</span>}</div></div>
        </div>
      </div>}

      {rd?.evidence?.length > 0 && <div className="backdrop-blur-xl bg-white/[0.03] border border-white/[0.08] rounded-2xl p-5 mb-4">
        <h3 className="text-white font-semibold text-sm mb-3">Evidence</h3>
        <div className="space-y-1.5">{(typeof rd.evidence === 'string' ? (() => { try { return JSON.parse(rd.evidence || '[]'); } catch { return [rd.evidence]; } })() : rd.evidence || []).map((e, i) => (
          <div key={i} className="flex items-start gap-2 p-2.5 bg-white/[0.02] rounded-xl border border-white/[0.05]"><AlertTriangle className="w-3.5 h-3.5 text-yellow-400 mt-0.5 flex-shrink-0" /><span className="text-gray-300 text-xs">{typeof e === 'string' ? e : e.message || JSON.stringify(e)}</span></div>
        ))}</div>
      </div>}

      <StructuredAIReport llmReport={rd?.llm_report} />

      {data.otp_records?.length > 0 && <div className="backdrop-blur-xl bg-white/[0.03] border border-white/[0.08] rounded-2xl p-5 mb-4">
        <h3 className="text-white font-semibold text-sm mb-3">OTP Records</h3>
        <div className="space-y-1.5">{data.otp_records.map((o, i) => (
          <div key={i} className="flex items-center gap-4 p-2.5 bg-white/[0.02] rounded-xl border border-white/[0.05] text-xs">
            <span className={o.is_verified ? 'text-green-400' : o.is_expired ? 'text-red-400' : 'text-yellow-400'}>{o.is_verified ? 'Verified' : o.is_expired ? 'Expired' : 'Pending'}</span>
            <span className="text-gray-400">Attempts: {o.attempt_count}/{o.max_attempts || 3}</span>
            {o.failure_reason && <span className="text-red-400">{o.failure_reason}</span>}
          </div>
        ))}</div>
      </div>}

      {data.biometric_logs?.length > 0 && <div className="backdrop-blur-xl bg-white/[0.03] border border-white/[0.08] rounded-2xl p-5 mb-4">
        <h3 className="text-white font-semibold text-sm mb-3">Biometric Records</h3>
        <div className="space-y-1.5">{data.biometric_logs.map((b, i) => (
          <div key={i} className="flex items-center gap-4 p-2.5 bg-white/[0.02] rounded-xl border border-white/[0.05] text-xs">
            <span className={b.result === 'SUCCESS' ? 'text-green-400' : 'text-red-400'}>{b.result === 'SUCCESS' ? 'Passed' : 'Failed'}</span>
            <span className="text-gray-400">{b.biometric_type}</span>
            <span className="text-gray-400">Confidence: {(b.confidence_score * 100).toFixed(1)}%</span>
          </div>
        ))}</div>
      </div>}

      {fraudCase && <div className="backdrop-blur-xl bg-white/[0.03] border border-white/[0.08] rounded-2xl p-5 mb-4">
        <div className="flex items-center justify-between mb-3">
          <h3 className="text-white font-semibold text-sm">Fraud Case: {fraudCase.case_number}</h3>
          <button onClick={handleCreateInvestigation} disabled={investigating} className="flex items-center gap-1.5 px-3 py-1.5 bg-purple-500/20 text-purple-400 rounded-xl text-xs font-medium hover:bg-purple-500/30 transition disabled:opacity-50">
            <FileSearch className="w-3.5 h-3.5" /> {investigating ? 'Creating...' : 'Start Investigation'}
          </button>
        </div>
        <div className="grid grid-cols-2 gap-4 text-sm">
          <div className="space-y-1.5">
            <p className="text-gray-400 text-xs">Type: <span className="text-white">{fraudCase.case_type}</span></p>
            <p className="text-gray-400 text-xs">Severity: <span className={`font-medium ${fraudCase.severity === 'CRITICAL' ? 'text-red-400' : 'text-orange-400'}`}>{fraudCase.severity}</span></p>
            <p className="text-gray-400 text-xs">Amount at Risk: <span className="text-red-400 font-semibold">{fmt(fraudCase.amount_at_risk)}</span></p>
          </div>
          <div className="space-y-1.5">
            <p className="text-gray-400 text-xs">Status: <span className="text-white">{fraudCase.status}</span></p>
            <p className="text-gray-400 text-xs">Assigned: <span className="text-white">{fraudCase.assigned_to || 'Unassigned'}</span></p>
            {fraudCase.resolution && <p className="text-gray-400 text-xs">Resolution: <span className="text-white">{fraudCase.resolution}</span></p>}
          </div>
        </div>
      </div>}

      {timeline.length > 0 && <div className="backdrop-blur-xl bg-white/[0.03] border border-white/[0.08] rounded-2xl p-5 mb-4">
        <h3 className="text-white font-semibold text-sm mb-4">Investigation Timeline</h3>
        <div className="relative">
          <div className="absolute left-4 top-0 bottom-0 w-0.5 bg-white/[0.06]" />
          <div className="space-y-4">
            {timeline.map((step, i) => (
              <div key={i} className="flex items-start gap-4 relative">
                <div className={`w-8 h-8 rounded-full flex items-center justify-center flex-shrink-0 z-10 ${step.status === 'completed' ? 'bg-green-500/20 border border-green-500/30' : step.status === 'failed' ? 'bg-red-500/20 border border-red-500/30' : 'bg-yellow-500/20 border border-yellow-500/30'}`}>
                  {step.status === 'completed' ? <CheckCircle className="w-4 h-4 text-green-400" /> : step.status === 'failed' ? <XCircle className="w-4 h-4 text-red-400" /> : <Clock className="w-4 h-4 text-yellow-400" />}
                </div>
                <div className="flex-1">
                  <div className="flex items-center gap-2">
                    <p className="text-white text-xs font-medium">{step.event}</p>
                    {step.timestamp && <span className="text-gray-500 text-[10px]">{new Date(step.timestamp).toLocaleString('en-IN')}</span>}
                  </div>
                  {step.details && <p className="text-gray-400 text-[10px] mt-0.5">{step.details}</p>}
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>}
    </motion.div>
  );
}

function CustomersPage() {
  const [customers, setCustomers] = useState([]);
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);
  const [selectedCustomer, setSelectedCustomer] = useState(null);
  const [detailLoading, setDetailLoading] = useState(false);

  useEffect(() => { const t = setTimeout(() => { adminAPI.getCustomers({ search }).then(({ data }) => setCustomers(data.customers || [])).catch(console.error).finally(() => setLoading(false)); }, 300); return () => clearTimeout(t); }, [search]);

  const loadDetail = async (customerId) => {
    setDetailLoading(true);
    try {
      const { data } = await adminAPI.getCustomer(customerId);
      setSelectedCustomer(data);
    } catch (e) { console.error(e); }
    setDetailLoading(false);
  };

  if (selectedCustomer) {
    const c = selectedCustomer.customer;
    const acc = selectedCustomer.accounts?.[0];
    const txns = selectedCustomer.recent_transactions || [];
    return (
      <motion.div variants={pageVariants} initial="initial" animate="animate">
        <button onClick={() => setSelectedCustomer(null)} className="flex items-center gap-2 text-gray-400 hover:text-white text-xs mb-4 transition"><ChevronLeft className="w-4 h-4" /> Back to Customers</button>
        <div className="flex items-center gap-3 mb-6">
          <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-blue-500 to-purple-600 flex items-center justify-center shadow-lg shadow-purple-500/20"><span className="text-white text-lg font-bold">{c.full_name?.[0] || '?'}</span></div>
          <div><h1 className="text-white text-2xl font-bold tracking-tight">{c.full_name}</h1><p className="text-gray-500 text-xs">{c.email} | {c.phone}</p></div>
          <span className={`ml-auto px-3 py-1 rounded-xl text-xs font-medium ${c.is_active ? 'bg-green-500/15 text-green-400 border border-green-500/30' : 'bg-red-500/15 text-red-400 border border-red-500/30'}`}>{c.is_active ? 'Active' : 'Inactive'}</span>
        </div>
        <div className="grid grid-cols-4 gap-4 mb-6">
          <div className="backdrop-blur-xl bg-white/[0.03] border border-white/[0.08] rounded-2xl p-4">
            <p className="text-gray-500 text-[10px] mb-1">Balance</p>
            <p className="text-white text-xl font-bold">{fmt(acc?.balance || 0)}</p>
          </div>
          <div className="backdrop-blur-xl bg-white/[0.03] border border-white/[0.08] rounded-2xl p-4">
            <p className="text-gray-500 text-[10px] mb-1">Transactions</p>
            <p className="text-white text-xl font-bold">{acc?.transaction_count || 0}</p>
          </div>
          <div className="backdrop-blur-xl bg-white/[0.03] border border-white/[0.08] rounded-2xl p-4">
            <p className="text-gray-500 text-[10px] mb-1">Credit Score</p>
            <p className="text-white text-xl font-bold">{acc?.credit_score || 'N/A'}</p>
          </div>
          <div className="backdrop-blur-xl bg-white/[0.03] border border-white/[0.08] rounded-2xl p-4">
            <p className="text-gray-500 text-[10px] mb-1">Risk Profile</p>
            <p className="text-white text-xl font-bold">{acc?.risk_profile || 'UNKNOWN'}</p>
          </div>
        </div>
        <div className="grid grid-cols-2 gap-4 mb-6">
          <div className="backdrop-blur-xl bg-white/[0.03] border border-white/[0.08] rounded-2xl p-5">
            <h3 className="text-white font-semibold text-sm mb-3">Personal Details</h3>
            <div className="space-y-2">
              {[{ l: 'Full Name', v: c.full_name }, { l: 'Email', v: c.email }, { l: 'Phone', v: c.phone }, { l: 'City', v: c.city }, { l: 'State', v: c.state }, { l: 'KYC Status', v: c.kyc_status }, { l: 'Member Since', v: c.created_at ? new Date(c.created_at).toLocaleDateString('en-IN') : 'N/A' }].map(({ l, v }) => (
                <div key={l} className="flex items-center justify-between py-1.5 border-b border-white/[0.04] last:border-0"><span className="text-gray-400 text-xs">{l}</span><span className="text-white text-xs">{v || 'N/A'}</span></div>
              ))}
            </div>
          </div>
          <div className="backdrop-blur-xl bg-white/[0.03] border border-white/[0.08] rounded-2xl p-5">
            <h3 className="text-white font-semibold text-sm mb-3">Account Details</h3>
            {acc ? <div className="space-y-2">
              {[{ l: 'Account Number', v: acc.account_number }, { l: 'UPI ID', v: acc.upi_id }, { l: 'Balance', v: fmt(acc.balance) }, { l: 'Avg Daily Spend', v: fmt(acc.avg_daily_spend || 0) }, { l: 'Total Spent', v: fmt(acc.total_spent || 0) }, { l: 'Credit Score', v: acc.credit_score }, { l: 'Risk Profile', v: acc.risk_profile }].map(({ l, v }) => (
                <div key={l} className="flex items-center justify-between py-1.5 border-b border-white/[0.04] last:border-0"><span className="text-gray-400 text-xs">{l}</span><span className="text-white text-xs">{v || 'N/A'}</span></div>
              ))}
              <div className="flex items-center justify-between py-1.5"><span className="text-gray-400 text-xs">Account Status</span><span className={`text-xs px-2 py-0.5 rounded-lg ${acc.is_frozen ? 'bg-red-500/20 text-red-400' : 'bg-green-500/20 text-green-400'}`}>{acc.is_frozen ? 'FROZEN' : 'Active'}</span></div>
              {acc.is_frozen && acc.freeze_reason && <div className="p-2.5 bg-red-500/10 rounded-xl border border-red-500/20 mt-2"><p className="text-red-400 text-[10px] font-medium">Freeze Reason: {acc.freeze_reason}</p></div>}
            </div> : <p className="text-gray-500 text-xs">No account found</p>}
          </div>
        </div>
        {txns.length > 0 && (
          <div className="backdrop-blur-xl bg-white/[0.03] border border-white/[0.08] rounded-2xl p-5">
            <h3 className="text-white font-semibold text-sm mb-3">Recent Transactions</h3>
            <table className="w-full text-sm">
              <thead><tr className="text-gray-500 text-[10px] uppercase tracking-wider">
                <th className="text-left p-2">Time</th><th className="text-left p-2">ID</th><th className="text-left p-2">Merchant</th><th className="text-right p-2">Amount</th><th className="text-center p-2">Risk</th><th className="text-center p-2">Decision</th>
              </tr></thead>
              <tbody>{txns.map((tx, i) => (
                <tr key={i} className="border-t border-white/[0.04] hover:bg-white/[0.03]">
                  <td className="p-2 text-gray-400 text-[10px]">{tx.initiated_at ? new Date(tx.initiated_at).toLocaleString('en-IN') : ''}</td>
                  <td className="p-2 text-white text-[10px] font-mono">{tx.transaction_id}</td>
                  <td className="p-2 text-gray-300 text-[10px]">{tx.merchant_name}</td>
                  <td className="p-2 text-right text-white text-[10px] font-medium">{fmt(tx.amount)}</td>
                  <td className="p-2 text-center"><RiskBadge score={tx.final_risk_score} /></td>
                  <td className="p-2 text-center"><span className={`px-1.5 py-0.5 rounded text-[9px] font-medium ${decisionColors[tx.decision] || 'bg-gray-500/20 text-gray-400'}`}>{(tx.decision || 'PENDING').replace(/_/g, ' ')}</span></td>
                </tr>
              ))}</tbody>
            </table>
          </div>
        )}
      </motion.div>
    );
  }

  return (
    <motion.div variants={pageVariants} initial="initial" animate="animate">
      <h1 className="text-white text-2xl font-bold tracking-tight mb-1">Customers</h1>
      <p className="text-gray-500 text-xs mb-4">Click any customer to view full details</p>
      <div className="relative max-w-md mb-4"><input value={search} onChange={e => setSearch(e.target.value)} placeholder="Search by name, email, phone..." className="w-full bg-white/[0.03] border border-white/[0.08] rounded-xl px-4 py-2.5 pl-10 text-white text-sm focus:outline-none focus:border-blue-500/50 transition-all" /><Eye className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-500" /></div>
      {loading ? <SkeletonTable rows={6} /> : (
        <div className="backdrop-blur-xl bg-white/[0.03] border border-white/[0.08] rounded-2xl overflow-hidden">
          <table className="w-full text-sm"><thead className="bg-[#080c15]"><tr className="text-gray-500 text-[10px] uppercase tracking-wider">
            <th className="text-left p-3">Name</th><th className="text-left p-3">Email</th><th className="text-left p-3">Phone</th><th className="text-left p-3">City</th><th className="text-right p-3">Balance</th><th className="text-center p-3">Txns</th><th className="text-center p-3">Risk</th><th className="text-center p-3">Status</th>
          </tr></thead><tbody>{customers.map((c, i) => (
            <tr key={c.id || i} onClick={() => loadDetail(c.id)} className="border-t border-white/[0.04] hover:bg-white/[0.03] transition-colors cursor-pointer">
              <td className="p-3 text-white text-xs font-medium">{c.full_name}</td><td className="p-3 text-gray-400 text-xs">{c.email}</td><td className="p-3 text-gray-400 text-xs">{c.phone}</td><td className="p-3 text-gray-300 text-xs">{c.city}</td>
              <td className="p-3 text-right text-white text-xs font-semibold">{fmt(c.balance)}</td>
              <td className="p-3 text-center text-xs text-gray-300">{c.transaction_count || 0}</td>
              <td className="p-3 text-center text-xs text-gray-300">{c.risk_profile}</td>
              <td className="p-3 text-center"><span className={`text-[10px] px-2 py-0.5 rounded-lg ${c.is_frozen ? 'bg-red-500/20 text-red-400' : 'bg-green-500/20 text-green-400'}`}>{c.is_frozen ? 'Frozen' : 'Active'}</span></td>
            </tr>
          ))}</tbody></table>
          {customers.length === 0 && <p className="text-gray-500 text-center py-8 text-sm">No customers found</p>}
        </div>
      )}
    </motion.div>
  );
}

function CasesPage() {
  const [cases, setCases] = useState([]);
  const [filter, setFilter] = useState('OPEN');
  const [loading, setLoading] = useState(true);
  useEffect(() => { setLoading(true); adminAPI.getCases({ status: filter }).then(({ data }) => setCases(data.cases || [])).catch(console.error).finally(() => setLoading(false)); }, [filter]);
  return (
    <motion.div variants={pageVariants} initial="initial" animate="animate">
      <h1 className="text-white text-2xl font-bold tracking-tight mb-1">Fraud Cases</h1>
      <p className="text-gray-500 text-xs mb-4">Active fraud investigations</p>
      <div className="flex gap-2 mb-4">{['OPEN', 'INVESTIGATING', 'RESOLVED', 'ALL'].map(f => <button key={f} onClick={() => setFilter(f)} className={`px-4 py-2 rounded-xl text-xs font-medium transition-all ${filter === f ? 'bg-blue-500 text-white shadow-lg shadow-blue-500/25' : 'bg-white/[0.03] border border-white/[0.08] text-gray-400 hover:bg-white/[0.06]'}`}>{f}</button>)}</div>
      {loading ? <SkeletonTable rows={6} /> : (
        <div className="backdrop-blur-xl bg-white/[0.03] border border-white/[0.08] rounded-2xl overflow-hidden">
          <table className="w-full text-sm"><thead className="bg-[#080c15]"><tr className="text-gray-500 text-[10px] uppercase tracking-wider">
            <th className="text-left p-3">Case #</th><th className="text-left p-3">Customer</th><th className="text-right p-3">Amount at Risk</th><th className="text-left p-3">Type</th><th className="text-center p-3">Severity</th><th className="text-center p-3">Status</th>
          </tr></thead><tbody>{cases.map((c, i) => (
            <tr key={c.id || i} className="border-t border-white/[0.04] hover:bg-white/[0.03] transition-colors">
              <td className="p-3 text-white text-xs font-mono">{c.case_number}</td><td className="p-3 text-gray-300 text-xs">{c.customer_name}</td>
              <td className="p-3 text-right text-red-400 text-xs font-semibold">{fmt(c.amount_at_risk)}</td><td className="p-3 text-gray-300 text-xs">{c.case_type}</td>
              <td className="p-3 text-center"><span className={`text-[10px] px-2 py-0.5 rounded-lg ${c.severity === 'CRITICAL' ? 'bg-red-500/20 text-red-400' : c.severity === 'HIGH' ? 'bg-orange-500/20 text-orange-400' : 'bg-yellow-500/20 text-yellow-400'}`}>{c.severity}</span></td>
              <td className="p-3 text-center text-xs text-white">{c.status}</td>
            </tr>
          ))}</tbody></table>
          {cases.length === 0 && <p className="text-gray-500 text-center py-8 text-sm">No cases</p>}
        </div>
      )}
    </motion.div>
  );
}

function InvestigationsListPage() {
  const [investigations, setInvestigations] = useState([]);
  const [filter, setFilter] = useState('');
  const [loading, setLoading] = useState(true);
  const nav = useNavigate();
  useEffect(() => { setLoading(true); adminAPI.getInvestigations({ status: filter || undefined }).then(({ data }) => setInvestigations(data.investigations || [])).catch(console.error).finally(() => setLoading(false)); }, [filter]);
  return (
    <motion.div variants={pageVariants} initial="initial" animate="animate">
      <h1 className="text-white text-2xl font-bold tracking-tight mb-1">Investigations</h1>
      <p className="text-gray-500 text-xs mb-4">Active and completed fraud investigations</p>
      <div className="flex gap-2 mb-4">{['', 'OPEN', 'IN_PROGRESS', 'COMPLETED', 'DISMISSED'].map(f => <button key={f} onClick={() => setFilter(f)} className={`px-4 py-2 rounded-xl text-xs font-medium transition-all ${filter === f ? 'bg-blue-500 text-white shadow-lg shadow-blue-500/25' : 'bg-white/[0.03] border border-white/[0.08] text-gray-400 hover:bg-white/[0.06]'}`}>{f || 'ALL'}</button>)}</div>
      {loading ? <SkeletonTable rows={6} /> : (
        <div className="space-y-2">
          {investigations.map((inv, i) => (
            <motion.div key={inv.id || i} initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * 0.03 }}
              onClick={() => nav(`/investigation/${inv.id}`)} className="backdrop-blur-xl bg-white/[0.03] border border-white/[0.08] rounded-2xl p-4 hover:border-white/[0.15] transition-all cursor-pointer">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 rounded-xl bg-purple-500/15 flex items-center justify-center"><FileSearch className="w-4 h-4 text-purple-400" /></div>
                  <div>
                    <p className="text-white text-sm font-medium">Investigation #{inv.id?.slice(0, 8) || i + 1}</p>
                    <p className="text-gray-500 text-[10px]">Case: {inv.case_id || 'N/A'} | Priority: {inv.priority || 'MEDIUM'}</p>
                  </div>
                </div>
                <div className="flex items-center gap-3">
                  <span className={`text-[10px] px-2 py-0.5 rounded-lg font-medium ${inv.status === 'COMPLETED' ? 'bg-green-500/20 text-green-400' : inv.status === 'IN_PROGRESS' ? 'bg-blue-500/20 text-blue-400' : inv.status === 'DISMISSED' ? 'bg-gray-500/20 text-gray-400' : 'bg-yellow-500/20 text-yellow-400'}`}>{inv.status}</span>
                  <ChevronRight className="w-4 h-4 text-gray-500" />
                </div>
              </div>
            </motion.div>
          ))}
          {investigations.length === 0 && <div className="text-center py-12"><FileSearch className="w-12 h-12 text-gray-600 mx-auto mb-3" /><p className="text-gray-500 text-sm">No investigations found</p></div>}
        </div>
      )}
    </motion.div>
  );
}

function InvestigationDetailPage() {
  const { id } = useParams();
  const [inv, setInv] = useState(null);
  const [loading, setLoading] = useState(true);
  const [updating, setUpdating] = useState(false);
  const [form, setForm] = useState({ status: '', findings: '', evidence_notes: '', risk_assessment: '', recommended_action: '', resolution: '' });
  useEffect(() => { adminAPI.getInvestigation(id).then(({ data }) => { setInv(data.investigation || data); setForm({ status: data.investigation?.status || data.status || '', findings: data.investigation?.findings || data.findings || '', evidence_notes: data.investigation?.evidence_notes || data.evidence_notes || '', risk_assessment: data.investigation?.risk_assessment || data.risk_assessment || '', recommended_action: data.investigation?.recommended_action || data.recommended_action || '', resolution: data.investigation?.resolution || data.resolution || '' }); }).catch(console.error).finally(() => setLoading(false)); }, [id]);
  const handleUpdate = async () => { setUpdating(true); try { await adminAPI.updateInvestigation(id, form); alert('Updated'); } catch (e) { alert(e.response?.data?.detail || 'Failed'); } setUpdating(false); };
  if (loading) return <Spinner text="Loading investigation..." />;
  if (!inv) return <p className="text-gray-500 text-center py-20">Investigation not found</p>;
  return (
    <motion.div variants={pageVariants} initial="initial" animate="animate">
      <h1 className="text-white text-2xl font-bold tracking-tight mb-1">Investigation Detail</h1>
      <p className="text-gray-500 text-xs mb-4">ID: {id}</p>
      <div className="grid grid-cols-2 gap-4">
        <div className="backdrop-blur-xl bg-white/[0.03] border border-white/[0.08] rounded-2xl p-5">
          <h3 className="text-white font-semibold text-sm mb-3">Details</h3>
          <div className="space-y-2 text-sm">
            <p className="text-gray-400 text-xs">Status: <span className="text-white">{inv.status}</span></p>
            <p className="text-gray-400 text-xs">Priority: <span className="text-white">{inv.priority || 'N/A'}</span></p>
            <p className="text-gray-400 text-xs">Created: <span className="text-white">{inv.created_at ? new Date(inv.created_at).toLocaleString('en-IN') : 'N/A'}</span></p>
          </div>
        </div>
        <div className="backdrop-blur-xl bg-white/[0.03] border border-white/[0.08] rounded-2xl p-5">
          <h3 className="text-white font-semibold text-sm mb-3">Update Investigation</h3>
          <div className="space-y-3">
            <select value={form.status} onChange={e => setForm({ ...form, status: e.target.value })} className="w-full bg-white/[0.03] border border-white/[0.08] rounded-xl px-3 py-2 text-white text-xs focus:outline-none focus:border-blue-500/50">
              <option value="">Select status</option><option value="OPEN">Open</option><option value="IN_PROGRESS">In Progress</option><option value="COMPLETED">Completed</option><option value="DISMISSED">Dismissed</option>
            </select>
            <textarea value={form.findings} onChange={e => setForm({ ...form, findings: e.target.value })} placeholder="Findings..." className="w-full bg-white/[0.03] border border-white/[0.08] rounded-xl px-3 py-2 text-white text-xs focus:outline-none focus:border-blue-500/50 h-20 resize-none" />
            <textarea value={form.evidence_notes} onChange={e => setForm({ ...form, evidence_notes: e.target.value })} placeholder="Evidence notes..." className="w-full bg-white/[0.03] border border-white/[0.08] rounded-xl px-3 py-2 text-white text-xs focus:outline-none focus:border-blue-500/50 h-20 resize-none" />
            <textarea value={form.resolution} onChange={e => setForm({ ...form, resolution: e.target.value })} placeholder="Resolution..." className="w-full bg-white/[0.03] border border-white/[0.08] rounded-xl px-3 py-2 text-white text-xs focus:outline-none focus:border-blue-500/50 h-20 resize-none" />
            <button onClick={handleUpdate} disabled={updating} className="w-full py-2 rounded-xl bg-blue-500 text-white text-xs font-medium hover:bg-blue-600 transition disabled:opacity-50">{updating ? 'Updating...' : 'Update Investigation'}</button>
          </div>
        </div>
      </div>
    </motion.div>
  );
}

function AuditLogsPage() {
  const [logs, setLogs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState({ action: '', entity_type: '', limit: 100 });

  useEffect(() => {
    adminAPI.getAuditLogs(filter).then(({ data }) => setLogs(data)).catch(console.error).finally(() => setLoading(false));
  }, [filter]);

  const getActionColor = (action) => {
    if (action.includes('OTP') || action.includes('VERIFY')) return 'text-green-400';
    if (action.includes('BLOCK') || action.includes('FREEZE') || action.includes('FRAUD')) return 'text-red-400';
    if (action.includes('BIOMETRIC')) return 'text-purple-400';
    return 'text-blue-400';
  };

  if (loading) return <Spinner text="Loading audit logs..." />;

  return (
    <motion.div variants={pageVariants} initial="initial" animate="animate">
      <div className="flex items-center justify-between mb-6">
        <div><h1 className="text-white text-2xl font-bold tracking-tight">Audit Logs</h1><p className="text-gray-500 text-xs mt-0.5">Complete activity trail for compliance and investigation</p></div>
      </div>
      <div className="flex gap-3 mb-4">
        <select value={filter.action} onChange={e => setFilter({ ...filter, action: e.target.value })} className="bg-white/[0.03] border border-white/[0.08] rounded-xl px-3 py-2 text-white text-xs focus:outline-none">
          <option value="">All Actions</option>
          <option value="OTP">OTP Events</option>
          <option value="BIOMETRIC">Biometric</option>
          <option value="TRANSACTION">Transaction</option>
          <option value="BLOCK">Account Block</option>
          <option value="FREEZE">Account Freeze</option>
        </select>
        <select value={filter.entity_type} onChange={e => setFilter({ ...filter, entity_type: e.target.value })} className="bg-white/[0.03] border border-white/[0.08] rounded-xl px-3 py-2 text-white text-xs focus:outline-none">
          <option value="">All Entities</option>
          <option value="OTP_RECORD">OTP Record</option>
          <option value="BIOMETRIC_LOG">Biometric Log</option>
          <option value="ACCOUNT">Account</option>
          <option value="FRAUD_CASE">Fraud Case</option>
        </select>
      </div>
      <div className="backdrop-blur-xl bg-white/[0.03] border border-white/[0.08] rounded-2xl overflow-hidden">
        <table className="w-full">
          <thead>
            <tr className="border-b border-white/[0.06]">
              <th className="text-left px-4 py-3 text-[10px] text-gray-500 font-medium uppercase">Timestamp</th>
              <th className="text-left px-4 py-3 text-[10px] text-gray-500 font-medium uppercase">Action</th>
              <th className="text-left px-4 py-3 text-[10px] text-gray-500 font-medium uppercase">Entity</th>
              <th className="text-left px-4 py-3 text-[10px] text-gray-500 font-medium uppercase">Admin</th>
              <th className="text-left px-4 py-3 text-[10px] text-gray-500 font-medium uppercase">Details</th>
            </tr>
          </thead>
          <tbody>
            {logs.map((log, i) => (
              <tr key={log.id || i} className="border-b border-white/[0.03] hover:bg-white/[0.02] transition">
                <td className="px-4 py-2.5 text-[10px] text-gray-400">{new Date(log.created_at).toLocaleString('en-IN')}</td>
                <td className="px-4 py-2.5"><span className={`text-[10px] font-medium ${getActionColor(log.action)}`}>{log.action}</span></td>
                <td className="px-4 py-2.5 text-[10px] text-gray-300">{log.entity_type}{log.entity_id ? ` #${log.entity_id.slice(0, 8)}` : ''}</td>
                <td className="px-4 py-2.5 text-[10px] text-gray-400">{log.admin_id || log.customer_id || 'System'}</td>
                <td className="px-4 py-2.5 text-[10px] text-gray-500 max-w-xs truncate">{log.details ? JSON.stringify(log.details).slice(0, 60) : '—'}</td>
              </tr>
            ))}
          </tbody>
        </table>
        {logs.length === 0 && <p className="text-gray-500 text-xs text-center py-8">No audit logs found</p>}
      </div>
    </motion.div>
  );
}

function AnalyticsPage() {
  const [analytics, setAnalytics] = useState(null);
  const [heatmap, setHeatmap] = useState(null);
  const [modelConf, setModelConf] = useState(null);
  const [loading, setLoading] = useState(true);
  useEffect(() => { Promise.allSettled([adminAPI.getAnalytics(), adminAPI.getAnalyticsHeatmap(), adminAPI.getModelConfidence()]).then(([a, h, m]) => { if (a.status === 'fulfilled') setAnalytics(a.value.data); if (h.status === 'fulfilled') setHeatmap(h.value.data); if (m.status === 'fulfilled') setModelConf(m.value.data); }).catch(console.error).finally(() => setLoading(false)); }, []);
  if (loading) return <div><div className="grid grid-cols-3 gap-4 mb-6">{Array.from({ length: 3 }).map((_, i) => <SkeletonCard key={i} />)}</div><SkeletonChart height={300} /><div className="grid grid-cols-2 gap-4 mt-4">{Array.from({ length: 2 }).map((_, i) => <SkeletonChart key={i} height={250} />)}</div></div>;
  if (!analytics) return null;
  const dailyData = Object.entries(analytics.daily_stats || {}).map(([date, v]) => ({ date: date.slice(5), total: v.total, fraud: v.fraud, normal: v.normal }));
  const pieData = analytics?.decision_counts ? Object.entries(analytics.decision_counts).map(([k, v]) => ({ name: k.replace(/_/g, ' '), value: v })) : [];
  const mcData = modelConf?.model_confidence || modelConf?.models || {};
  const modelBarData = Object.entries(mcData).map(([name, data]) => ({ name: name.replace(/_/g, ' ').trim(), avg: ((data.mean || data.avg_score || 0) * 100).toFixed(1), max: ((data.max || data.max_score || 0) * 100).toFixed(1) }));
  const radarData = Object.entries(mcData).map(([name, data]) => ({ subject: name.replace(/_/g, ' ').trim(), A: ((data.mean || data.avg_score || 0) * 100).toFixed(0), fullMark: 100 }));

  return (
    <motion.div variants={pageVariants} initial="initial" animate="animate">
      <h1 className="text-white text-2xl font-bold tracking-tight mb-1">Analytics</h1>
      <p className="text-gray-500 text-xs mb-4">Comprehensive fraud analytics and model performance</p>
      <div className="grid grid-cols-3 gap-4 mb-6">
        <KPI icon={BarChart3} label="Total Transactions (30d)" value={analytics.total_transactions} delay={0} />
        <KPI icon={ShieldAlert} label="Fraud Rate" value={`${analytics.fraud_rate}%`} color="text-red-400" delay={0.03} />
        <KPI icon={Target} label="Average Risk Score" value={`${(analytics.average_risk_score * 100).toFixed(1)}%`} color="text-yellow-400" delay={0.06} />
      </div>
      <div className="grid grid-cols-2 gap-4 mb-6">
        <div className="backdrop-blur-xl bg-white/[0.03] border border-white/[0.08] rounded-2xl p-5">
          <h3 className="text-white font-semibold text-sm mb-3">Daily Transaction & Fraud Trend</h3>
          <ResponsiveContainer width="100%" height={280}><AreaChart data={dailyData}>
            <defs><linearGradient id="aGradT" x1="0" y1="0" x2="0" y2="1"><stop offset="5%" stopColor="#3b82f6" stopOpacity={0.3} /><stop offset="95%" stopColor="#3b82f6" stopOpacity={0} /></linearGradient><linearGradient id="aGradF" x1="0" y1="0" x2="0" y2="1"><stop offset="5%" stopColor="#ef4444" stopOpacity={0.3} /><stop offset="95%" stopColor="#ef4444" stopOpacity={0} /></linearGradient></defs>
            <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" /><XAxis dataKey="date" tick={{ fill: '#6b7280', fontSize: 10 }} axisLine={false} tickLine={false} /><YAxis tick={{ fill: '#6b7280', fontSize: 10 }} axisLine={false} tickLine={false} /><Tooltip {...tooltipStyle} /><Legend />
            <Area type="monotone" dataKey="total" stroke="#3b82f6" fill="url(#aGradT)" name="Total" strokeWidth={2} /><Area type="monotone" dataKey="fraud" stroke="#ef4444" fill="url(#aGradF)" name="Fraud" strokeWidth={2} />
          </AreaChart></ResponsiveContainer>
        </div>
        <div className="backdrop-blur-xl bg-white/[0.03] border border-white/[0.08] rounded-2xl p-5">
          <h3 className="text-white font-semibold text-sm mb-3">Decision Distribution</h3>
          <ResponsiveContainer width="100%" height={280}><PieChart><Pie data={pieData} cx="50%" cy="50%" outerRadius={90} innerRadius={50} dataKey="value" paddingAngle={2}>{pieData.map((_, i) => <Cell key={i} fill={PIE_COLORS[i % PIE_COLORS.length]} />)}</Pie><Tooltip {...tooltipStyle} /></PieChart></ResponsiveContainer>
          <div className="flex flex-wrap gap-2 mt-2 justify-center">{pieData.map((d, i) => <div key={i} className="flex items-center gap-1.5"><div className="w-2 h-2 rounded-full" style={{ background: PIE_COLORS[i % PIE_COLORS.length] }} /><span className="text-gray-400 text-[10px]">{d.name}</span></div>)}</div>
        </div>
      </div>
      <div className="grid grid-cols-2 gap-4 mb-6">
        {radarData.length > 0 && <div className="backdrop-blur-xl bg-white/[0.03] border border-white/[0.08] rounded-2xl p-5">
          <h3 className="text-white font-semibold text-sm mb-3">Model Confidence Radar</h3>
          <ResponsiveContainer width="100%" height={280}><RadarChart data={radarData}>
            <PolarGrid stroke="rgba(255,255,255,0.08)" /><PolarAngleAxis dataKey="subject" tick={{ fill: '#9ca3af', fontSize: 10 }} /><PolarRadiusAxis tick={{ fill: '#6b7280', fontSize: 8 }} />
            <Radar name="Confidence" dataKey="A" stroke="#8b5cf6" fill="#8b5cf6" fillOpacity={0.2} strokeWidth={2} />
          </RadarChart></ResponsiveContainer>
        </div>}
        {modelBarData.length > 0 && <div className="backdrop-blur-xl bg-white/[0.03] border border-white/[0.08] rounded-2xl p-5">
          <h3 className="text-white font-semibold text-sm mb-3">Model Confidence Bars</h3>
          <ResponsiveContainer width="100%" height={280}><BarChart data={modelBarData}>
            <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" /><XAxis dataKey="name" tick={{ fill: '#9ca3af', fontSize: 9 }} axisLine={false} tickLine={false} /><YAxis domain={[0, 100]} tick={{ fill: '#6b7280', fontSize: 10 }} axisLine={false} /><Tooltip {...tooltipStyle} />
            <Bar dataKey="avg" fill="#3b82f6" radius={[4, 4, 0, 0]} barSize={24} name="Avg %" />
          </BarChart></ResponsiveContainer>
        </div>}
      </div>
      <div className="grid grid-cols-2 gap-4">
        <div className="backdrop-blur-xl bg-white/[0.03] border border-white/[0.08] rounded-2xl p-5">
          <h3 className="text-white font-semibold text-sm mb-3">Fraud Categories</h3>
          <div className="space-y-2">{Object.entries(analytics.category_counts || {}).filter(([k]) => k !== 'NO_FRAUD').map(([k, v]) => (
            <div key={k} className="flex items-center gap-2"><span className="text-gray-400 text-xs flex-1 truncate">{k.replace(/_/g, ' ')}</span><div className="w-32 bg-white/[0.05] rounded-full h-1.5"><div className="bg-red-500 h-1.5 rounded-full" style={{ width: `${(v / Math.max(...Object.values(analytics.category_counts || {}).filter((_, i) => Object.keys(analytics.category_counts)[i] !== 'NO_FRAUD'), 1)) * 100}%` }} /></div><span className="text-white text-xs w-8 text-right">{v}</span></div>
          ))}</div>
        </div>
        <div className="backdrop-blur-xl bg-white/[0.03] border border-white/[0.08] rounded-2xl p-5">
          <h3 className="text-white font-semibold text-sm mb-3">Decision Counts</h3>
          <div className="space-y-2">{Object.entries(analytics.decision_counts || {}).map(([k, v]) => (
            <div key={k} className="flex items-center justify-between"><span className="text-gray-400 text-xs">{k.replace(/_/g, ' ')}</span><span className="text-white text-xs font-medium">{v}</span></div>
          ))}</div>
        </div>
      </div>
    </motion.div>
  );
}

function SystemHealthPage() {
  const [health, setHealth] = useState(null);
  const [metrics, setMetrics] = useState(null);
  const [loading, setLoading] = useState(true);
  useEffect(() => { Promise.allSettled([adminAPI.getSystemHealth(), adminAPI.getModelMetrics()]).then(([h, m]) => { if (h.status === 'fulfilled') setHealth(h.value.data); if (m.status === 'fulfilled') setMetrics(m.value.data); }).catch(console.error).finally(() => setLoading(false)); }, []);
  if (loading) return <div className="grid grid-cols-3 gap-4">{Array.from({ length: 3 }).map((_, i) => <SkeletonCard key={i} />)}</div>;
  if (!health) return null;
  return (
    <motion.div variants={pageVariants} initial="initial" animate="animate">
      <h1 className="text-white text-2xl font-bold tracking-tight mb-6">System Health</h1>
      <div className="grid grid-cols-3 gap-4 mb-6">
        <div className="backdrop-blur-xl bg-white/[0.03] border border-white/[0.08] rounded-2xl p-5">
          <Database className={`w-8 h-8 mb-2 ${health.database === 'connected' ? 'text-green-400' : 'text-red-400'}`} />
          <p className="text-white font-semibold text-sm">Database</p>
          <p className={`text-xs ${health.database === 'connected' ? 'text-green-400' : 'text-red-400'}`}>{health.database}</p>
        </div>
        <div className="backdrop-blur-xl bg-white/[0.03] border border-white/[0.08] rounded-2xl p-5">
          <Cpu className={`w-8 h-8 mb-2 ${health.ml_models === 'loaded' ? 'text-green-400' : 'text-yellow-400'}`} />
          <p className="text-white font-semibold text-sm">ML Models</p>
          <p className={`text-xs ${health.ml_models === 'loaded' ? 'text-green-400' : 'text-yellow-400'}`}>{health.ml_models}</p>
        </div>
        <div className="backdrop-blur-xl bg-white/[0.03] border border-white/[0.08] rounded-2xl p-5">
          <Wifi className={`w-8 h-8 mb-2 ${health.websocket_connections > 0 ? 'text-green-400' : 'text-gray-400'}`} />
          <p className="text-white font-semibold text-sm">WebSocket</p>
          <p className="text-gray-300 text-xs">{health.websocket_connections} connections</p>
        </div>
      </div>
      {metrics?.test_metrics && (
        <div className="backdrop-blur-xl bg-white/[0.03] border border-white/[0.08] rounded-2xl p-5">
          <h3 className="text-white font-semibold text-sm mb-4">Model Performance</h3>
          <div className="grid grid-cols-2 gap-4">
            {Object.entries(metrics.test_metrics).map(([model, data]) => (
              <div key={model} className="p-3 bg-white/[0.02] rounded-xl border border-white/[0.05]">
                <p className="text-white text-sm font-medium mb-2">{model}</p>
                <div className="space-y-1">{typeof data === 'object' && data !== null && Object.entries(data).slice(0, 4).map(([metric, value]) => (
                  <div key={metric} className="flex justify-between text-xs"><span className="text-gray-400">{metric}</span><span className="text-white">{typeof value === 'number' ? (value * 100).toFixed(1) + '%' : String(value)}</span></div>
                ))}</div>
              </div>
            ))}
          </div>
        </div>
      )}
    </motion.div>
  );
}

function ProtectedRoute({ children, isAuthenticated }) {
  if (!isAuthenticated) return <Navigate to="/login" />;
  return children;
}

export default function App() {
  const [admin, setAdmin] = useState(() => JSON.parse(localStorage.getItem('qb_admin') || 'null'));
  const [token, setToken] = useState(() => localStorage.getItem('qb_admin_token'));
  const isAuthenticated = !!token;
  const login = (t, a) => { localStorage.setItem('qb_admin_token', t); localStorage.setItem('qb_admin', JSON.stringify(a)); setToken(t); setAdmin(a); };
  const logout = () => { localStorage.removeItem('qb_admin_token'); localStorage.removeItem('qb_admin'); setToken(null); setAdmin(null); };

  return (
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={isAuthenticated ? <Navigate to="/dashboard" /> : <AdminLogin onLogin={login} />} />
        <Route path="/*" element={
          <ProtectedRoute isAuthenticated={isAuthenticated}>
            <AdminLayout admin={admin} onLogout={logout}>
              <Routes>
                <Route path="/dashboard" element={<LiveDashboard />} />
                <Route path="/transactions" element={<TransactionsPage />} />
                <Route path="/transaction/:id" element={<TransactionDetailPage />} />
                <Route path="/customers" element={<CustomersPage />} />
                <Route path="/cases" element={<CasesPage />} />
                <Route path="/investigations" element={<InvestigationsListPage />} />
                <Route path="/investigation/:id" element={<InvestigationDetailPage />} />
                <Route path="/analytics" element={<AnalyticsPage />} />
                <Route path="/health" element={<SystemHealthPage />} />
                <Route path="/audit-logs" element={<AuditLogsPage />} />
                <Route path="*" element={<Navigate to="/dashboard" />} />
              </Routes>
            </AdminLayout>
          </ProtectedRoute>
        } />
      </Routes>
    </BrowserRouter>
  );
}
