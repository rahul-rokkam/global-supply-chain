import { useEffect, useState } from 'react';
import { day, dm, PENDING, useFacts, v, type Facts } from '../lib/facts';
import { PERSONA } from '../lib/governance';
import { useDemo } from '../lib/store';
import { Lock } from '../components/icons';
import { actionsUrl } from '../lib/session';

// Share Lot 1 delivery progress with the government program office through Open Sharing (simulated, B09).
// The request is written to Lakebase (app.data_shares) and the shared items to app.share_outbox; revoking hides them.

const RECIPIENT = {
  org: 'Missile Defense Agency · Program Office',
  dept: 'Department of War',
  contact: 'Col. R. Hayes, Program Manager',
};
const SHARE_NAME = 'halcyon_lot1_delivery_progress';

interface Item { id: string; label: string; detail: (f: Facts | null) => string; object: string; defaultOn: boolean }
const ITEMS: Item[] = [
  { id: 'milestone', label: 'Lot 1 milestone status', detail: (f) => `Forecast against the ${f ? dm(f.lot1_due) : PENDING} due date`, object: 'metric view mv_milestone_readiness', defaultOn: true },
  { id: 'schedule', label: 'Delivery schedule', detail: () => 'Critical-path dates for the 6 interceptors', object: 'work_orders · Lot 1', defaultOn: true },
  { id: 'recovery', label: 'Recovery actions', detail: () => 'Transfer and supplier-change status, no costs', object: 'Lakebase app.transfer_orders · app.sourcing_change_requests', defaultOn: true },
  { id: 'supplier', label: 'IMU supplier performance', detail: () => 'On-time delivery and quality escapes', object: 'metric view mv_supplier_performance', defaultOn: false },
];
const NEVER = [
  { label: 'Unit costs and pricing', why: 'Column mask · proprietary commercials' },
  { label: "Other programs' data", why: 'Row filter · program_boundary' },
];

interface ShareRow { share_id: string; created_at: string; recipient: string; items: string; mode: string; expires_on: string; status: string }

const DAY = 86400000;
const isoDay = (d: Date) => d.toISOString().slice(0, 10);
const fmtDay = (s: string) => new Date(`${s.slice(0, 10)}T12:00:00`).toLocaleDateString([], { month: 'short', day: 'numeric', year: 'numeric' });

