import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { api, timeAgo } from '../api';
import { PriorityBadge } from './Layout';

const PRIORITY_ORDER = { critical: 0, high: 1, medium: 2, low: 3, unanalyzed: 4 };

export default function Threads() {
  const [threads, setThreads] = useState([]);
  const [filter, setFilter] = useState('');
  const [awaitingOnly, setAwaitingOnly] = useState(false);
  const [q, setQ] = useState('');
  const [error, setError] = useState('');

  const load = useCallback(async () => {
    try {
      const params = { q, awaiting_response: awaitingOnly || '' };
      if (filter) params.priority = filter;
      setThreads(await api.threads(params));
      setError('');
    } catch (e) {
      setError(e.message);
    }
  }, [filter, awaitingOnly, q]);

  useEffect(() => {
    load();
  }, [load]);

  const sorted = [...threads].sort(
    (a, b) =>
      PRIORITY_ORDER[a.priority] - PRIORITY_ORDER[b.priority] ||
      new Date(b.last_message_at) - new Date(a.last_message_at)
  );

  return (
    <div className="page">
      <div className="page-head">
        <h1>Threads</h1>
        <div className="filters">
          <input
            placeholder="Search subject or content…"
            value={q}
            onChange={(e) => setQ(e.target.value)}
            className="input"
          />
          <select className="input" value={filter} onChange={(e) => setFilter(e.target.value)}>
            <option value="">All priorities</option>
            <option value="critical">Critical</option>
            <option value="high">High</option>
            <option value="medium">Medium</option>
            <option value="low">Low</option>
            <option value="unanalyzed">Unanalyzed</option>
          </select>
          <label className="check">
            <input type="checkbox" checked={awaitingOnly} onChange={(e) => setAwaitingOnly(e.target.checked)} />
            Awaiting response
          </label>
        </div>
      </div>

      {error && <div className="empty">Error: {error}</div>}

      <div className="panel thread-table">
        {sorted.length === 0 && <p className="muted">No threads match.</p>}
        {sorted.map((t) => (
          <Link key={t.id} to={`/threads/${t.id}`} className="thread-card">
            <div className="thread-card-top">
              <span className={`thread-subject ${t.is_read ? '' : 'unread'}`}>{t.subject || '(no subject)'}</span>
              <PriorityBadge priority={t.priority} />
              {t.awaiting_response && <span className="badge awaiting">awaiting you</span>}
            </div>
            <div className="thread-snippet">{t.snippet}</div>
            <div className="thread-meta">
              {t.participants.slice(0, 4).join(', ')}
              {t.participants.length > 4 && ` +${t.participants.length - 4} more`} · {t.message_count} messages ·{' '}
              {timeAgo(t.last_message_at)}
            </div>
          </Link>
        ))}
      </div>
    </div>
  );
}
