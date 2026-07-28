import { useState, useEffect, useCallback, useRef } from 'react';
import { BrowserRouter, Routes, Route, Navigate, useNavigate, useLocation, useParams } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell } from 'recharts';
import {
  Send, Clock, CreditCard, Phone, Receipt, Lock, Headset,
  Bell, ArrowLeft, Check, X, AlertTriangle, Eye, EyeOff,
  ChevronRight, Fingerprint, MapPin, Smartphone, LogOut, User, Shield, Loader2,
  ShieldAlert, MessageSquare, HelpCircle, AlertOctagon
} from 'lucide-react';
import { authAPI, customerAPI, transactionAPI } from './services/api';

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

function SkeletonTable({ rows = 5 }) {
  return (
    <div className="space-y-2">
      {Array.from({ length: rows }).map((_, i) => (
        <div key={i} className="relative overflow-hidden rounded-xl bg-white/[0.03] border border-white/[0.06] p-3">
          <div className="animate-pulse flex items-center gap-3">
            <div className="w-10 h-10 rounded-full bg-white/10" />
            <div className="flex-1 space-y-2">
              <div className="h-3 bg-white/10 rounded w-2/3" />
              <div className="h-2 bg-white/10 rounded w-1/3" />
            </div>
            <div className="h-4 bg-white/10 rounded w-16" />
          </div>
          <div className="absolute inset-0 -translate-x-full animate-[shimmer_2s_infinite] bg-gradient-to-r from-transparent via-white/[0.04] to-transparent" />
        </div>
      ))}
    </div>
  );
}

function Spinner({ text = 'Loading...' }) {
  return (
    <div className="min-h-screen bg-[#050816] flex flex-col items-center justify-center gap-4">
      <div className="relative">
        <div className="w-12 h-12 rounded-full border-2 border-blue-500/30 border-t-blue-500 animate-spin" />
        <div className="absolute inset-0 w-12 h-12 rounded-full border-2 border-purple-500/20 border-b-purple-500 animate-spin" style={{ animationDirection: 'reverse', animationDuration: '1.5s' }} />
      </div>
      <p className="text-gray-400 text-sm">{text}</p>
    </div>
  );
}

function useAuth() {
  const [user, setUser] = useState(() => JSON.parse(localStorage.getItem('qb_customer') || 'null'));
  const [token, setToken] = useState(() => localStorage.getItem('qb_token'));
  const login = (t, u) => { localStorage.setItem('qb_token', t); localStorage.setItem('qb_customer', JSON.stringify(u)); setToken(t); setUser(u); };
  const logout = () => { localStorage.removeItem('qb_token'); localStorage.removeItem('qb_customer'); setToken(null); setUser(null); };
  return { user, token, login, logout, isAuthenticated: !!token };
}

function SplashScreen() {
  const nav = useNavigate();
  useEffect(() => { const t = setTimeout(() => nav('/login'), 2200); return () => clearTimeout(t); }, []);
  return (
    <div className="min-h-screen bg-[#050816] flex flex-col items-center justify-center overflow-hidden relative">
      <div className="absolute inset-0 overflow-hidden">
        <div className="absolute top-1/4 left-1/4 w-64 h-64 bg-blue-500/10 rounded-full blur-[100px] animate-pulse" />
        <div className="absolute bottom-1/4 right-1/4 w-64 h-64 bg-purple-500/10 rounded-full blur-[100px] animate-pulse" style={{ animationDelay: '1s' }} />
      </div>
      <motion.div initial={{ scale: 0, rotate: -180 }} animate={{ scale: 1, rotate: 0 }} transition={{ type: 'spring', duration: 1.5 }} className="relative z-10">
        <div className="w-24 h-24 rounded-2xl bg-gradient-to-br from-blue-500 via-purple-500 to-indigo-600 flex items-center justify-center shadow-lg shadow-purple-500/25">
          <span className="text-white text-3xl font-bold tracking-tight">QB</span>
        </div>
      </motion.div>
      <motion.h1 initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.5 }} className="text-white text-3xl font-bold mt-6 tracking-tight relative z-10">
        Quantum Bank
      </motion.h1>
      <motion.p initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 0.8 }} className="text-gray-400 mt-2 text-sm relative z-10">
        AI & Quantum Powered Security
      </motion.p>
      <motion.div initial={{ width: 0 }} animate={{ width: 160 }} transition={{ delay: 1, duration: 0.8 }} className="h-1 bg-gradient-to-r from-blue-500 to-purple-600 rounded-full mt-8 relative z-10" />
    </div>
  );
}

function FrozenBanner({ reason }) {
  return (
    <motion.div initial={{ opacity: 0, y: -20 }} animate={{ opacity: 1, y: 0 }} className="bg-red-500/10 border-b border-red-500/30 px-4 py-2 flex items-center gap-2">
      <Lock className="w-4 h-4 text-red-400" />
      <p className="text-red-400 text-xs font-medium">Account Frozen: {reason || 'Suspicious activity detected'}</p>
    </motion.div>
  );
}

function FrozenOverlay({ reason, caseNumber }) {
  const nav = useNavigate();
  return (
    <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="fixed inset-0 bg-[#050816]/95 backdrop-blur-xl z-50 flex flex-col items-center justify-center p-6">
      <motion.div animate={{ scale: [1, 1.05, 1] }} transition={{ repeat: Infinity, duration: 2 }} className="w-24 h-24 rounded-full bg-red-500/20 flex items-center justify-center mb-6">
        <Lock className="w-12 h-12 text-red-500" />
      </motion.div>
      <h1 className="text-white text-2xl font-bold mb-2 text-center">Account Frozen</h1>
      <p className="text-gray-400 text-center text-sm mb-2 max-w-xs">{reason || 'Suspicious activity detected on your account'}</p>
      {caseNumber && <p className="text-yellow-400 text-sm mb-4">Case: {caseNumber}</p>}
      <p className="text-gray-500 text-xs text-center max-w-xs mb-6">Your account has been frozen for your protection. Please visit your nearest Quantum Bank branch with valid ID proof to restore access.</p>
      <div className="flex gap-3">
        <button onClick={() => nav('/support')} className="px-6 py-3 rounded-xl bg-blue-500/20 text-blue-400 font-medium text-sm">Contact Support</button>
        <button onClick={() => nav('/fraud-alerts')} className="px-6 py-3 rounded-xl bg-red-500/20 text-red-400 font-medium text-sm">View Alerts</button>
      </div>
    </motion.div>
  );
}

function LoginPage({ onLogin }) {
  const [email, setEmail] = useState('arjun@quantumbank.com');
  const [password, setPassword] = useState('password123');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const nav = useNavigate();

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError('');
    try {
      const { data } = await authAPI.login({ email, password });
      onLogin(data.access_token, data.customer);
      nav('/dashboard');
    } catch (err) {
      setError(err.response?.data?.detail || 'Login failed');
    } finally { setLoading(false); }
  };

  return (
    <div className="min-h-screen bg-[#050816] flex items-center justify-center p-6 relative overflow-hidden">
      <div className="absolute top-0 right-0 w-64 h-64 bg-blue-500/5 rounded-full blur-[80px]" />
      <div className="absolute bottom-0 left-0 w-64 h-64 bg-purple-500/5 rounded-full blur-[80px]" />
      <motion.div initial={{ opacity: 0, y: 30 }} animate={{ opacity: 1, y: 0 }} className="w-full max-w-sm relative z-10">
        <div className="text-center mb-8">
          <div className="w-16 h-16 rounded-2xl bg-gradient-to-br from-blue-500 via-purple-500 to-indigo-600 flex items-center justify-center mx-auto shadow-lg shadow-purple-500/20">
            <span className="text-white text-xl font-bold">QB</span>
          </div>
          <h1 className="text-white text-3xl font-bold mt-6 tracking-tight">Welcome Back</h1>
          <p className="text-gray-400 text-sm mt-2">Sign in to Quantum Bank</p>
        </div>
        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="text-gray-400 text-xs block mb-1.5 font-medium">Email</label>
            <input type="email" value={email} onChange={e => setEmail(e.target.value)}
              className="w-full bg-white/[0.03] border border-white/[0.08] rounded-xl px-4 py-3 text-white focus:outline-none focus:border-blue-500/50 transition placeholder-gray-600" placeholder="Enter email" />
          </div>
          <div>
            <label className="text-gray-400 text-xs block mb-1.5 font-medium">Password</label>
            <input type="password" value={password} onChange={e => setPassword(e.target.value)}
              className="w-full bg-white/[0.03] border border-white/[0.08] rounded-xl px-4 py-3 text-white focus:outline-none focus:border-blue-500/50 transition placeholder-gray-600" placeholder="Enter password" />
          </div>
          {error && <p className="text-red-400 text-sm">{error}</p>}
          <button type="submit" disabled={loading}
            className="w-full py-3.5 rounded-xl bg-gradient-to-r from-blue-500 to-purple-600 text-white font-semibold disabled:opacity-50 transition hover:shadow-lg hover:shadow-purple-500/25 active:scale-[0.98]">
            {loading ? 'Signing in...' : 'Sign In'}
          </button>
        </form>
        <p className="text-gray-600 text-xs text-center mt-6">Demo: arjun@quantumbank.com / password123</p>
      </motion.div>
    </div>
  );
}