export function SharePage() {
  const { scenario, transfer, sourcing } = useDemo();
  const [picked, setPicked] = useState<Set<string>>(() => new Set(ITEMS.filter((i) => i.defaultOn).map((i) => i.id)));
  const [mode, setMode] = useState<'live' | 'snapshot'>('live');
  const [days, setDays] = useState(30);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [share, setShare] = useState<ShareRow | null>(null);

  // Show a share made earlier in this session, if any.
  useEffect(() => {
    void actionsUrl().then((u) => fetch(u)).then(async (r) => {
      const j = (await r.json()) as { shares?: ShareRow[] };
      const active = j.shares?.find((s) => s.status === 'active');
      if (active) setShare(active);
    }).catch(() => undefined);
  }, []);

  const { f } = useFacts();
  const proj = f ? day(scenario === 'baseline' ? f.baseline_completion : scenario === 'delayed' ? f.revised_completion : f.transfer_completion) : null;
  const late = f && proj ? Math.round((proj.getTime() - day(f.lot1_due)!.getTime()) / DAY) : null;
  const status = late === null ? { text: PENDING, cls: '' } : late > 0 ? { text: `At risk · +${late} days`, cls: 'bad' } : { text: `On track · ${-late} days margin`, cls: 'ok' };
  const recovery = transfer
    ? `Transfer ${transfer.transfer_id} of ${transfer.quantity} approved-alternate IMUs · ${transfer.status.replace(/_/g, ' ')}`
    : sourcing ? `Supplier change ${sourcing.request_id} · in review` : 'No open recovery actions';
  const preview: Record<string, string> = {
    milestone: status.text,
    schedule: `Projected completion ${proj ? proj.toLocaleDateString([], { month: 'short', day: 'numeric' }) : PENDING}`,
    recovery,
    supplier: `Corvane ${v(f?.corvane_otd_12m)}% on time · Brightwater ${v(f?.brightwater_otd_12m)}%`,
  };
  const chosen = ITEMS.filter((i) => picked.has(i.id));
  const expires = isoDay(new Date(Date.now() + days * DAY));

  const toggle = (id: string) => setPicked((s) => { const n = new Set(s); if (n.has(id)) n.delete(id); else n.add(id); return n; });

  const submit = async () => {
    setBusy(true); setErr(null);
    try {
      const r = await fetch('/api/actions/share', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ programId: PERSONA.program, recipient: `${RECIPIENT.org} (${RECIPIENT.dept})`, items: chosen.map((i) => i.label), mode, expiresOn: expires, sharedBy: PERSONA.email }),
      });
      const j = (await r.json()) as ShareRow & { error?: string };
      if (!r.ok) throw new Error(j.error ?? 'Share failed');
      setShare(j);
    } catch (e) { setErr((e as Error).message); } finally { setBusy(false); }
  };

  const revoke = async () => {
    if (!share) return;
    setBusy(true); setErr(null);
    try {
      const r = await fetch(`/api/actions/share/${share.share_id}/revoke`, { method: 'POST' });
      const j = (await r.json()) as { error?: string };
      if (!r.ok) throw new Error(j.error ?? 'Revoke failed');
      setShare(null);
    } catch (e) { setErr((e as Error).message); } finally { setBusy(false); }
  };

  return (
    <div className="grid" style={{ gap: 18, maxWidth: 1200 }}>
      <div>
        <div className="eyebrow accent">Open Sharing · {RECIPIENT.dept}</div>
        <h1 className="mc-title" style={{ fontSize: 32, marginBottom: 4 }}>Share Lot 1 progress with the program office</h1>
        <div className="muted" style={{ fontSize: 14 }}>{RECIPIENT.org} · {RECIPIENT.contact}</div>
      </div>

      {share ? (
        <div className="card bar-ok" style={{ padding: '20px 24px' }}>
          <div className="row" style={{ justifyContent: 'space-between', alignItems: 'flex-start', gap: 24 }}>
            <div>
              <div className="eyebrow ok">● Shared · {share.mode === 'live' ? 'live, updates as data changes' : 'snapshot'}</div>
              <div style={{ fontSize: 19, fontWeight: 650, marginTop: 8 }}>The program office can now see Lot 1 progress</div>
              <div className="muted" style={{ fontSize: 13, marginTop: 8 }}>{share.items}</div>
              <div className="row" style={{ gap: 18, marginTop: 12, fontSize: 12.5 }}>
                <span className="muted">Share <b className="mono" style={{ color: 'var(--fg)' }}>{SHARE_NAME}</b></span>
                <span className="muted">Expires <b style={{ color: 'var(--fg)' }}>{fmtDay(share.expires_on)}</b></span>
                <span className="muted">Record <b className="mono" style={{ color: 'var(--fg)' }}>{share.share_id}</b></span>
              </div>
            </div>
            <button className="btn" onClick={() => void revoke()} disabled={busy}>{busy ? 'Revoking…' : 'Revoke access'}</button>
          </div>
          <div className="dim" style={{ fontSize: 11.5, marginTop: 14 }}>They read it in their own tools. No copies or email attachments, and every read is logged in Unity Catalog.</div>
        </div>
      ) : (
        <div className="grid" style={{ gridTemplateColumns: '1.15fr 1fr', gap: 18 }}>
          <div className="card" style={{ padding: '16px 18px' }}>
            <div className="eyebrow">Choose what to share</div>
            <div style={{ marginTop: 10, display: 'flex', flexDirection: 'column', gap: 8 }}>
              {ITEMS.map((i) => (
                <label key={i.id} className={`share-opt${picked.has(i.id) ? ' on' : ''}`}>
                  <input type="checkbox" checked={picked.has(i.id)} onChange={() => toggle(i.id)} />
                  <div>
                    <div style={{ fontWeight: 600, fontSize: 14 }}>{i.label}</div>
                    <div className="muted" style={{ fontSize: 12.5 }}>{i.detail(f)}</div>
                    <div className="mono dim" style={{ fontSize: 10.5, marginTop: 2 }}>{i.object}</div>
                  </div>
                </label>
              ))}
              {NEVER.map((x) => (
                <div key={x.label} className="share-opt locked">
                  <Lock />
                  <div>
                    <div style={{ fontWeight: 600, fontSize: 14 }}>{x.label}</div>
                    <div className="dim" style={{ fontSize: 12 }}>Never shared · {x.why}</div>
                  </div>
                </div>
              ))}
            </div>
            <div className="row" style={{ gap: 20, marginTop: 14, flexWrap: 'wrap', fontSize: 13 }}>
              <div className="row" style={{ gap: 6 }}>
                <span className="muted">Access</span>
                <div className="seg">
                  <button className={mode === 'live' ? 'on' : ''} onClick={() => setMode('live')}>Live</button>
                  <button className={mode === 'snapshot' ? 'on' : ''} onClick={() => setMode('snapshot')}>Snapshot</button>
                </div>
              </div>
              <div className="row" style={{ gap: 6 }}>
                <span className="muted">Expires in</span>
                <div className="seg">
                  {[30, 60, 90].map((d) => <button key={d} className={days === d ? 'on' : ''} onClick={() => setDays(d)}>{d} days</button>)}
                </div>
              </div>
            </div>
          </div>

          <div className="card" style={{ padding: '16px 18px', display: 'flex', flexDirection: 'column' }}>
            <div className="eyebrow">What the program office will see</div>
            {chosen.length === 0 && <div className="muted" style={{ marginTop: 20 }}>Pick at least one item to share.</div>}
            <div style={{ marginTop: 10, display: 'flex', flexDirection: 'column', gap: 10, flex: 1 }}>
              {chosen.map((i) => (
                <div key={i.id} className="share-prev">
                  <div className="dim" style={{ fontSize: 11 }}>{i.label}</div>
                  <div style={{ fontSize: 15, fontWeight: 600, marginTop: 2, color: i.id === 'milestone' ? `var(--${status.cls})` : 'var(--fg)' }}>{preview[i.id]}</div>
                </div>
              ))}
            </div>
            <div className="dim" style={{ fontSize: 11, marginTop: 10 }}>{mode === 'live' ? 'Live: updates as the data changes' : `Snapshot as of ${fmtDay(isoDay(new Date()))}`} · access ends {fmtDay(expires)}</div>
          </div>
        </div>
      )}

      {!share && (
        <div className="row" style={{ gap: 12 }}>
          <button className="btn primary" style={{ padding: '11px 18px', fontSize: 14 }} onClick={() => void submit()} disabled={busy || chosen.length === 0}>
            {busy ? 'Sharing…' : `Share ${chosen.length} item${chosen.length === 1 ? '' : 's'} with the program office →`}
          </button>
          <span className="muted" style={{ fontSize: 12.5 }}>Read-only, through Open Sharing (simulated in this demo). You can revoke it any time.</span>
        </div>
      )}
      {err && <div style={{ color: 'var(--bad)' }}>{err}</div>}
    </div>
  );
}
