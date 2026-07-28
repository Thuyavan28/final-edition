import axios from 'axios';

const API = axios.create({ baseURL: 'http://localhost:8000/api' });

API.interceptors.request.use((config) => {
  const token = localStorage.getItem('qb_token');
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

API.interceptors.response.use(
  (res) => res,
  (err) => {
    const url = err.config?.url || '';
    const isAuthEndpoint = url.includes('/auth/customer/login') || url.includes('/auth/customer/register');
    if (err.response?.status === 401 && !isAuthEndpoint) {
      localStorage.removeItem('qb_token');
      localStorage.removeItem('qb_customer');
      window.location.href = '/login';
    }
    return Promise.reject(err);
  }
);

export const authAPI = {
  login: (data) => API.post('/auth/customer/login', data),
  register: (data) => API.post('/auth/customer/register', data),
};

export const customerAPI = {
  getProfile: () => API.get('/customer/profile'),
  getAccount: () => API.get('/customer/account'),
  getTransactions: (params) => API.get('/customer/transactions', { params }),
  getNotifications: () => API.get('/customer/notifications'),
  markRead: (id) => API.patch(`/customer/notifications/${id}/read`),
  getDevices: () => API.get('/customer/devices'),
  removeDevice: (id) => API.delete(`/customer/devices/${id}`),
  getFreezeStatus: () => API.get('/customer/freeze-status'),
  getFraudCases: () => API.get('/customer/fraud-cases'),
  submitSupport: (data) => API.post('/customer/support-request', data),
};

export const transactionAPI = {
  initiate: (data) => API.post('/transaction/initiate', data),
  verifyOTP: (data) => API.post('/transaction/verify-otp', data),
  cancelOTP: (data) => API.post('/transaction/cancel-otp', data),
  verifyBiometric: (data) => API.post('/transaction/verify-biometric', data),
  getTransaction: (id) => API.get(`/transaction/${id}`),
  verifyEmailToken: (token) => API.post('/transaction/verify-email', { token }),
  resendOTPEmail: (transaction_id) => API.post('/transaction/resend-otp-email', { transaction_id }),
};

export default API;
