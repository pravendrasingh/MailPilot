import { useCallback, useEffect, useState } from 'react';
import { api } from '../api';
import { timeAgo } from '../api';
import { JobChip } from './Layout';

export default function Settings() {
  const [status, setStatus] = useState(null);
  const [jobs, setJobs] = useState([]);
  const [message, setMessage] = useState('');
  const [busy, setBusy] = useState('');

  const load = useCallback(async () => {
    setStatus(await api.authStatus());
    setJobs(await api.jobs());
  }, []);

  useEffect(() => {
    load().catch(() => {});
  }, [load]);

  const syncNow = async () => {
    setBusy('sync');
    setMessage('');
    try {
      await api.sync();
      setMessage('Sync started. New threads will be analyzed in the background.');
      setTimeout(load, 1500);
    } catch (e) {
      setMessage(`Error: ${e.message}`);
    } finally {
      setBusy('');
    }
  };

  const resetDemo = async () => {
    if (!window.confirm('Reset the demo mailbox? All analyses, tasks and sent replies will be cleared.')) return;
    setBusy('reset');
    try {
      await api.demoReset();
      setMessage('Demo mailbox reset. Re-syncing and re-analyzing…');
      setTimeout(load, 2000);
    } catch (e) {
      setMessage(`Error: ${e.message}`);
    } finally {
      setBusy('');
    }
  };

  if (!status) return <div className="empty">Loading…</div>;

  return (
    <div className="page">
      <div className="page-head">
        <h1>Settings</h1>
      </div>

      <section className="panel">
        <h2>📧 Gmail connection</h2>
        <div className="settings-row">
          <div>
            <div className="setting-label">Mode</div>
            <div className="setting-value">
              {status.mode === 'mock' ? (
                <span className="badge warn">Demo mailbox (mock)</span>
              ) : status.connected ? (
                <span className="badge ok">Connected</span>
              ) : (
                <span className="badge dim">Not connected</span>
              )}
            </div>
          </div>
          {status.email && (
            <div>
              <div className="setting-label">Account</div>
              <div className="setting-value">
                {status.display_name} &lt;{status.email}&gt;
              </div>
            </div>
          )}
        </div>
        {status.mode === 'mock' ? (
          <p className="muted">
            You are using the built-in demo mailbox (5 realistic conversations, including the 15-email project
            delay thread). To connect a real Gmail account, set <code>GMAIL_MOCK=false</code> plus your OAuth
            client ID/secret in the backend <code>.env</code>, then restart.
          </p>
        ) : !status.connected ? (
          <button
            className="btn"
            onClick={() => {
              window.location.href = '/api/auth/gmail/authorize';
            }}
          >
            Connect Gmail
          </button>
        ) : (
          <p className="muted">Real Gmail account connected via OAuth.</p>
        )}
      </section>

      <section className="panel">
        <h2>⟳ Sync</h2>
        <p className="muted">
          Pull the last 30 days of mail and analyze any new or updated threads. Analyses run as background jobs
          (Redis/RQ when available, otherwise in-process).
        </p>
        <button className="btn" onClick={syncNow} disabled={busy === 'sync'}>
          {busy === 'sync' ? 'Starting sync…' : 'Sync now'}
        </button>
        {status.mode === 'mock' && (
          <div className="settings-row">
            <button className="btn ghost" onClick={resetDemo} disabled={busy === 'reset'}>
              {busy === 'reset' ? 'Resetting…' : 'Reset demo mailbox'}
            </button>
          </div>
        )}
        {message && <p className="muted">{message}</p>}
      </section>

      <section className="panel">
        <h2>⟳ Job history</h2>
        {jobs.length === 0 && <p className="muted">No jobs yet.</p>}
        <ul className="job-list">
          {jobs.map((j) => (
            <li key={j.id} className={`job-row job-${j.status}`}>
              <JobChip job={j} />
              <span className="job-ref">#{j.ref_id}</span>
              <span className="job-when">{timeAgo(j.created_at)}</span>
              {j.error && <span className="job-error" title={j.error}>error</span>}
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
}
