import { useCallback, useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { api, fmtDate, timeAgo, waitForJob } from '../api';
import { JobChip, PriorityBadge } from './Layout';

export default function ThreadDetail() {
  const { id } = useParams();
  const [thread, setThread] = useState(null);
  const [error, setError] = useState('');
  const [jobs, setJobs] = useState({});
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState({ subject: '', body: '' });

  const load = useCallback(async () => {
    try {
      setThread(await api.thread(id));
      setError('');
    } catch (e) {
      setError(e.message);
    }
  }, [id]);

  const refresh = useCallback(async () => {
    await load();
    setJobs({});
  }, [load]);

  useEffect(() => {
    load();
  }, [load]);

  // Poll while jobs for this thread are active.
  useEffect(() => {
    if (!jobs.analyze && !jobs.reply) return undefined;
    const t = setInterval(load, 2500);
    return () => clearInterval(t);
  }, [jobs, load]);

  if (error) return <div className="empty">{error}</div>;
  if (!thread) return <div className="empty">Loading thread…</div>;

  const a = thread.analysis;

  const runAnalyze = async () => {
    const res = await api.analyze(id);
    setJobs((j) => ({ ...j, analyze: res.job_id }));
    waitForJob(res.job_id, () => refresh());
  };

  const runReply = async () => {
    const res = await api.generateReply(id);
    setJobs((j) => ({ ...j, reply: res.job_id }));
    waitForJob(res.job_id, () => refresh());
  };

  const approveReply = async () => {
    await api.approveReply(thread.responses[0].id);
    refresh();
  };

  const saveEdit = async () => {
    await api.editReply(thread.responses[0].id, draft);
    setEditing(false);
    refresh();
  };

  const reply = thread.responses?.[0];

  return (
    <div className="page">
      <div className="page-head">
        <div>
          <Link to="/threads" className="back">← All threads</Link>
          <h1>{thread.subject || '(no subject)'}</h1>
          <p className="muted">
            {thread.participants.join(', ')} · {thread.message_count} messages · last activity{' '}
            {timeAgo(thread.last_message_at)}
          </p>
        </div>
        <button className="btn ghost" onClick={runAnalyze} disabled={jobs.analyze}>
          {jobs.analyze ? 'Analyzing…' : '⟳ Re-analyze'}
        </button>
      </div>

      {(jobs.analyze || jobs.reply) && (
        <div className="job-bar">
          {jobs.analyze && <JobChip job={{ id: jobs.analyze, name: 'analyze', status: 'running' }} />}
          {jobs.reply && <JobChip job={{ id: jobs.reply, name: 'draft reply', status: 'running' }} />}
          <span className="muted">AI is working on this thread — the page updates automatically.</span>
        </div>
      )}

      <div className="two-col detail-cols">
        {/* Intelligence report */}
        <div className="col">
          <section className="panel">
            <h2>🧠 Intelligence report</h2>
            {!a && <p className="muted">No analysis yet. Click “Re-analyze” to generate one.</p>}
            {a && (
              <>
                <div className="report-head">
                  <PriorityBadge priority={a.priority} />
                  {a.awaiting_response && <span className="badge awaiting">awaiting your response</span>}
                </div>
                {a.urgency_reason && <p className="urgency">{a.urgency_reason}</p>}
                <h3>Summary</h3>
                <p className="summary">{a.summary}</p>
                {a.response_status && (
                  <p className="muted">
                    <strong>Status:</strong> {a.response_status}
                  </p>
                )}
              </>
            )}
          </section>

          <section className="panel">
            <h2>☑ Action items</h2>
            {thread.action_items.length === 0 && <p className="muted">No action items extracted.</p>}
            <ul className="action-list">
              {thread.action_items.map((item) => (
                <li key={item.id} className={`action-item status-${item.status}`}>
                  <div className="action-main">
                    <span className="action-text">{item.text}</span>
                    <div className="thread-meta">
                      {item.owner && <>owner: {item.owner} · </>}
                      {item.due_date && <>due {item.due_date}</>}
                      {item.source && <> · from {item.source}</>}
                    </div>
                  </div>
                  {item.status === 'pending' && (
                    <div className="action-buttons">
                      <button
                        className="btn small"
                        onClick={async () => {
                          await api.approveAction(item.id);
                          load();
                        }}
                      >
                        Approve → task
                      </button>
                      <button
                        className="btn small ghost"
                        onClick={async () => {
                          await api.dismissAction(item.id);
                          load();
                        }}
                      >
                        Dismiss
                      </button>
                    </div>
                  )}
                  {item.status === 'approved' && <span className="badge ok">task created</span>}
                  {item.status === 'dismissed' && <span className="badge dim">dismissed</span>}
                </li>
              ))}
            </ul>
          </section>

          <section className="panel">
            <div className="panel-head-row">
              <h2>✍ Suggested response</h2>
              {reply && reply.status === 'draft' && (
                <button className="btn small ghost" onClick={runReply} disabled={jobs.reply}>
                  {jobs.reply ? 'Drafting…' : '⟳ Regenerate'}
                </button>
              )}
            </div>
            {!reply && (
              <>
                <p className="muted">
                  {a?.awaiting_response
                    ? 'This thread is waiting on your reply. Let AI draft it.'
                    : 'No suggested reply for this thread.'}
                </p>
                <button className="btn" onClick={runReply} disabled={jobs.reply}>
                  {jobs.reply ? 'Drafting…' : '✍ Generate suggested reply'}
                </button>
              </>
            )}
            {reply && (
              <div className="reply-card">
                {reply.status === 'sent' ? (
                  <div className="sent-note">
                    <span className="badge ok">sent</span>
                    <p className="muted">Sent {reply.sent_at ? fmtDate(reply.sent_at) : ''}.</p>
                  </div>
                ) : editing ? (
                  <>
                    <input
                      className="input"
                      value={draft.subject}
                      onChange={(e) => setDraft({ ...draft, subject: e.target.value })}
                    />
                    <textarea
                      className="input reply-body-input"
                      rows={12}
                      value={draft.body}
                      onChange={(e) => setDraft({ ...draft, body: e.target.value })}
                    />
                    <div className="action-buttons">
                      <button className="btn" onClick={saveEdit}>Save draft</button>
                      <button className="btn ghost" onClick={() => setEditing(false)}>Cancel</button>
                    </div>
                  </>
                ) : (
                  <>
                    <div className="reply-subject">{reply.subject}</div>
                    <pre className="reply-body">{reply.body}</pre>
                    {reply.rationale && <p className="muted">Approach: {reply.rationale}</p>}
                    <div className="action-buttons approve-bar">
                      <button className="btn" onClick={approveReply}>
                        ✓ Approve &amp; send
                      </button>
                      <button
                        className="btn ghost"
                        onClick={() => {
                          setDraft({ subject: reply.subject, body: reply.body });
                          setEditing(true);
                        }}
                      >
                        ✎ Edit
                      </button>
                    </div>
                    <p className="muted approve-note">Nothing is sent until you approve.</p>
                  </>
                )}
              </div>
            )}
          </section>
        </div>

        {/* Conversation */}
        <div className="col">
          <section className="panel">
            <h2>📨 Conversation</h2>
            <div className="conversation">
              {thread.messages.map((m) => (
                <div key={m.id} className={`msg ${m.is_from_me ? 'me' : ''}`}>
                  <div className="msg-head">
                    <span className="msg-from">{m.from_name || m.from_email}</span>
                    <span className="msg-when">{fmtDate(m.sent_at)}</span>
                  </div>
                  <div className="msg-to muted">to {m.to_emails}</div>
                  <pre className="msg-body">{m.body_text}</pre>
                </div>
              ))}
            </div>
          </section>
        </div>
      </div>
    </div>
  );
}
