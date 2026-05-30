/**
 * AI Face Recognition Attendance System
 * API Client — all fetch calls with JWT auth
 */

const API_BASE = 'http://127.0.0.1:8000';

// ── Token Management ─────────────────────────────────────────────────────────
const Auth = {
  getToken: ()  => localStorage.getItem('att_token'),
  setToken: (t) => localStorage.setItem('att_token', t),
  clearToken: ()=> localStorage.removeItem('att_token'),
  getUser:  ()  => JSON.parse(localStorage.getItem('att_user') || 'null'),
  setUser:  (u) => localStorage.setItem('att_user', JSON.stringify(u)),
  clearUser:()  => localStorage.removeItem('att_user'),
  isLoggedIn: ()=> !!localStorage.getItem('att_token'),
  logout: () => {
    localStorage.removeItem('att_token');
    localStorage.removeItem('att_user');
  }
};

// ── HTTP Helper ───────────────────────────────────────────────────────────────
async function http(method, path, body = null, isForm = false) {
  const headers = {};
  const token = Auth.getToken();
  if (token) headers['Authorization'] = `Bearer ${token}`;

  const opts = { method, headers };

  if (body) {
    if (isForm) {
      opts.body = body; // FormData
    } else {
      headers['Content-Type'] = 'application/json';
      opts.body = JSON.stringify(body);
    }
  }

  try {
    const res = await fetch(`${API_BASE}${path}`, opts);

    if (res.status === 401) {
      Auth.logout();
      window.Router?.navigate('login');
      throw new Error('Session expired. Please log in again.');
    }

    const ct = res.headers.get('content-type') || '';
    if (ct.includes('application/json')) {
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || data.message || `HTTP ${res.status}`);
      return data;
    } else {
      // Binary / CSV / Excel
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      return res;
    }
  } catch (err) {
    if (err.name === 'TypeError' && err.message.includes('fetch')) {
      throw new Error('Cannot connect to server. Make sure the backend is running on port 8000.');
    }
    throw err;
  }
}

// ── API Methods ───────────────────────────────────────────────────────────────
const API = {
  // Auth
  login: (username, password) => {
    const form = new FormData();
    form.append('username', username);
    form.append('password', password);
    return http('POST', '/auth/login', form, true);
  },
  me: () => http('GET', '/auth/me'),

  // Employees
  employees: {
    list:   (params = {}) => {
      const qs = new URLSearchParams(params).toString();
      return http('GET', `/employees/?${qs}`);
    },
    get:    (id)  => http('GET', `/employees/${id}`),
    create: (form) => http('POST', '/employees/register', form, true),
    update: (id, data) => http('PUT', `/employees/${id}`, data),
    deactivate: (id) => http('DELETE', `/employees/${id}`),
    hardDelete: (id) => http('DELETE', `/employees/${id}/hard`),
    updateFace: (id, form) => http('POST', `/employees/${id}/update-face`, form, true),
  },

  // Attendance
  attendance: {
    mark:     (imageB64) => http('POST', '/attendance/mark', { image_base64: imageB64 }),
    today:    (dept)     => {
      const qs = dept ? `?department=${dept}` : '';
      return http('GET', `/attendance/today${qs}`);
    },
    report:   (params)  => {
      const qs = new URLSearchParams(params).toString();
      return http('GET', `/attendance/report?${qs}`);
    },
    analytics:(params)  => {
      const qs = new URLSearchParams(params).toString();
      return http('GET', `/attendance/analytics?${qs}`);
    },
    checkout: (empId)   => http('POST', `/attendance/checkout/${empId}`, {}),
    saveManual: (data) => http('POST', '/attendance/manual', data),
    employeeAnalytics: (empId, year, month) => http('GET', `/attendance/employee/${empId}/analytics?year=${year}&month=${month}`),
    exportCSV: async (params) => {
      const qs = new URLSearchParams(params).toString();
      const res = await http('GET', `/attendance/export-csv?${qs}`);
      return res; // raw response for blob download
    },
    exportExcel: async (params) => {
      const qs = new URLSearchParams(params).toString();
      const res = await http('GET', `/attendance/export-excel?${qs}`);
      return res;
    },
  },

  // Health
  health: () => http('GET', '/health'),
};

// ── Download Helper ───────────────────────────────────────────────────────────
async function downloadFile(response, filename) {
  const blob = await response.blob();
  const url  = URL.createObjectURL(blob);
  const a    = document.createElement('a');
  a.href     = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(url);
}
