import { useCallback, useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../api';
import { JobChip, PriorityBadge } from './Layout';
import { timeAgo } from '../api';

function StatCard({ label, value, tone }) {
  return (
    <div className={`stat-card ${tone ? `tone-${tone}` : ''}`}>
      <div className="stat-value">{value}</div>
      <div className="stat-label">{label}</div>
    </div>
  );
}

export default function Dashboard() {
  const [data, setData] = useState(null);
  const [error, setError] = useState('');
  const [busyJob, setBusyJob] = useState(null);
  const loadedRef = useRef(false);

  const load = useCallback(async () => {
    try {
      setData(await api.dashboard());
      setError('');
    } catch (e) {
      setError(e.message);
    }
  }, []);

  const hasActiveJobs = data?.recent_jobs?.some((j) => j.status === 'queued' || j.status === 'running');

  useEffect(() => {
    load();
  }, [load]);

  useEffect(() => {
    if (!hasActiveJobs) return undefined;
    const t = setInterval(load, 3000);
    return () => clearInterval(t);
  }, [hasActiveJobs, load]);

  if (error) return <div className="empty">Backend error: {error} — is the API running on :8000?</div>;
  if (!data) return <div className="empty">Loading dashboard…</div>;

  const c = data.counts;

  return (
    <div className="page">
      <div className="page-head">
        <div>
          <h1>Daily Action Dashboard</h1>
          <p className="muted">
            {new Date(data.generated_at).toLocaleString([], { weekday: 'long', month: 'long', day: 'numeric' })}
          </p>
        </div>
        {busyJob && <JobChip job={busyJob} />}
      </div>

      <div className="stat-grid">
        <StatCard label="Awaiting your response" value={c.awaiting_response} tone={c.awaiting_response > 0 ? 'warn' : ''} />
        <StatCard label="High / critical" value={c.high + c.critical} tone={c.critical > 0 ? 'danger' : c.high > 0 ? 'warn' : ''} />
        <StatCard label="Due today or overdue" value={data.due_now.length} tone={data.due_now.length > 0 ? 'danger' : ''} />
        <StatCard label="Open tasks" value={c.open_tasks} />
        <StatCard label="Pending actions" value={c.pending_actions} />
        <StatCard label="Messages (24h)" value={c.messages_last_24h} />
      </div>

      <div className="two-col">
        <section className="panel">
          <h2>⚑ Needs your response</h2>
          {data.awaiting_response_threads.length === 0 && <p className="muted">Nothing is waiting on you.</p>}
          <ul className="thread-list">
            {data.awaiting_response_threads.map((t) => (
              <li key={t.id}>
                <Link to={`/threads/${t.id}`} className="thread-link">
                  <div className="thread-row-main">
                    <span className="thread-subject">{t.subject || '(no subject)'}</span>
                    <PriorityBadge priority={t.priority} />
                  </div>
                  <div className="thread-meta">
                    {t.participants.slice(0, 3).join(', ')} · {timeAgo(t.last_message_at)}
                  </div>
                </Link>
              </li>
            ))}
          </ul>
        </section>

        <section className="panel">
          <h2>⚑ High-priority conversations</h2>
          {data.high_priority_threads.length === 0 && <p className="muted">No high-priority threads.</p>}
          <ul className="thread-list">
            {data.high_priority_threads.map((t) => (
              <li key={t.id}>
                <Link to={`/threads/${t.id}`} className="thread-link">
                  <div className="thread-row-main">
                    <span className="thread-subject">{t.subject || '(no subject)'}</span>
                    <PriorityBadge priority={t.priority} />
                  </div>
                  <div className="thread-meta">
                    {t.participants.slice(0, 3).join(', ')} · {timeAgo(t.last_message_at)}
                  </div>
                </Link>
              </li>
            ))}
          </ul>
        </section>
      </div>

      <div className="two-col">
        <section className="panel">
          <h2>⏰ Due today / overdue</h2>
          {data.due_now.length === 0 && <p className="muted">No deadlines coming due.</p>}
          <ul className="action-list">
            {data.due_now.map((a) => (
              <li key={a.id} className={`action-item due-${a.due_date < new Date().toISOString().slice(0, 10) ? 'over' : 'today'}`}>
                <div>
                  <div className="action-text">{a.text}</div>
                  <div className="thread-meta">
                    due {a.due_date} {a.owner ? `· owner: ${a.owner}` : ''}
                  </div>
                </div>
              </li>
            ))}
          </ul>
        </section>

        <section className="panel">
          <h2>✓ Open tasks</h2>
          {data.open_tasks.length === 0 && <p className="muted">Approve action items to create tasks.</p>}
          <ul className="action-list">
            {data.open_tasks.map((t) => (
              <li key={t.id} className="action-item">
                <label className="task-check">
                  <input
                    type="checkbox"
                    checked={t.status === 'completed'}
                    onChange={() => api.updateTask(t.id, { status: 'completed' }).then(load)}
                  />
                  <span className={t.status === 'completed' ? 'done' : ''}>{t.title}</span>
                </label>
                <div className="thread-meta">
                  {t.due_date ? `due ${t.due_date}` : 'no due date'} · priority {t.priority}
                </div>
              </li>
            ))}
          </ul>
        </section>
      </div>

      <section className="panel">
        <h2>⟳ Background jobs</h2>
        {data.recent_jobs.length === 0 && <p className="muted">No jobs yet.</p>}
        <ul className="job-list">
          {data.recent_jobs.map((j) => (
            <li key={j.id} className={`job-row job-${j.status}`}>
              <span className="job-name">{j.name}</span>
              <span className="job-ref">#{j.ref_id}</span>
              <span className="job-status">{j.status}</span>
              <span className="job-when">{timeAgo(j.created_at)}</span>
              {j.error && <span className="job-error" title={j.error}>error</span>}
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
}