function DashboardPage({ user, onLogout }) {
  const [account, setAccount] = useState(null);
  const [transactions, setTransactions] = useState([]);
  const [notifications, setNotifications] = useState([]);
  const [loading, setLoading] = useState(true);
  const [frozen, setFrozen] = useState(null);
  const nav = useNavigate();
  const location = useLocation();

  useEffect(() => {
    Promise.all([customerAPI.getAccount(), customerAPI.getTransactions({ limit: 5 }), customerAPI.getNotifications()])
      .then(([acc, txns, notifs]) => {
        setAccount(acc.data);
        if (acc.data.is_frozen) setFrozen({ reason: acc.data.freeze_reason });
        setTransactions(txns.data.transactions || []);
        setNotifications(notifs.data.notifications || []);
      })
      .catch(console.error)
      .finally(() => setLoading(false));
  }, []);

  const unreadCount = notifications.filter(n => !n.is_read).length;
  const hour = new Date().getHours();
  const greeting = hour < 12 ? 'Good morning' : hour < 17 ? 'Good afternoon' : 'Good evening';

  const quickActions = [
    { icon: Send, label: 'Send Money', path: '/send', color: 'from-blue-500 to-blue-600' },
    { icon: Clock, label: 'History', path: '/history', color: 'from-purple-500 to-purple-600' },
    { icon: CreditCard, label: 'Cards', path: '#', color: 'from-pink-500 to-pink-600' },
    { icon: Bell, label: 'Notifications', path: '/notifications', color: 'from-amber-500 to-amber-600' },
    { icon: Shield, label: 'Security', path: '/security', color: 'from-green-500 to-green-600' },
    { icon: User, label: 'Profile', path: '/profile', color: 'from-cyan-500 to-cyan-600' },
  ];

  const chartData = [
    { day: 'Mon', spend: 800 }, { day: 'Tue', spend: 1200 }, { day: 'Wed', spend: 600 },
    { day: 'Thu', spend: 1800 }, { day: 'Fri', spend: 950 }, { day: 'Sat', spend: 2100 }, { day: 'Sun', spend: 400 },
  ];

  if (loading) return (
    <div className="min-h-screen bg-[#050816] p-6 pt-12">
      <SkeletonCard className="mb-6" />
      <div className="grid grid-cols-3 gap-3 mb-6">
        {Array.from({ length: 6 }).map((_, i) => <div key={i} className="h-20 rounded-xl bg-white/[0.03] animate-pulse" />)}
      </div>
      <SkeletonTable rows={4} />
    </div>
  );

  return (
    <div className="min-h-screen bg-[#050816] pb-24">
      {frozen && <FrozenBanner reason={frozen.reason} />}
      <div className="p-6 pt-8">
        <div className="flex items-center justify-between mb-6">
          <div>
            <p className="text-gray-500 text-xs font-medium uppercase tracking-wider">{greeting}</p>
            <h1 className="text-white text-2xl font-bold tracking-tight mt-0.5">{user?.full_name || 'User'}</h1>
          </div>
          <div className="flex items-center gap-2">
            <button onClick={() => nav('/notifications')} className="relative w-11 h-11 rounded-xl bg-white/[0.05] border border-white/[0.08] flex items-center justify-center">
              <Bell className="w-5 h-5 text-gray-400" />
              {unreadCount > 0 && <span className="absolute -top-1 -right-1 w-5 h-5 bg-red-500 rounded-full text-white text-[10px] flex items-center justify-center font-bold">{unreadCount}</span>}
            </button>
            <button onClick={onLogout} className="w-11 h-11 rounded-xl bg-white/[0.05] border border-white/[0.08] flex items-center justify-center" title="Sign Out">
              <LogOut className="w-5 h-5 text-gray-400" />
            </button>
          </div>
        </div>

        {account && (
          <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }}
            className="relative overflow-hidden rounded-2xl border border-white/[0.08] mb-6"
            style={{ background: 'linear-gradient(135deg, rgba(59,130,246,0.15) 0%, rgba(147,51,234,0.15) 100%)' }}>
            <div className="p-6">
              <div className="flex items-center justify-between mb-1">
                <span className="text-gray-400 text-xs font-medium uppercase tracking-wider">Available Balance</span>
                <span className={`text-xs px-2.5 py-0.5 rounded-full font-medium ${account.is_frozen ? 'bg-red-500/20 text-red-400' : 'bg-green-500/20 text-green-400'}`}>
                  {account.is_frozen ? 'FROZEN' : 'ACTIVE'}
                </span>
              </div>
              <motion.p initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="text-white text-4xl font-bold mb-4 tracking-tight">{fmt(account.available_balance)}</motion.p>
              <div className="grid grid-cols-3 gap-3 text-xs">
                <div><p className="text-gray-500">Account</p><p className="text-white font-medium mt-0.5">{account.account_number}</p></div>
                <div><p className="text-gray-500">UPI</p><p className="text-white font-medium mt-0.5">{account.upi_id}</p></div>
                <div><p className="text-gray-500">IFSC</p><p className="text-white font-medium mt-0.5">{account.ifsc_code}</p></div>
              </div>
              <div className="mt-4">
                <div className="flex justify-between text-xs mb-1.5">
                  <span className="text-gray-400">Today's Spend</span>
                  <span className="text-white font-medium">{fmt(account.today_spend)} / {fmt(account.avg_daily_spend)}</span>
                </div>
                <div className="w-full bg-white/10 rounded-full h-2">
                  <motion.div initial={{ width: 0 }} animate={{ width: `${Math.min((account.today_spend / Math.max(account.avg_daily_spend, 1)) * 100, 100)}%` }}
                    transition={{ duration: 1, delay: 0.3 }}
                    className="bg-gradient-to-r from-blue-500 to-purple-500 h-2 rounded-full" />
                </div>
              </div>
            </div>
          </motion.div>
        )}

        <div className="grid grid-cols-3 gap-3 mb-6">
          {quickActions.map((action, i) => (
            <motion.button key={action.label} initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * 0.05 }}
              onClick={() => action.path !== '#' && nav(action.path)}
              className="flex flex-col items-center gap-2 p-3 rounded-xl bg-white/[0.03] border border-white/[0.06] hover:bg-white/[0.06] transition active:scale-95">
              <div className={`w-11 h-11 rounded-xl bg-gradient-to-br ${action.color} flex items-center justify-center shadow-lg`}>
                <action.icon className="w-5 h-5 text-white" />
              </div>
              <span className="text-gray-300 text-[11px] font-medium">{action.label}</span>
            </motion.button>
          ))}
        </div>

        <div className="mb-6">
          <h2 className="text-white font-semibold mb-3">Spending This Week</h2>
          <div className="rounded-2xl border border-white/[0.08] bg-white/[0.02] p-4">
            <ResponsiveContainer width="100%" height={140}>
              <BarChart data={chartData}>
                <XAxis dataKey="day" tick={{ fill: '#6b7280', fontSize: 10 }} axisLine={false} tickLine={false} />
                <YAxis hide />
                <Tooltip formatter={(v) => fmt(v)} contentStyle={{ background: '#111827', border: '1px solid rgba(255,255,255,0.1)', borderRadius: 12, color: '#fff', fontSize: 12 }} />
                <Bar dataKey="spend" radius={[6, 6, 0, 0]}>
                  {chartData.map((_, i) => <Cell key={i} fill={i === new Date().getDay() - 1 ? '#8b5cf6' : 'rgba(59,130,246,0.5)'} />)}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div>
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-white font-semibold">Recent Transactions</h2>
            <button onClick={() => nav('/history')} className="text-blue-400 text-xs font-medium hover:text-blue-300">See all</button>
          </div>
          {transactions.length === 0 ? (
            <div className="text-center py-8 text-gray-600 text-sm">No transactions yet</div>
          ) : (
            <div className="space-y-2">
              {transactions.map((tx, i) => (
                <motion.div key={tx.id} initial={{ opacity: 0, x: -10 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: i * 0.05 }}
                  onClick={() => nav(`/transaction/${tx.transaction_id}`)}
                  className="flex items-center gap-3 p-3.5 rounded-xl bg-white/[0.03] border border-white/[0.06] hover:bg-white/[0.06] transition cursor-pointer active:scale-[0.98]">
                  <div className={`w-10 h-10 rounded-full flex items-center justify-center ${tx.is_sender ? 'bg-red-500/15' : 'bg-green-500/15'}`}>
                    {tx.is_sender ? <ArrowLeft className="w-4 h-4 text-red-400" /> : <Check className="w-4 h-4 text-green-400" />}
                  </div>
                  <div className="flex-1 min-w-0">
                    <p className="text-white text-sm font-medium truncate">{tx.receiver_name || tx.merchant_name}</p>
                    <p className="text-gray-500 text-xs mt-0.5">{tx.merchant_category} • {tx.initiated_at ? new Date(tx.initiated_at).toLocaleDateString('en-IN') : ''}</p>
                  </div>
                  <div className="text-right">
                    <p className={`font-semibold text-sm ${tx.is_sender ? 'text-red-400' : 'text-green-400'}`}>
                      {tx.is_sender ? '-' : '+'}{fmt(tx.amount)}
                    </p>
                    <span className={`text-[10px] px-1.5 py-0.5 rounded font-medium ${tx.status === 'COMPLETED' ? 'bg-green-500/15 text-green-400' : tx.status === 'FRAUD_BLOCKED' ? 'bg-red-500/15 text-red-400' : 'bg-yellow-500/15 text-yellow-400'}`}>
                      {tx.status}
                    </span>
                  </div>
                </motion.div>
              ))}
            </div>
          )}
        </div>
      </div>

      <BottomNav />
    </div>
  );
}

