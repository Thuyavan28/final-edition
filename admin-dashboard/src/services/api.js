import axios from 'axios';

const API = axios.create({ baseURL: 'http://localhost:8000/api' });

API.interceptors.request.use((config) => {
  const token = localStorage.getItem('qb_admin_token');
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

API.interceptors.response.use(
  (res) => res,
  (err) => {
    const url = err.config?.url || '';
    const isAuthEndpoint = url.includes('/auth/admin/login');
    if (err.response?.status === 401 && !isAuthEndpoint) {
      localStorage.removeItem('qb_admin_token');
      localStorage.removeItem('qb_admin');
      window.location.href = '/login';
    }
    return Promise.reject(err);
  }
);

export const authAPI = {
  login: (data) => API.post('/auth/admin/login', data),
};

export const adminAPI = {
  getStats: () => API.get('/admin/dashboard/stats'),
  getTransactions: (params) => API.get('/admin/transactions', { params }),
  getTransaction: (id) => API.get(`/admin/transaction/${id}`),
  getCustomers: (params) => API.get('/admin/customers', { params }),
  getCustomer: (id) => API.get(`/admin/customer/${id}`),
  getCases: (params) => API.get('/admin/cases', { params }),
  getCase: (id) => API.get(`/admin/case/${id}`),
  updateCase: (id, data) => API.patch(`/admin/case/${id}`, data),
  submitFeedback: (data) => API.post('/admin/feedback', data),
  getAnalytics: (params) => API.get('/admin/analytics', { params }),
  getAnalyticsHeatmap: () => API.get('/admin/analytics/heatmap'),
  getModelConfidence: () => API.get('/admin/analytics/model-confidence'),
  getModelMetrics: () => API.get('/admin/model/metrics'),
  getSystemHealth: () => API.get('/admin/system/health'),
  unfreezeAccount: (id, reason) => API.post(`/admin/account/${id}/unfreeze`, { reason }),
  blockAccount: (id, reason) => API.post(`/admin/account/${id}/block`, { reason }),
  createInvestigation: (data) => API.post('/admin/investigation', data),
  getInvestigations: (params) => API.get('/admin/investigation/list', { params }),
  getInvestigation: (id) => API.get(`/admin/investigation/${id}`),
  updateInvestigation: (id, data) => API.patch(`/admin/investigation/${id}`, data),
  getAuditLogs: (params) => API.get('/admin/audit-logs', { params }),
  getTransactionTimeline: (id) => API.get(`/admin/transaction/${id}/timeline`),
  getModelPerformance: () => API.get('/admin/model-performance'),
  getCaseTimeline: (id) => API.get(`/admin/case/${id}/timeline`),
};

export default API;
