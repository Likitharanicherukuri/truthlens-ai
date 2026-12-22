const TOKEN_KEY = 'truthlens_token';
const USER_KEY = 'truthlens_user';

export function getToken() {
  return localStorage.getItem(TOKEN_KEY) || '';
}

export function getStoredUser() {
  try {
    const raw = localStorage.getItem(USER_KEY);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

export function setAuth(token, user) {
  localStorage.setItem(TOKEN_KEY, token);
  localStorage.setItem(USER_KEY, JSON.stringify(user));
}

export function clearAuth() {
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(USER_KEY);
}

async function request(path, options = {}) {
  const token = getToken();
  const headers = { ...(options.headers || {}) };
  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }
  if (!(options.body instanceof FormData) && options.body && !headers['Content-Type']) {
    headers['Content-Type'] = 'application/json';
  }
  const res = await fetch(path, { ...options, headers });
  let data = null;
  const ct = res.headers.get('content-type') || '';
  if (ct.includes('application/json')) {
    data = await res.json();
  } else {
    data = await res.text();
  }
  if (!res.ok) {
    const detail = (data && data.detail) || `Request failed (${res.status})`;
    throw new Error(detail);
  }
  return data;
}

export const api = {
  health: () => request('/api/health'),
  stats: () => request('/api/dashboard/stats'),
  feed: () => request('/api/feed'),
  samples: () => request('/api/samples'),
  runSample: (key) => request(`/api/analyze/sample/${key}`, { method: 'POST' }),

  register: (payload) => request('/api/auth/register', { method: 'POST', body: JSON.stringify(payload) }),
  login: (payload) => request('/api/auth/login', { method: 'POST', body: JSON.stringify(payload) }),
  me: () => request('/api/auth/me'),

  analyzeText: (payload) => request('/api/analyze/text', { method: 'POST', body: JSON.stringify(payload) }),
  analyzeMultimodal: (formData) => request('/api/analyze/multimodal', { method: 'POST', body: formData }),
  analyzePhishing: (payload) => request('/api/analyze/phishing', { method: 'POST', body: JSON.stringify(payload) }),
  analyzePayment: (formData) => request('/api/analyze/payment', { method: 'POST', body: formData }),
  analyzeQrImage: (formData) => request('/api/analyze/qr', { method: 'POST', body: formData }),
  analyzeQrString: (payload) => request('/api/analyze/qr-string', { method: 'POST', body: JSON.stringify(payload) }),
  analyzeApk: (formData) => request('/api/analyze/apk', { method: 'POST', body: formData }),

  history: (params = {}) => {
    const sp = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v && v !== 'all') sp.set(k, v);
    });
    const qs = sp.toString();
    return request(`/api/history${qs ? '?' + qs : ''}`);
  },
  getHistoryItem: (id) => request(`/api/history/${id}`),
  deleteHistoryItem: (id) => request(`/api/history/${id}`, { method: 'DELETE' }),

  modQueue: () => request('/api/moderation/queue'),
  modLogs: () => request('/api/moderation/logs'),
  overrideDecision: (id, payload) =>
    request(`/api/moderation/${id}/decision`, { method: 'POST', body: JSON.stringify(payload) }),

  appeals: () => request('/api/appeals'),
  createAppeal: (payload) => request('/api/appeals', { method: 'POST', body: JSON.stringify(payload) }),
  resolveAppeal: (id, payload) =>
    request(`/api/appeals/${id}/resolve`, { method: 'POST', body: JSON.stringify(payload) }),

  ragSources: (params = {}) => {
    const sp = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v && v !== 'all') sp.set(k, v);
    });
    const qs = sp.toString();
    return request(`/api/rag/sources${qs ? '?' + qs : ''}`);
  },
  addRagSource: (payload) => request('/api/rag/sources', { method: 'POST', body: JSON.stringify(payload) }),
  searchRag: (q) => request(`/api/rag/search?q=${encodeURIComponent(q)}`),
  mediaHashes: () => request('/api/rag/media-hashes'),
};
