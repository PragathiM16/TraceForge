import { NavLink, Outlet } from 'react-router-dom'

const NAV = [
  { to: '/dashboard', label: 'Dashboard', icon: '▦' },
  { to: '/explorer', label: 'Legacy Repository', icon: '🗂' },
  { to: '/rules', label: 'Business Rules', icon: '📏' },
  { to: '/agents', label: 'Agent Centre', icon: '🤖' },
  { to: '/traceability', label: 'Traceability', icon: '🔗' },
  { to: '/workspace', label: 'Modernization', icon: '🛠' },
  { to: '/parity', label: 'Parity & Assurance', icon: '✓' },
  { to: '/governance', label: 'Governance & Audit', icon: '🛡' },
]

export default function AppLayout() {
  return (
    <div className="layout">
      <aside className="sidebar">
        <div className="brand">
          <div className="name">Trace<span>Forge</span></div>
          <div className="tag">Agentic Legacy Modernization & Assurance</div>
        </div>
        <nav className="nav">
          {NAV.map((n) => (
            <NavLink key={n.to} to={n.to} className={({ isActive }) => (isActive ? 'active' : '')}>
              <span>{n.icon}</span> {n.label}
            </NavLink>
          ))}
        </nav>
        <div className="foot">
          Prototype — synthetic demo data.<br />From Legacy Intelligence to Verified Transformation.
        </div>
      </aside>
      <main className="main">
        <Outlet />
      </main>
    </div>
  )
}
