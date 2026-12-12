import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../api';
import { PriorityBadge } from './Layout';

export default function Tasks() {
  const [tasks, setTasks] = useState([]);
  const [filter, setFilter] = useState('open');

  const load = useCallback(async () => {
    setTasks(await api.tasks({ status: filter || '' }));
  }, [filter]);

  useEffect(() => {
    load().catch(() => {});
  }, [load]);

  return (
    <div className="page">
      <div className="page-head">
        <h1>Tasks</h1>
        <div className="filters">
          <select className="input" value={filter} onChange={(e) => setFilter(e.target.value)}>
            <option value="open">Open</option>
            <option value="completed">Completed</option>
            <option value="dismissed">Dismissed</option>
            <option value="">All</option>
          </select>
        </div>
      </div>

      <div className="panel">
        {tasks.length === 0 && <p className="muted">No tasks. Approve action items on a thread to create one.</p>}
        <ul className="action-list">
          {tasks.map((t) => (
            <li key={t.id} className="action-item">
              <label className="task-check">
                <input
                  type="checkbox"
                  checked={t.status === 'completed'}
                  onChange={() =>
                    api.updateTask(t.id, { status: t.status === 'completed' ? 'open' : 'completed' }).then(load)
                  }
                />
                <span className={t.status === 'completed' ? 'done' : ''}>
                  {t.title}
                  {t.thread_id && (
                    <>
                      {' '}
                      <Link className="task-link" to={`/threads/${t.thread_id}`}>
                        (thread)
                      </Link>
                    </>
                  )}
                </span>
              </label>
              <div className="thread-meta">
                {t.due_date && <span>due {t.due_date} · </span>}
                <PriorityBadge priority={t.priority} />
                {t.description && <span> · {t.description}</span>}
              </div>
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}