function BottomNav() {
  const nav = useNavigate();
  const location = useLocation();
  const tabs = [
    { icon: CreditCard, label: 'Home', path: '/dashboard' },
    { icon: Send, label: 'Send', path: '/send' },
    { icon: Clock, label: 'History', path: '/history' },
    { icon: User, label: 'Profile', path: '/profile' },
  ];
  return (
    <div className="fixed bottom-0 left-0 right-0 z-40">
      <div className="max-w-md mx-auto px-4 pb-4">
        <div className="bg-[#0a0e1a]/95 backdrop-blur-xl border border-white/[0.08] rounded-2xl px-2 py-2 flex justify-around shadow-2xl shadow-black/50">
          {tabs.map(tab => {
            const active = location.pathname === tab.path;
            return (
              <button key={tab.label} onClick={() => nav(tab.path)}
                className={`flex flex-col items-center gap-1 px-4 py-2 rounded-xl transition relative ${active ? 'text-blue-500' : 'text-gray-500'}`}>
                {active && <motion.div layoutId="navIndicator" className="absolute -top-1 w-6 h-0.5 bg-gradient-to-r from-blue-500 to-purple-500 rounded-full" />}
                <tab.icon className="w-5 h-5" />
                <span className="text-[10px] font-medium">{tab.label}</span>
              </button>
            );
          })}
        </div>
      </div>
    </div>
  );
}

function PaymentProcessingOverlay({ result, onComplete }) {
  const [step, setStep] = useState(0);
  const steps = [
    { label: 'Payment Initiated', icon: Check, color: 'text-green-400' },
    { label: 'Encrypting Transaction', icon: Lock, color: 'text-blue-400' },
    { label: 'Verifying Identity', icon: Fingerprint, color: 'text-blue-400' },
    { label: 'AI Risk Analysis', icon: Shield, color: 'text-purple-400' },
    { label: 'Quantum Analysis', icon: ShieldAlert, color: 'text-purple-400' },
    { label: 'Fraud Detection', icon: Shield, color: 'text-green-400' },
    { label: 'Final Decision', icon: result?.status === 'SUCCESS' ? Check : X, color: result?.status === 'SUCCESS' ? 'text-green-400' : 'text-red-400' },
    { label: result?.status === 'SUCCESS' ? 'Payment Authorized' : 'Payment Declined', icon: result?.status === 'SUCCESS' ? Check : X, color: result?.status === 'SUCCESS' ? 'text-green-400' : 'text-red-400' },
  ];

  useEffect(() => {
    if (step < steps.length - 1) {
      const t = setTimeout(() => setStep(s => s + 1), 400 + Math.random() * 200);
      return () => clearTimeout(t);
    } else {
      const t = setTimeout(onComplete, 800);
      return () => clearTimeout(t);
    }
  }, [step]);

  return (
    <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="fixed inset-0 bg-[#050816]/95 backdrop-blur-xl z-50 flex items-center justify-center p-6">
      <div className="w-full max-w-sm">
        <div className="rounded-2xl border border-white/[0.1] bg-white/[0.03] p-6">
          <h3 className="text-white text-center font-bold text-lg mb-6">Processing Payment</h3>
          <div className="space-y-1">
            {steps.map((s, i) => (
              <motion.div key={i} initial={{ opacity: 0, x: -10 }} animate={{ opacity: i <= step ? 1 : 0.3, x: 0 }}
                className="flex items-center gap-3 py-2">
                <div className={`w-8 h-8 rounded-full flex items-center justify-center ${i < step ? 'bg-green-500/20' : i === step ? 'bg-blue-500/20' : 'bg-white/5'}`}>
                  {i < step ? (
                    <Check className="w-4 h-4 text-green-400" />
                  ) : i === step ? (
                    <motion.div animate={{ rotate: 360 }} transition={{ repeat: Infinity, duration: 1, ease: 'linear' }}>
                      <s.icon className={`w-4 h-4 ${s.color}`} />
                    </motion.div>
                  ) : (
                    <div className="w-2 h-2 rounded-full bg-white/20" />
                  )}
                </div>
                <div className="flex-1">
                  <p className={`text-sm font-medium ${i <= step ? 'text-white' : 'text-gray-600'}`}>{s.label}</p>
                </div>
                {i < step && <Check className="w-4 h-4 text-green-400" />}
              </motion.div>
            ))}
          </div>
        </div>
      </div>
    </motion.div>
  );
}

function PinVerificationOverlay({ step: currentStep, success }) {
  const steps = [
    { label: 'Verifying PIN...', icon: Lock, color: 'text-blue-400' },
    { label: 'Encrypting credentials...', icon: Shield, color: 'text-purple-400' },
    { label: 'Authenticating...', icon: Fingerprint, color: 'text-blue-400' },
  ];

  return (
    <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
      className="fixed inset-0 bg-[#050816]/95 backdrop-blur-xl z-50 flex items-center justify-center p-6">
      <div className="text-center">
        {success === null ? (
          <>
            <motion.div animate={{ scale: [1, 1.1, 1] }} transition={{ repeat: Infinity, duration: 1.5 }}
              className="w-20 h-20 rounded-full bg-blue-500/20 flex items-center justify-center mx-auto mb-6">
              {(() => { const Icon = steps[currentStep]?.icon || Lock; return <Icon className="w-10 h-10 text-blue-400" />; })()}
            </motion.div>
            <p className="text-white text-lg font-bold mb-2">{steps[currentStep]?.label || 'Processing...'}</p>
            <div className="w-48 bg-white/10 rounded-full h-1.5 mx-auto mt-4">
              <motion.div initial={{ width: 0 }} animate={{ width: `${((currentStep + 1) / steps.length) * 100}%` }}
                transition={{ duration: 0.5 }}
                className="bg-gradient-to-r from-blue-500 to-purple-500 h-1.5 rounded-full" />
            </div>
          </>
        ) : success ? (
          <motion.div initial={{ scale: 0 }} animate={{ scale: 1 }} transition={{ type: 'spring' }}>
            <div className="w-20 h-20 rounded-full bg-green-500 flex items-center justify-center mx-auto mb-4">
              <Check className="w-10 h-10 text-white" />
            </div>
            <p className="text-green-400 text-lg font-bold">PIN Verified</p>
          </motion.div>
        ) : (
          <motion.div initial={{ scale: 0 }} animate={{ scale: 1 }} transition={{ type: 'spring' }}>
            <div className="w-20 h-20 rounded-full bg-red-500 flex items-center justify-center mx-auto mb-4">
              <X className="w-10 h-10 text-white" />
            </div>
            <p className="text-red-400 text-lg font-bold">Incorrect PIN</p>
          </motion.div>
        )}
      </div>
    </motion.div>
  );
}

