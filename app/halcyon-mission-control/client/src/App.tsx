import { createBrowserRouter, RouterProvider, NavLink, Outlet } from 'react-router';
import { useEffect, useState } from 'react';
import { DemoProvider, useDemo } from './lib/store';
import { FactsProvider } from './lib/facts';
import { PERSONA, usePolicies } from './lib/governance';
import { replayEnabled, setReplay } from './lib/genie';
import { sessionSince } from './lib/session';
import { GeniePanel } from './components/GeniePanel';
import { DocViewer } from './components/Drawers';
import { GenieMark, HalcyonMark, Lock } from './components/icons';
import { MissionControl } from './pages/MissionControl';
import { InventoryPage } from './pages/InventoryPage';
import { ActionsPage } from './pages/ActionsPage';
import { SupplierAnalysisPage } from './pages/SupplierAnalysisPage';
import { SharePage } from './pages/SharePage';

const nav = ({ isActive }: { isActive: boolean }) => `nav-item${isActive ? ' active' : ''}`;

function Layout() {
  const { openGenie, resetAll, scenario, sessionKey, genieFresh, drawer } = useDemo();
  const [replay, setReplayState] = useState(replayEnabled());
  const [govOpen, setGovOpen] = useState(false);
  const { policies } = usePolicies();

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (!e.shiftKey || !e.altKey) return;
      if (e.code === 'KeyR') { const v = !replayEnabled(); setReplay(v); setReplayState(v); }
      if (e.code === 'KeyX') { void fetch('/api/actions/reset', { method: 'POST' }).then(resetAll); }
      if (e.code === 'KeyG') openGenie();
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [openGenie, resetAll]);

  return (
    <div className="shell">
      <aside className="rail">
        <div className="brand">
          <HalcyonMark />
          <div><div className="brand-name">Halcyon</div><div className="brand-sub">Defense Systems</div></div>
        </div>
        <div className="powered"><i /> Powered by Databricks</div>
        <div className="nav-group">Program</div>
        <NavLink to="/" end className={nav}>Mission Control {scenario === 'delayed' && <span className="count">1</span>}</NavLink>
        <NavLink to="/inventory" className={nav}>Inventory search</NavLink>
        <NavLink to="/actions" className={nav}>Actions &amp; approvals {drawer && <span className="count" style={{ color: 'var(--accent)' }}>1</span>}</NavLink>
        <NavLink to="/suppliers" className={nav}>Supplier analysis</NavLink>
        <NavLink to="/share" className={nav}>Share with program office</NavLink>
        <div className="nav-group">Assist</div>
        <button className="nav-item" onClick={() => openGenie()}><GenieMark size={14} /> Ask Genie</button>
        <div className="rail-foot">
          Synthetic data · fictional company<br />
          {replay && <span style={{ color: 'var(--warn)' }}>● rehearsal replay on</span>}
        </div>
      </aside>
      <div className="main">
        <header className="topbar">
          <div className="prog-switch"><span className="dot" />{PERSONA.program}<span className="dim">▾</span></div>
          <span className="muted" style={{ fontSize: 12 }}>Glide Phase Interceptor · Missile Defense Agency</span>
          <div className="spacer" />
          <button className="btn ghost" style={{ padding: '5px 9px' }} onClick={() => setGovOpen((o) => !o)}><Lock /> Governance lens</button>
          <div className="persona">
            <div style={{ textAlign: 'right' }}>
              <div className="persona-name">{PERSONA.name}</div>
              <div className="persona-role">{PERSONA.role} · {PERSONA.program}</div>
            </div>
            <div className="avatar">{PERSONA.initials}</div>
          </div>
        </header>
        {govOpen && (
          <div className="card" style={{ position: 'absolute', top: 58, right: 18, width: 460, zIndex: 40, padding: 14 }}>
            <div className="eyebrow accent">Unity Catalog policies in effect for you</div>
            <div className="row" style={{ gap: 6, flexWrap: 'wrap', margin: '8px 0 10px' }}>{[`program = ${PERSONA.program}`, 'itar_us_person', 'no cross-program commercials'].map((g) => <span key={g} className="group-chip">{g}</span>)}</div>
            {policies.map((p) => (
              <div key={p.id} style={{ padding: '8px 0', borderTop: '1px solid var(--card-bd)' }}>
                <div className="row" style={{ justifyContent: 'space-between' }}><b style={{ fontSize: 12.5 }}>{p.name}</b><span className="badge">{p.kind}</span></div>
                <div className="mono dim" style={{ fontSize: 10.5, margin: '3px 0' }}>{p.appliesTo}</div>
                <div className="muted" style={{ fontSize: 11.5 }}>{p.rule}</div>
              </div>
            ))}
            <div className="dim" style={{ fontSize: 10.5, borderTop: '1px solid var(--card-bd)', paddingTop: 8 }}>Enforced by Unity Catalog from your entitlements. Genie runs as you; the app's queries run as the app with your entitlements. Model calls are usage-tracked by Unity AI Gateway.</div>
          </div>
        )}
        <main className="content"><Outlet /></main>
        {/* Remounting starts a new conversation: on reset, or when a caller asks for a fresh one. */}
        <GeniePanel key={`${sessionKey}-${genieFresh}`} />
      </div>
      <DocViewer />
    </div>
  );
}

const router = createBrowserRouter([
  {
    element: <Layout />,
    children: [
      { path: '/', element: <MissionControl /> },
      { path: '/inventory', element: <InventoryPage /> },
      { path: '/actions', element: <ActionsPage /> },
      { path: '/suppliers', element: <SupplierAnalysisPage /> },
      { path: '/share', element: <SharePage /> },
    ],
  },
]);

export default function App() {
  useEffect(() => { document.body.classList.add('gsc'); void sessionSince().catch(() => undefined); }, []);
  return (
    <DemoProvider>
      <FactsProvider>
      <RouterProvider router={router} />
      </FactsProvider>
    </DemoProvider>
  );
}
