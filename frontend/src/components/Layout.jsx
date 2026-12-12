import { NavLink, Outlet } from 'react-router-dom';

export function PriorityBadge({ priority }) {
  const p = priority || 'unanalyzed';
  return <span className={`badge priority-${p}`}>{p === 'unanalyzed' ? 'analyzing…' : p.toUpperCase()}</span>;
}

export function JobChip({ job }) {
  if (!job) return null;
  const icon = job.status === 'succeeded' ? '✓' : job.status === 'failed' ? '✗' : job.status === 'running' ? '⟳' : '…';
  return (
    <span className={`job-chip job-${job.status}`} title={job.error || job.result}>
      {icon} {job.name}
    </span>
  );
}

export default function Layout() {
  return (
    <div className="shell">
      <aside className="sidebar">
        <div className="brand">
          <span className="brand-mark">MP</span>
          <div>
            <div className="brand-name">MailPilot</div>
            <div className="brand-sub">Email Intelligence</div>
          </div>
        </div>
        <nav>
          <NavLink to="/" end>
            <span className="nav-icon">◧</span> Daily Dashboard
          </NavLink>
          <NavLink to="/threads">
            <span className="nav-icon">✉</span> Threads
          </NavLink>
          <NavLink to="/tasks">
            <span className="nav-icon">✓</span> Tasks
          </NavLink>
          <NavLink to="/settings">
            <span className="nav-icon">⚙</span> Settings
          </NavLink>
        </nav>
        <div className="sidebar-foot">
          <div className="foot-label">AI</div>
          <div className="foot-value">corp-chat-max</div>
        </div>
      </aside>
      <main className="main">
        <Outlet />
      </main>
    </div>
  );
}