function SendMoneyPage() {
  const [step, setStep] = useState(1);
  const [receiverUpi, setReceiverUpi] = useState('');
  const [receiverName, setReceiverName] = useState('');
  const [amount, setAmount] = useState('');
  const [pin, setPin] = useState('');
  const [pinAttempts, setPinAttempts] = useState(0);
  const [showPinVerify, setShowPinVerify] = useState(false);
  const [pinVerifyStep, setPinVerifyStep] = useState(0);
  const [pinSuccess, setPinSuccess] = useState(null);
  const [showPaymentProcessing, setShowPaymentProcessing] = useState(false);
  const [processing, setProcessing] = useState(false);
  const [result, setResult] = useState(null);
  const [otpTxnId, setOtpTxnId] = useState('');
  const [otpCode, setOtp] = useState('');
  const [otpError, setOtpError] = useState('');
  const [otpTimer, setOtpTimer] = useState(300);
  const [bioTxnId, setBioTxnId] = useState('');
  const [frozen, setFrozen] = useState(null);
  const [accountFrozen, setAccountFrozen] = useState(false);
  const nav = useNavigate();

  useEffect(() => {
    customerAPI.getAccount().then(({ data }) => {
      if (data.is_frozen) {
        setAccountFrozen(true);
        setFrozen({ reason: data.freeze_reason });
      }
    }).catch(() => {});
  }, []);

  useEffect(() => {
    if (otpTimer > 0 && result?.status === 'OTP_REQUIRED') {
      const t = setTimeout(() => setOtpTimer(otpTimer - 1), 1000);
      return () => clearTimeout(t);
    }
    if (otpTimer === 0 && result?.status === 'OTP_REQUIRED') {
      transactionAPI.cancelOTP({ transaction_id: otpTxnId }).then(({ data }) => {
        setFrozen({ case_number: data.case_number, message: data.message || 'Transaction cancelled — OTP not entered within the allowed time' });
        setAccountFrozen(true);
      }).catch(() => {
        setFrozen({ message: 'Transaction cancelled — OTP not entered within the allowed time' });
        setAccountFrozen(true);
      });
    }
  }, [otpTimer, result]);

  const lookupReceiver = () => {
    if (receiverUpi) {
      const name = receiverUpi.split('@')[0].replace(/[._]/g, ' ').replace(/\b\w/g, c => c.toUpperCase());
      setReceiverName(name);
      setStep(2);
    }
  };

  const submitTransaction = async () => {
    setProcessing(true);
    try {
      const { data } = await transactionAPI.initiate({
        sender_upi_id: JSON.parse(localStorage.getItem('qb_customer'))?.email?.split('@')[0] + '@quantumbank' || 'arjun@quantumbank',
        receiver_upi_id: receiverUpi,
        amount: parseFloat(amount),
        pin: pin,
        device_fingerprint: 'web-' + navigator.userAgent.substr(0, 20),
        latitude: 13.0827,
        longitude: 80.2707,
        ip_address: '127.0.0.1',
        hour: new Date().getHours(),
        merchant_name: receiverName,
        merchant_category: 'General',
        merchant_risk_score: 0.2,
      });

      setResult(data);
      if (data.status === 'OTP_REQUIRED') {
        setOtpTxnId(data.transaction_id);
        setOtpTimer(300);
        setStep(5);
      } else if (data.status === 'BIOMETRIC_REQUIRED') {
        setBioTxnId(data.transaction_id);
        setStep(6);
      } else if (data.status === 'ACCOUNT_FROZEN' || data.status === 'FROZEN') {
        setFrozen(data);
        setAccountFrozen(true);
        setStep(7);
      } else if (data.status === 'SUCCESS') {
        setShowPaymentProcessing(true);
      }
    } catch (err) {
      const detail = err.response?.data?.detail || 'Transaction failed';
      if (detail.includes('frozen')) {
        setFrozen({ message: detail });
        setAccountFrozen(true);
        setStep(7);
      } else {
        setResult({ status: 'ERROR', message: detail });
        setStep(4);
      }
    } finally { setProcessing(false); }
  };

  const handlePinConfirm = () => {
    setShowPinVerify(true);
    setPinVerifyStep(0);
    const timers = [
      setTimeout(() => setPinVerifyStep(1), 800),
      setTimeout(() => setPinVerifyStep(2), 1600),
      setTimeout(() => {
        setPinSuccess(true);
        setTimeout(() => {
          setShowPinVerify(false);
          setPinSuccess(null);
          submitTransaction();
        }, 600);
      }, 2300),
    ];
    return () => timers.forEach(clearTimeout);
  };

  const handlePinFailure = () => {
    setShowPinVerify(true);
    setPinSuccess(false);
    const newAttempts = pinAttempts + 1;
    setPinAttempts(newAttempts);
    setTimeout(() => {
      setShowPinVerify(false);
      setPinSuccess(null);
      setPin('');
      if (newAttempts >= 3) {
        setFrozen({ message: 'Account frozen due to multiple wrong PIN attempts' });
        setAccountFrozen(true);
        setStep(7);
      }
    }, 1000);
  };

  const submitOTP = async () => {
    try {
      const { data } = await transactionAPI.verifyOTP({ transaction_id: otpTxnId, otp_entered: otpCode, device_fingerprint: 'web' });
      if (data.status === 'SUCCESS') {
        setResult(data);
        setShowPaymentProcessing(true);
      } else if (data.status === 'WRONG_OTP') {
        setOtpError(data.message);
        setOtp('');
      } else if (data.status?.includes('FREEZE')) {
        setFrozen(data);
        setAccountFrozen(true);
        setStep(7);
      }
    } catch (err) {
      setOtpError(err.response?.data?.detail || 'OTP verification failed');
    }
  };

  const submitBiometric = async () => {
    try {
      const { data } = await transactionAPI.verifyBiometric({ transaction_id: bioTxnId, biometric_type: 'fingerprint', result: 'SUCCESS', confidence_score: 0.95 });
      if (data.status === 'SUCCESS') {
        setResult(data);
        setShowPaymentProcessing(true);
      } else {
        setFrozen(data);
        setAccountFrozen(true);
        setStep(7);
      }
    } catch (err) {
      setFrozen({ message: err.response?.data?.detail || 'Biometric failed' });
      setAccountFrozen(true);
      setStep(7);
    }
  };

  if (accountFrozen && frozen) return <FrozenOverlay reason={frozen.reason || frozen.message} caseNumber={frozen.case_number} />;

  return (
    <div className="min-h-screen bg-[#050816] p-6">
      {showPinVerify && <PinVerificationOverlay step={pinVerifyStep} success={pinSuccess} />}
      {showPaymentProcessing && <PaymentProcessingOverlay result={result} onComplete={() => { setShowPaymentProcessing(false); setStep(4); }} />}

      <div className="flex items-center gap-3 mb-8">
        <button onClick={() => step > 1 && step < 4 ? setStep(step - 1) : nav(-1)} className="w-10 h-10 rounded-xl bg-white/[0.05] border border-white/[0.08] flex items-center justify-center">
          <ArrowLeft className="w-5 h-5 text-white" />
        </button>
        <h1 className="text-white text-xl font-bold tracking-tight">
          {step === 1 ? 'Send Money' : step === 2 ? 'Enter Amount' : step === 3 ? 'Confirm Payment' : step === 5 ? 'Enter OTP' : step === 6 ? 'Biometric' : 'Status'}
        </h1>
      </div>

      <AnimatePresence mode="wait">
        {step === 1 && (
          <motion.div key="step1" variants={pageVariants} initial="initial" animate="animate" exit="exit">
            <label className="text-gray-400 text-xs block mb-2 font-medium">Receiver UPI ID</label>
            <input value={receiverUpi} onChange={e => setReceiverUpi(e.target.value)} placeholder="name@quantumbank"
              className="w-full bg-white/[0.03] border border-white/[0.08] rounded-xl px-4 py-3.5 text-white text-lg focus:outline-none focus:border-blue-500/50 mb-4 transition" />
            {receiverName && <p className="text-green-400 text-sm mb-4 font-medium">Sending to: {receiverName}</p>}
            <button onClick={lookupReceiver} disabled={!receiverUpi}
              className="w-full py-3.5 rounded-xl bg-gradient-to-r from-blue-500 to-purple-600 text-white font-semibold disabled:opacity-50 active:scale-[0.98] transition">Continue</button>
            <p className="text-gray-600 text-xs mt-4 text-center">Try: priya@quantumbank or vikram@quantumbank</p>
          </motion.div>
        )}

        {step === 2 && (
          <motion.div key="step2" variants={pageVariants} initial="initial" animate="animate" exit="exit">
            <p className="text-gray-500 text-center mb-4 text-sm">Sending to <span className="text-white font-medium">{receiverName}</span></p>
            <div className="text-center mb-8">
              <span className="text-gray-500 text-3xl">₹</span>
              <input value={amount} onChange={e => setAmount(e.target.value.replace(/[^0-9.]/g, ''))}
                className="bg-transparent text-white text-5xl font-bold w-48 text-center focus:outline-none border-b-2 border-blue-500/50 pb-1 transition" placeholder="0" />
            </div>
            <div className="flex gap-2 justify-center mb-8">
              {[100, 500, 1000, 5000].map(v => (
                <button key={v} onClick={() => setAmount(String(v))} className="px-4 py-2 rounded-full bg-white/[0.05] border border-white/[0.08] text-white text-sm hover:bg-white/[0.08] transition">{fmt(v)}</button>
              ))}
            </div>
            <button onClick={() => amount && parseFloat(amount) > 0 && setStep(3)} disabled={!amount}
              className="w-full py-3.5 rounded-xl bg-gradient-to-r from-blue-500 to-purple-600 text-white font-semibold disabled:opacity-50 active:scale-[0.98] transition">Continue</button>
          </motion.div>
        )}

        {step === 3 && (
          <motion.div key="step3" variants={pageVariants} initial="initial" animate="animate" exit="exit">
            <div className="text-center mb-2">
              <p className="text-white text-sm">Paying <span className="font-bold">{fmt(parseFloat(amount))}</span></p>
              <p className="text-gray-500 text-xs mt-1">to {receiverName}</p>
            </div>
            <p className="text-white text-center text-sm mb-6 font-medium">Enter your 6-digit UPI PIN</p>
            <div className="flex justify-center gap-3 mb-6">
              {[0,1,2,3,4,5].map(i => (
                <div key={i} className={`w-11 h-11 rounded-full border-2 flex items-center justify-center transition-all ${i < pin.length ? 'border-blue-500 bg-blue-500/20 shadow-lg shadow-blue-500/20' : 'border-white/10'}`}>
                  {i < pin.length && <motion.div initial={{ scale: 0 }} animate={{ scale: 1 }} className="w-3 h-3 rounded-full bg-white" />}
                </div>
              ))}
            </div>
            {pinAttempts > 0 && <p className="text-red-400 text-xs text-center mb-4">{3 - pinAttempts} attempts remaining</p>}
            <div className="grid grid-cols-3 gap-2 max-w-xs mx-auto mb-6">
              {[1,2,3,4,5,6,7,8,9,'',0,'⌫'].map((n, i) => (
                <button key={i} onClick={() => {
                  if (n === '⌫') setPin(p => p.slice(0, -1));
                  else if (n !== '' && pin.length < 6) setPin(pin + n);
                }} className={`h-13 rounded-xl text-white text-lg font-semibold ${n === '' ? '' : 'bg-white/[0.05] border border-white/[0.06] hover:bg-white/[0.08] active:scale-95'} transition`}>
                  {n}
                </button>
              ))}
            </div>
            <button onClick={handlePinConfirm} disabled={pin.length !== 6}
              className="w-full py-3.5 rounded-xl bg-gradient-to-r from-blue-500 to-purple-600 text-white font-semibold disabled:opacity-50 active:scale-[0.98] transition mb-3">
              Confirm Payment
            </button>
            <button onClick={() => { setPin(''); setStep(2); }}
              className="w-full py-3 rounded-xl border border-white/10 text-gray-400 font-medium text-sm hover:bg-white/[0.03] transition">Cancel</button>
          </motion.div>
        )}

        {step === 4 && (
          <motion.div key="step4" initial={{ scale: 0.8, opacity: 0 }} animate={{ scale: 1, opacity: 1 }} className="flex flex-col items-center justify-center min-h-[60vh]">
            {result?.status === 'SUCCESS' ? (
              <>
                <motion.div initial={{ scale: 0 }} animate={{ scale: 1 }} transition={{ type: 'spring', duration: 0.6 }}
                  className="w-20 h-20 rounded-full bg-green-500 flex items-center justify-center mb-4 shadow-lg shadow-green-500/30">
                  <Check className="w-10 h-10 text-white" />
                </motion.div>
                <h2 className="text-white text-xl font-bold mb-2">Payment Successful!</h2>
                <p className="text-gray-400 text-sm mb-1">{fmt(parseFloat(amount))} sent to {receiverName}</p>
                <p className="text-gray-600 text-xs">{result.transaction_id}</p>
                <button onClick={() => nav('/dashboard')} className="mt-8 px-8 py-3 rounded-xl bg-gradient-to-r from-blue-500 to-purple-600 text-white font-semibold active:scale-[0.98] transition">Done</button>
              </>
            ) : (
              <>
                <motion.div initial={{ scale: 0 }} animate={{ scale: 1 }} transition={{ type: 'spring' }}
                  className="w-20 h-20 rounded-full bg-red-500/20 flex items-center justify-center mb-4">
                  <AlertTriangle className="w-10 h-10 text-red-400" />
                </motion.div>
                <h2 className="text-white text-xl font-bold mb-2">{result?.message || 'Transaction Failed'}</h2>
                <button onClick={() => nav('/dashboard')} className="mt-6 px-8 py-3 rounded-xl bg-white/[0.05] border border-white/[0.08] text-white font-semibold">Back to Dashboard</button>
              </>
            )}
          </motion.div>
        )}

        {step === 5 && (
          <motion.div key="step5" variants={pageVariants} initial="initial" animate="animate" exit="exit">
            <div className="text-center mb-6">
              <div className="w-16 h-16 rounded-2xl bg-blue-500/20 flex items-center justify-center mx-auto mb-3">
                <Shield className="w-8 h-8 text-blue-400" />
              </div>
              <h2 className="text-white text-lg font-bold">Security Verification</h2>
              <p className="text-gray-400 text-sm mt-1">OTP sent to {result?.otp_sent_to}</p>
            </div>
            <div className="flex justify-center gap-3 mb-4">
              {[0,1,2,3,4,5].map(i => (
                <input key={i} maxLength={1} value={otpCode[i] || ''} onChange={e => {
                  const val = e.target.value.replace(/[^0-9]/g, '');
                  const newOtp = otpCode.split('');
                  newOtp[i] = val;
                  setOtp(newOtp.join(''));
                  if (val && e.target.nextElementSibling) e.target.nextElementSibling.focus();
                }} className="w-12 h-12 text-center text-white text-xl bg-white/[0.03] border border-white/[0.08] rounded-xl focus:border-blue-500/50 focus:outline-none transition" />
              ))}
            </div>
            <div className="text-center mb-6">
              <svg className="w-16 h-16 mx-auto" viewBox="0 0 36 36">
                <circle cx="18" cy="18" r="16" fill="none" stroke="rgba(255,255,255,0.1)" strokeWidth="2" />
                <circle cx="18" cy="18" r="16" fill="none" stroke="#3b82f6" strokeWidth="2" strokeDasharray={100} strokeDashoffset={100 - (otpTimer / 300) * 100} strokeLinecap="round" transform="rotate(-90 18 18)" />
                <text x="18" y="22" textAnchor="middle" fill="white" fontSize="10" fontWeight="bold">{Math.floor(otpTimer / 60)}:{String(otpTimer % 60).padStart(2, '0')}</text>
              </svg>
            </div>
            {otpError && <p className="text-red-400 text-sm text-center mb-4">{otpError}</p>}
            <button onClick={submitOTP} disabled={otpCode.length !== 6}
              className="w-full py-3.5 rounded-xl bg-gradient-to-r from-blue-500 to-purple-600 text-white font-semibold disabled:opacity-50 active:scale-[0.98] transition">Verify OTP</button>
          </motion.div>
        )}

        {step === 6 && (
          <motion.div key="step6" initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="flex flex-col items-center justify-center min-h-[60vh]">
            <motion.div animate={{ scale: [1, 1.1, 1] }} transition={{ repeat: Infinity, duration: 2 }}
              className="w-24 h-24 rounded-full bg-blue-500/20 flex items-center justify-center mb-6">
              <Fingerprint className="w-12 h-12 text-blue-500" />
            </motion.div>
            <h2 className="text-white text-lg font-bold mb-2">Biometric Verification</h2>
            <p className="text-gray-400 text-sm mb-6">Place your finger on the sensor</p>
            <button onClick={submitBiometric}
              className="px-8 py-3 rounded-xl bg-gradient-to-r from-blue-500 to-purple-600 text-white font-semibold active:scale-[0.98] transition">Authenticate</button>
          </motion.div>
        )}

        {step === 7 && frozen && (
          <motion.div key="step7" variants={pageVariants} initial="initial" animate="animate" exit="exit"
            className="flex flex-col items-center justify-center min-h-[60vh]">
            <motion.div animate={{ rotate: [0, 5, -5, 0] }} transition={{ repeat: Infinity, duration: 0.5 }}
              className="w-20 h-20 rounded-full bg-red-500/20 flex items-center justify-center mb-4">
              <Lock className="w-10 h-10 text-red-500" />
            </motion.div>
            <h2 className="text-red-400 text-xl font-bold mb-2">Account Frozen</h2>
            <p className="text-gray-400 text-center text-sm mb-2 max-w-xs">{frozen.message || 'Suspicious activity detected'}</p>
            {frozen.case_number && <p className="text-yellow-400 text-sm mb-4">Case: {frozen.case_number}</p>}
            <p className="text-gray-600 text-xs text-center max-w-xs mb-6">Please visit your nearest Quantum Bank branch with valid ID proof.</p>
            <button onClick={() => nav('/dashboard')} className="px-8 py-3 rounded-xl bg-white/[0.05] border border-white/[0.08] text-white font-semibold">Back to Dashboard</button>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}

function HistoryPage() {
  const [transactions, setTransactions] = useState([]);
  const [filter, setFilter] = useState('all');
  const [loading, setLoading] = useState(true);
  const nav = useNavigate();

  useEffect(() => {
    customerAPI.getTransactions({ limit: 50 }).then(({ data }) => setTransactions(data.transactions || [])).catch(console.error).finally(() => setLoading(false));
  }, []);

  const filtered = filter === 'all' ? transactions : transactions.filter(tx => {
    if (filter === 'fraud') return tx.status === 'FRAUD_BLOCKED';
    if (filter === 'pending') return tx.status !== 'COMPLETED' && tx.status !== 'FRAUD_BLOCKED';
    return tx.status === 'COMPLETED';
  });

  return (
    <div className="min-h-screen bg-[#050816] p-6 pb-24">
      <div className="flex items-center gap-3 mb-6">
        <button onClick={() => nav(-1)} className="w-10 h-10 rounded-xl bg-white/[0.05] border border-white/[0.08] flex items-center justify-center"><ArrowLeft className="w-5 h-5 text-white" /></button>
        <h1 className="text-white text-xl font-bold tracking-tight">Transaction History</h1>
      </div>
      <div className="flex gap-2 mb-6 overflow-x-auto pb-2">
        {['all', 'completed', 'pending', 'fraud'].map(f => (
          <button key={f} onClick={() => setFilter(f)} className={`px-4 py-2 rounded-full text-xs font-medium whitespace-nowrap transition ${filter === f ? 'bg-blue-500 text-white shadow-lg shadow-blue-500/25' : 'bg-white/[0.03] border border-white/[0.06] text-gray-400'}`}>
            {f.charAt(0).toUpperCase() + f.slice(1)}
          </button>
        ))}
      </div>
      {loading ? <SkeletonTable rows={6} /> : (
        <div className="space-y-2">
          {filtered.map((tx, i) => (
            <motion.div key={tx.id} initial={{ opacity: 0, y: 5 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * 0.03 }}
              onClick={() => nav(`/transaction/${tx.transaction_id}`)}
              className="flex items-center gap-3 p-3.5 rounded-xl bg-white/[0.03] border border-white/[0.06] cursor-pointer hover:bg-white/[0.06] transition active:scale-[0.98]">
              <div className={`w-10 h-10 rounded-full flex items-center justify-center ${tx.is_sender ? 'bg-red-500/15' : 'bg-green-500/15'}`}>
                {tx.is_sender ? <ArrowLeft className="w-4 h-4 text-red-400" /> : <Check className="w-4 h-4 text-green-400" />}
              </div>
              <div className="flex-1 min-w-0">
                <p className="text-white text-sm font-medium truncate">{tx.receiver_name || tx.merchant_name}</p>
                <p className="text-gray-500 text-xs mt-0.5">{tx.initiated_at ? new Date(tx.initiated_at).toLocaleString('en-IN') : ''}</p>
              </div>
              <div className="text-right">
                <p className={`font-semibold text-sm ${tx.is_sender ? 'text-red-400' : 'text-green-400'}`}>{tx.is_sender ? '-' : '+'}{fmt(tx.amount)}</p>
                <span className={`text-[10px] px-1.5 py-0.5 rounded font-medium ${tx.status === 'COMPLETED' ? 'bg-green-500/15 text-green-400' : tx.status === 'FRAUD_BLOCKED' ? 'bg-red-500/15 text-red-400' : 'bg-yellow-500/15 text-yellow-400'}`}>{tx.status}</span>
              </div>
            </motion.div>
          ))}
          {filtered.length === 0 && <p className="text-gray-600 text-center py-8">No transactions found</p>}
        </div>
      )}
    </div>
  );
}

function TransactionDetailPage() {
  const { id } = useParams();
  const [tx, setTx] = useState(null);
  const nav = useNavigate();

  useEffect(() => { transactionAPI.getTransaction(id).then(({ data }) => setTx(data)).catch(console.error); }, [id]);

  if (!tx) return <div className="min-h-screen bg-[#050816] p-6"><SkeletonCard className="h-40 mb-4" /><SkeletonCard className="h-60" /></div>;

  return (
    <div className="min-h-screen bg-[#050816] p-6 pb-24">
      <div className="flex items-center gap-3 mb-6">
        <button onClick={() => nav(-1)} className="w-10 h-10 rounded-xl bg-white/[0.05] border border-white/[0.08] flex items-center justify-center"><ArrowLeft className="w-5 h-5 text-white" /></button>
        <h1 className="text-white text-xl font-bold tracking-tight">Transaction Details</h1>
      </div>
      <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} className="rounded-2xl border border-white/[0.08] bg-white/[0.02] p-5 mb-4">
        <div className="flex items-center justify-between mb-3">
          <span className={`px-3 py-1 rounded-full text-xs font-medium ${tx.status === 'COMPLETED' ? 'bg-green-500/15 text-green-400' : tx.status === 'FRAUD_BLOCKED' ? 'bg-red-500/15 text-red-400' : 'bg-yellow-500/15 text-yellow-400'}`}>{tx.status}</span>
          <span className="text-gray-500 text-xs">{tx.risk_tier}</span>
        </div>
        <p className="text-white text-3xl font-bold mb-1 tracking-tight">{fmt(tx.amount)}</p>
        <p className="text-gray-400 text-sm">To: {tx.receiver_name} ({tx.receiver_upi_id})</p>
        <p className="text-gray-600 text-xs mt-2 font-mono">{tx.transaction_id}</p>
        <p className="text-gray-600 text-xs">{tx.initiated_at ? new Date(tx.initiated_at).toLocaleString('en-IN') : ''}</p>
      </motion.div>

      {tx.risk_details && (
        <div className="rounded-2xl border border-white/[0.08] bg-white/[0.02] p-5 mb-4">
          <h3 className="text-white font-semibold mb-3">AI Risk Analysis</h3>
          <div className="space-y-2.5">
            {[
              { label: 'Rule Engine', score: tx.risk_details.rule_engine_score },
              { label: 'XGBoost', score: tx.risk_details.xgboost_score },
              { label: 'AutoEncoder', score: tx.risk_details.autoencoder_score },
              { label: 'Graph AI', score: tx.risk_details.graph_ai_score },
              { label: 'SVM', score: tx.risk_details.classical_svm_score },
              { label: 'Core Fusion', score: tx.risk_details.core_fusion_score },
            ].map(m => (
              <div key={m.label} className="flex items-center gap-3">
                <span className="text-gray-400 text-xs w-24">{m.label}</span>
                <div className="flex-1 bg-white/10 rounded-full h-1.5">
                  <div className={`h-1.5 rounded-full ${m.score > 0.7 ? 'bg-red-500' : m.score > 0.3 ? 'bg-yellow-500' : 'bg-green-500'}`} style={{ width: `${m.score * 100}%` }} />
                </div>
                <span className="text-white text-xs w-12 text-right">{(m.score * 100).toFixed(1)}%</span>
              </div>
            ))}
          </div>
          {tx.risk_details.quantum_invoked && (
            <div className="mt-3 p-2 bg-purple-500/10 rounded-lg border border-purple-500/20">
              <p className="text-purple-400 text-xs font-medium">Quantum Shadow: {(tx.risk_details.quantum_score * 100).toFixed(1)}%</p>
            </div>
          )}
          <div className="mt-3 p-3 bg-white/[0.03] rounded-lg">
            <p className="text-white text-sm font-medium">Final Risk: {(tx.final_risk_score * 100).toFixed(1)}%</p>
            {tx.fraud_category && <p className="text-red-400 text-xs mt-1">{tx.fraud_category}</p>}
          </div>
        </div>
      )}

      {tx.risk_details?.evidence && (
        <div className="rounded-2xl border border-white/[0.08] bg-white/[0.02] p-5">
          <h3 className="text-white font-semibold mb-3">Evidence</h3>
          <div className="space-y-1.5">
            {(typeof tx.risk_details.evidence === 'string' ? JSON.parse(tx.risk_details.evidence || '[]') : tx.risk_details.evidence || []).map((e, i) => (
              <div key={i} className="flex items-start gap-2 p-2 bg-white/[0.03] rounded-lg">
                <AlertTriangle className="w-3.5 h-3.5 text-yellow-400 mt-0.5 flex-shrink-0" />
                <span className="text-gray-300 text-xs">{typeof e === 'string' ? e : e.message || JSON.stringify(e)}</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

function NotificationsPage() {
  const [notifications, setNotifications] = useState([]);
  const [loading, setLoading] = useState(true);
  const nav = useNavigate();

  useEffect(() => { customerAPI.getNotifications().then(({ data }) => setNotifications(data.notifications || [])).catch(console.error).finally(() => setLoading(false)); }, []);

  const markRead = (id) => { customerAPI.markRead(id).then(() => setNotifications(prev => prev.map(n => n.id === id ? { ...n, is_read: true } : n))); };

  return (
    <div className="min-h-screen bg-[#050816] p-6 pb-24">
      <div className="flex items-center gap-3 mb-6">
        <button onClick={() => nav(-1)} className="w-10 h-10 rounded-xl bg-white/[0.05] border border-white/[0.08] flex items-center justify-center"><ArrowLeft className="w-5 h-5 text-white" /></button>
        <h1 className="text-white text-xl font-bold tracking-tight">Notifications</h1>
      </div>
      {loading ? <SkeletonTable rows={4} /> : (
        <div className="space-y-2">
          {notifications.map((n, i) => (
            <motion.div key={n.id} initial={{ opacity: 0, x: -10 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: i * 0.03 }}
              onClick={() => !n.is_read && markRead(n.id)}
              className={`p-4 rounded-xl transition cursor-pointer ${n.is_read ? 'bg-white/[0.02] border border-white/[0.04]' : 'bg-blue-500/5 border border-blue-500/20'}`}>
              <div className="flex items-start gap-3">
                {!n.is_read && <div className="w-2 h-2 rounded-full bg-blue-500 mt-2 flex-shrink-0" />}
                <div>
                  <p className="text-white text-sm font-medium">{n.title}</p>
                  <p className="text-gray-400 text-xs mt-1">{n.message}</p>
                  <p className="text-gray-600 text-xs mt-1">{n.sent_at ? new Date(n.sent_at).toLocaleString('en-IN') : ''}</p>
                </div>
              </div>
            </motion.div>
          ))}
          {notifications.length === 0 && <p className="text-gray-600 text-center py-8">No notifications</p>}
        </div>
      )}
    </div>
  );
}

function ProfilePage({ user, onLogout }) {
  const [account, setAccount] = useState(null);
  const nav = useNavigate();

  useEffect(() => { customerAPI.getAccount().then(({ data }) => setAccount(data)).catch(console.error); }, []);

  return (
    <div className="min-h-screen bg-[#050816] p-6 pb-24">
      <div className="flex items-center gap-3 mb-6">
        <button onClick={() => nav(-1)} className="w-10 h-10 rounded-xl bg-white/[0.05] border border-white/[0.08] flex items-center justify-center"><ArrowLeft className="w-5 h-5 text-white" /></button>
        <h1 className="text-white text-xl font-bold tracking-tight">Profile</h1>
      </div>
      <div className="text-center mb-8">
        <div className="w-20 h-20 rounded-2xl bg-gradient-to-br from-blue-500 to-purple-600 flex items-center justify-center mx-auto mb-3 shadow-lg shadow-purple-500/20">
          <span className="text-white text-2xl font-bold">{user?.full_name?.[0] || 'U'}</span>
        </div>
        <h2 className="text-white text-xl font-bold">{user?.full_name}</h2>
        <p className="text-gray-400 text-sm">{user?.email}</p>
      </div>
      <div className="space-y-2">
        {[
          { label: 'Phone', value: user?.phone || '+91 XXXXX XXXXX' },
          { label: 'City', value: user?.city || 'Chennai' },
          { label: 'Account Number', value: account?.account_number || '' },
          { label: 'UPI ID', value: account?.upi_id || '' },
          { label: 'IFSC', value: account?.ifsc_code || '' },
          { label: 'Credit Score', value: account?.credit_score || '' },
          { label: 'Risk Profile', value: account?.risk_profile || '' },
          { label: 'KYC Status', value: user?.kyc_status || 'VERIFIED' },
        ].map(item => (
          <div key={item.label} className="flex items-center justify-between p-3.5 rounded-xl bg-white/[0.03] border border-white/[0.06]">
            <span className="text-gray-400 text-sm">{item.label}</span>
            <span className="text-white text-sm font-medium">{item.value}</span>
          </div>
        ))}
      </div>
      <button onClick={onLogout} className="w-full mt-6 py-3.5 rounded-xl bg-red-500/10 border border-red-500/20 text-red-400 font-semibold flex items-center justify-center gap-2 hover:bg-red-500/20 transition active:scale-[0.98]">
        <LogOut className="w-5 h-5" />
        Sign Out
      </button>
    </div>
  );
}

function SecurityPage() {
  const [devices, setDevices] = useState([]);
  const [loading, setLoading] = useState(true);
  const nav = useNavigate();

  useEffect(() => { customerAPI.getDevices().then(({ data }) => setDevices(data.devices || [])).catch(console.error).finally(() => setLoading(false)); }, []);

  return (
    <div className="min-h-screen bg-[#050816] p-6 pb-24">
      <div className="flex items-center gap-3 mb-6">
        <button onClick={() => nav(-1)} className="w-10 h-10 rounded-xl bg-white/[0.05] border border-white/[0.08] flex items-center justify-center"><ArrowLeft className="w-5 h-5 text-white" /></button>
        <h1 className="text-white text-xl font-bold tracking-tight">Security Centre</h1>
      </div>
      <h3 className="text-white font-semibold mb-3">Trusted Devices</h3>
      {loading ? <SkeletonTable rows={3} /> : devices.length === 0 ? (
        <p className="text-gray-600 text-sm">No devices registered</p>
      ) : (
        <div className="space-y-2">
          {devices.map(d => (
            <div key={d.id} className="flex items-center gap-3 p-3.5 rounded-xl bg-white/[0.03] border border-white/[0.06]">
              <div className="w-10 h-10 rounded-xl bg-white/[0.05] flex items-center justify-center"><Smartphone className="w-5 h-5 text-gray-400" /></div>
              <div className="flex-1">
                <p className="text-white text-sm font-medium">{d.device_name || 'Unknown Device'}</p>
                <p className="text-gray-500 text-xs">{d.os_name || 'Web'} • Trust: {(d.trust_score * 100).toFixed(0)}%</p>
              </div>
              <span className={`text-[10px] px-2 py-0.5 rounded-full font-medium ${d.is_trusted ? 'bg-green-500/15 text-green-400' : 'bg-yellow-500/15 text-yellow-400'}`}>
                {d.is_trusted ? 'Trusted' : 'Untrusted'}
              </span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

function FraudAlertsPage() {
  const [cases, setCases] = useState([]);
  const [loading, setLoading] = useState(true);
  const nav = useNavigate();

  useEffect(() => { customerAPI.getFraudCases().then(({ data }) => setCases(data.cases || [])).catch(console.error).finally(() => setLoading(false)); }, []);

  return (
    <div className="min-h-screen bg-[#050816] p-6 pb-24">
      <div className="flex items-center gap-3 mb-6">
        <button onClick={() => nav(-1)} className="w-10 h-10 rounded-xl bg-white/[0.05] border border-white/[0.08] flex items-center justify-center"><ArrowLeft className="w-5 h-5 text-white" /></button>
        <h1 className="text-white text-xl font-bold tracking-tight">Fraud Alerts</h1>
      </div>
      {loading ? <SkeletonTable rows={3} /> : cases.length === 0 ? (
        <div className="text-center py-12">
          <ShieldAlert className="w-12 h-12 text-gray-600 mx-auto mb-3" />
          <p className="text-gray-600 text-sm">No fraud alerts</p>
        </div>
      ) : (
        <div className="space-y-3">
          {cases.map((c, i) => (
            <motion.div key={c.id} initial={{ opacity: 0, y: 5 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * 0.05 }}
              className="rounded-2xl border border-white/[0.08] bg-white/[0.02] p-4">
              <div className="flex items-center justify-between mb-2">
                <span className="text-white text-sm font-mono font-medium">{c.case_number}</span>
                <span className={`text-[10px] px-2 py-0.5 rounded-full font-medium ${c.severity === 'CRITICAL' ? 'bg-red-500/20 text-red-400' : 'bg-orange-500/20 text-orange-400'}`}>{c.severity}</span>
              </div>
              <p className="text-gray-400 text-xs">{c.case_type?.replace(/_/g, ' ')}</p>
              <p className="text-red-400 text-sm font-semibold mt-1">At risk: {fmt(c.amount_at_risk)}</p>
              <p className="text-gray-600 text-xs mt-1">Status: {c.status}</p>
            </motion.div>
          ))}
        </div>
      )}
    </div>
  );
}

function SupportPage() {
  const [subject, setSubject] = useState('');
  const [message, setMessage] = useState('');
  const [submitted, setSubmitted] = useState(false);
  const [loading, setLoading] = useState(false);
  const nav = useNavigate();

  const handleSubmit = async () => {
    if (!subject || !message) return;
    setLoading(true);
    try {
      await customerAPI.submitSupport({ subject, message, priority: 'HIGH' });
      setSubmitted(true);
    } catch (err) { console.error(err); }
    setLoading(false);
  };

  return (
    <div className="min-h-screen bg-[#050816] p-6 pb-24">
      <div className="flex items-center gap-3 mb-6">
        <button onClick={() => nav(-1)} className="w-10 h-10 rounded-xl bg-white/[0.05] border border-white/[0.08] flex items-center justify-center"><ArrowLeft className="w-5 h-5 text-white" /></button>
        <h1 className="text-white text-xl font-bold tracking-tight">Support</h1>
      </div>
      {submitted ? (
        <div className="text-center py-12">
          <div className="w-16 h-16 rounded-full bg-green-500/20 flex items-center justify-center mx-auto mb-4">
            <Check className="w-8 h-8 text-green-400" />
          </div>
          <h2 className="text-white text-lg font-bold mb-2">Request Submitted</h2>
          <p className="text-gray-400 text-sm mb-6">We'll contact you shortly.</p>
          <button onClick={() => nav('/dashboard')} className="px-6 py-3 rounded-xl bg-gradient-to-r from-blue-500 to-purple-600 text-white font-semibold">Back to Dashboard</button>
        </div>
      ) : (
        <div className="space-y-4">
          <div className="rounded-2xl border border-red-500/20 bg-red-500/5 p-4 flex items-center gap-3">
            <HelpCircle className="w-5 h-5 text-red-400" />
            <p className="text-red-400 text-xs">Need immediate help? Call <span className="font-bold">1800-123-4567</span> (24/7)</p>
          </div>
          <div>
            <label className="text-gray-400 text-xs block mb-1.5 font-medium">Subject</label>
            <input value={subject} onChange={e => setSubject(e.target.value)} placeholder="Brief description"
              className="w-full bg-white/[0.03] border border-white/[0.08] rounded-xl px-4 py-3 text-white focus:outline-none focus:border-blue-500/50 transition" />
          </div>
          <div>
            <label className="text-gray-400 text-xs block mb-1.5 font-medium">Message</label>
            <textarea value={message} onChange={e => setMessage(e.target.value)} placeholder="Describe your issue..." rows={5}
              className="w-full bg-white/[0.03] border border-white/[0.08] rounded-xl px-4 py-3 text-white focus:outline-none focus:border-blue-500/50 transition resize-none" />
          </div>
          <button onClick={handleSubmit} disabled={!subject || !message || loading}
            className="w-full py-3.5 rounded-xl bg-gradient-to-r from-blue-500 to-purple-600 text-white font-semibold disabled:opacity-50 active:scale-[0.98] transition">
            {loading ? 'Submitting...' : 'Submit Request'}
          </button>
        </div>
      )}
    </div>
  );
}

function EmailVerifyPage() {
  const [token, setToken] = useState('');
  const [txnData, setTxnData] = useState(null);
  const [otp, setOtp] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);
  const [verifying, setVerifying] = useState(false);
  const [success, setSuccess] = useState(false);
  const [otpTimer, setOtpTimer] = useState(900);
  const [resending, setResending] = useState(false);
  const nav = useNavigate();
  const location = useLocation();

  useEffect(() => {
    const params = new URLSearchParams(location.search);
    const t = params.get('token');
    if (!t) {
      setError('No verification token provided');
      setLoading(false);
      return;
    }
    setToken(t);
    transactionAPI.verifyEmailToken(t)
      .then(({ data }) => {
        setTxnData(data);
        setLoading(false);
      })
      .catch((err) => {
        setError(err.response?.data?.detail || 'Invalid or expired verification link');
        setLoading(false);
      });
  }, []);

  useEffect(() => {
    if (otpTimer > 0 && txnData && !success) {
      const t = setTimeout(() => setOtpTimer(otpTimer - 1), 1000);
      return () => clearTimeout(t);
    }
    if (otpTimer === 0 && txnData && !success) {
      setError('Verification link has expired. Please request a new one.');
    }
  }, [otpTimer, txnData, success]);

  const handleVerify = async () => {
    if (otp.length !== 6 || !txnData) return;
    setVerifying(true);
    setError('');
    try {
      const { data } = await transactionAPI.verifyOTP({
        transaction_id: txnData.transaction_id,
        otp_entered: otp,
        device_fingerprint: 'email-verify-' + navigator.userAgent.substr(0, 20),
      });
      if (data.status === 'SUCCESS') {
        setSuccess(true);
      } else if (data.status === 'WRONG_OTP') {
        setError(data.message);
        setOtp('');
      } else if (data.status?.includes('FREEZE')) {
        setError(data.message || 'Account frozen');
      } else {
        setError(data.message || 'Verification failed');
      }
    } catch (err) {
      setError(err.response?.data?.detail || 'Verification failed');
    } finally { setVerifying(false); }
  };

  const handleResend = async () => {
    if (!txnData) return;
    setResending(true);
    try {
      await transactionAPI.resendOTPEmail(txnData.transaction_id);
      setOtpTimer(900);
      setOtp('');
      setError('');
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to resend email');
    } finally { setResending(false); }
  };

  if (loading) return (
    <div className="min-h-screen bg-[#050816] flex items-center justify-center">
      <div className="text-center">
        <div className="w-12 h-12 rounded-full border-2 border-blue-500/30 border-t-blue-500 animate-spin mx-auto mb-4" />
        <p className="text-gray-400 text-sm">Validating verification link...</p>
      </div>
    </div>
  );

  if (error && !txnData) return (
    <div className="min-h-screen bg-[#050816] flex items-center justify-center p-6">
      <div className="text-center max-w-sm">
        <div className="w-16 h-16 rounded-full bg-red-500/20 flex items-center justify-center mx-auto mb-4">
          <X className="w-8 h-8 text-red-400" />
        </div>
        <h2 className="text-white text-lg font-bold mb-2">Verification Failed</h2>
        <p className="text-gray-400 text-sm mb-6">{error}</p>
        <button onClick={() => nav('/login')} className="px-6 py-3 rounded-xl bg-gradient-to-r from-blue-500 to-purple-600 text-white font-semibold">Go to Login</button>
      </div>
    </div>
  );

  if (success) return (
    <div className="min-h-screen bg-[#050816] flex items-center justify-center p-6">
      <div className="text-center max-w-sm">
        <motion.div initial={{ scale: 0 }} animate={{ scale: 1 }} transition={{ type: 'spring' }}
          className="w-20 h-20 rounded-full bg-green-500 flex items-center justify-center mx-auto mb-4 shadow-lg shadow-green-500/30">
          <Check className="w-10 h-10 text-white" />
        </motion.div>
        <h2 className="text-white text-xl font-bold mb-2">Transaction Verified!</h2>
        <p className="text-gray-400 text-sm mb-1">Your transaction of {fmt(txnData?.amount || 0)} has been verified.</p>
        <p className="text-gray-600 text-xs mb-6">{txnData?.transaction_id}</p>
        <button onClick={() => nav('/dashboard')} className="px-8 py-3 rounded-xl bg-gradient-to-r from-blue-500 to-purple-600 text-white font-semibold active:scale-[0.98] transition">Back to Dashboard</button>
      </div>
    </div>
  );

  const fmtAmt = (n) => new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 0 }).format(n);

  return (
    <div className="min-h-screen bg-[#050816] p-6">
      <div className="flex items-center gap-3 mb-8">
        <button onClick={() => nav('/login')} className="w-10 h-10 rounded-xl bg-white/[0.05] border border-white/[0.08] flex items-center justify-center">
          <ArrowLeft className="w-5 h-5 text-white" />
        </button>
        <h1 className="text-white text-xl font-bold tracking-tight">Verify Transaction</h1>
      </div>

      {txnData && (
        <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }}
          className="rounded-2xl border border-white/[0.08] bg-white/[0.02] p-5 mb-6">
          <div className="flex items-center gap-3 mb-4">
            <div className="w-10 h-10 rounded-xl bg-blue-500/20 flex items-center justify-center">
              <Shield className="w-5 h-5 text-blue-400" />
            </div>
            <div>
              <p className="text-gray-400 text-xs">Transaction to verify</p>
              <p className="text-white text-sm font-medium">{txnData.receiver_name}</p>
            </div>
          </div>
          <div className="space-y-2">
            {[
              { label: 'Amount', value: fmtAmt(txnData.amount) },
              { label: 'Merchant', value: txnData.merchant_name },
              { label: 'Transaction ID', value: txnData.transaction_id },
            ].map(item => (
              <div key={item.label} className="flex justify-between items-center py-1.5 border-t border-white/[0.05]">
                <span className="text-gray-500 text-xs">{item.label}</span>
                <span className="text-white text-sm font-medium">{item.value}</span>
              </div>
            ))}
          </div>
        </motion.div>
      )}

      <div className="text-center mb-6">
        <div className="w-16 h-16 rounded-2xl bg-blue-500/20 flex items-center justify-center mx-auto mb-3">
          <Shield className="w-8 h-8 text-blue-400" />
        </div>
        <h2 className="text-white text-lg font-bold">Enter OTP</h2>
        <p className="text-gray-400 text-sm mt-1">Check your email for the 6-digit code</p>
      </div>

      <div className="flex justify-center gap-3 mb-4">
        {[0,1,2,3,4,5].map(i => (
          <input key={i} maxLength={1} value={otp[i] || ''} onChange={e => {
            const val = e.target.value.replace(/[^0-9]/g, '');
            const newOtp = otp.split('');
            newOtp[i] = val;
            setOtp(newOtp.join(''));
            if (val && e.target.nextElementSibling) e.target.nextElementSibling.focus();
          }} className="w-12 h-12 text-center text-white text-xl bg-white/[0.03] border border-white/[0.08] rounded-xl focus:border-blue-500/50 focus:outline-none transition" />
        ))}
      </div>

      <div className="text-center mb-6">
        <svg className="w-16 h-16 mx-auto" viewBox="0 0 36 36">
          <circle cx="18" cy="18" r="16" fill="none" stroke="rgba(255,255,255,0.1)" strokeWidth="2" />
          <circle cx="18" cy="18" r="16" fill="none" stroke="#3b82f6" strokeWidth="2" strokeDasharray={100} strokeDashoffset={100 - (otpTimer / 900) * 100} strokeLinecap="round" transform="rotate(-90 18 18)" />
          <text x="18" y="22" textAnchor="middle" fill="white" fontSize="12" fontWeight="bold">{Math.floor(otpTimer / 60)}:{String(otpTimer % 60).padStart(2, '0')}</text>
        </svg>
      </div>

      {error && <p className="text-red-400 text-sm text-center mb-4">{error}</p>}

      <button onClick={handleVerify} disabled={otp.length !== 6 || verifying}
        className="w-full py-3.5 rounded-xl bg-gradient-to-r from-blue-500 to-purple-600 text-white font-semibold disabled:opacity-50 active:scale-[0.98] transition mb-3">
        {verifying ? 'Verifying...' : 'Verify OTP'}
      </button>

      <button onClick={handleResend} disabled={resending}
        className="w-full py-3 rounded-xl border border-white/10 text-gray-400 font-medium text-sm hover:bg-white/[0.03] transition">
        {resending ? 'Sending...' : 'Resend Verification Email'}
      </button>
    </div>
  );
}

function ProtectedRoute({ children, isAuthenticated }) {
  if (!isAuthenticated) return <Navigate to="/login" />;
  return children;
}

export default function App() {
  const auth = useAuth();

  return (
    <BrowserRouter>
      <div className="max-w-md mx-auto min-h-screen bg-[#050816]">
        <Routes>
          <Route path="/" element={<SplashScreen />} />
          <Route path="/login" element={auth.isAuthenticated ? <Navigate to="/dashboard" /> : <LoginPage onLogin={auth.login} />} />
          <Route path="/dashboard" element={<ProtectedRoute isAuthenticated={auth.isAuthenticated}><DashboardPage user={auth.user} onLogout={auth.logout} /></ProtectedRoute>} />
          <Route path="/send" element={<ProtectedRoute isAuthenticated={auth.isAuthenticated}><SendMoneyPage /></ProtectedRoute>} />
          <Route path="/history" element={<ProtectedRoute isAuthenticated={auth.isAuthenticated}><HistoryPage /></ProtectedRoute>} />
          <Route path="/transaction/:id" element={<ProtectedRoute isAuthenticated={auth.isAuthenticated}><TransactionDetailPage /></ProtectedRoute>} />
          <Route path="/notifications" element={<ProtectedRoute isAuthenticated={auth.isAuthenticated}><NotificationsPage /></ProtectedRoute>} />
          <Route path="/profile" element={<ProtectedRoute isAuthenticated={auth.isAuthenticated}><ProfilePage user={auth.user} onLogout={auth.logout} /></ProtectedRoute>} />
          <Route path="/security" element={<ProtectedRoute isAuthenticated={auth.isAuthenticated}><SecurityPage /></ProtectedRoute>} />
          <Route path="/fraud-alerts" element={<ProtectedRoute isAuthenticated={auth.isAuthenticated}><FraudAlertsPage /></ProtectedRoute>} />
          <Route path="/support" element={<ProtectedRoute isAuthenticated={auth.isAuthenticated}><SupportPage /></ProtectedRoute>} />
          <Route path="/verify-email" element={<EmailVerifyPage />} />
        </Routes>
      </div>
    </BrowserRouter>
  );
}
