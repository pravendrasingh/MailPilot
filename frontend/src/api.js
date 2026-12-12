const BASE = '/api';

async function request(path, options = {}) {
  const resp = await fetch(BASE + path, {
    headers: { 'Content-Type': 'application/json', ...(options.headers || {}) },
    ...options,
  });
  if (!resp.ok) {
    let detail = resp.statusText;
    try {
      const data = await resp.json();
      detail = data.detail || JSON.stringify(data);
    } catch {
      /* ignore */
    }
    throw new Error(detail);
  }
  if (resp.status === 204) return null;
  return resp.json();
}

export const api = {
  health: () => request('/health'),
  authStatus: () => request('/auth/status'),
  demoReset: () => request('/auth/demo/reset'),
  threads: (params = {}) => {
    const qs = new URLSearchParams(Object.entries(params).filter(([, v]) => v !== '' && v != null)).toString();
    return request(`/threads${qs ? `?${qs}` : ''}`);
  },
  thread: (id) => request(`/threads/${id}`),
  analyze: (id) => request(`/threads/${id}/analyze`, { method: 'POST' }),
  reply: (id) => request(`/threads/${id}/reply`),
  generateReply: (id) => request(`/threads/${id}/reply/generate`, { method: 'POST' }),
  editReply: (id, payload) =>
    request(`/responses/${id}`, { method: 'PUT', body: JSON.stringify(payload) }),
  approveReply: (id) => request(`/responses/${id}/approve`, { method: 'POST' }),
  actions: (params = {}) => {
    const qs = new URLSearchParams(Object.entries(params).filter(([, v]) => v !== '' && v != null)).toString();
    return request(`/actions${qs ? `?${qs}` : ''}`);
  },
  approveAction: (id) => request(`/actions/${id}/approve`, { method: 'POST' }),
  dismissAction: (id) => request(`/actions/${id}/dismiss`, { method: 'POST' }),
  tasks: (params = {}) => {
    const qs = new URLSearchParams(Object.entries(params).filter(([, v]) => v !== '' && v != null)).toString();
    return request(`/tasks${qs ? `?${qs}` : ''}`);
  },
  updateTask: (id, payload) =>
    request(`/tasks/${id}`, { method: 'PATCH', body: JSON.stringify(payload) }),
  dashboard: () => request('/dashboard'),
  jobs: () => request('/jobs'),
  sync: () => request('/sync', { method: 'POST' }),
};

export async function waitForJob(jobId, onDone, { intervalMs = 2500, timeoutMs = 300000 } = {}) {
  const started = Date.now();
  const tick = async () => {
    try {
      const jobs = await api.jobs();
      const job = jobs.find((j) => j.id === jobId);
      if (job && (job.status === 'succeeded' || job.status === 'failed')) {
        onDone(job);
        return;
      }
    } catch {
      /* backend briefly unavailable - keep polling */
    }
    if (Date.now() - started > timeoutMs) {
      onDone(null);
      return;
    }
    setTimeout(tick, intervalMs);
  };
  tick();
}

export function timeAgo(dateStr) {
  if (!dateStr) return '';
  const d = new Date(dateStr);
  const mins = Math.floor((Date.now() - d.getTime()) / 60000);
  if (mins < 1) return 'just now';
  if (mins < 60) return `${mins}m ago`;
  const hrs = Math.floor(mins / 60);
  if (hrs < 24) return `${hrs}h ago`;
  const days = Math.floor(hrs / 24);
  if (days < 7) return `${days}d ago`;
  return d.toLocaleDateString();
}

export function fmtDate(dateStr) {
  if (!dateStr) return '';
  const d = new Date(dateStr + (dateStr.length === 10 ? 'T00:00:00' : ''));
  return d.toLocaleString([], { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' });
}
