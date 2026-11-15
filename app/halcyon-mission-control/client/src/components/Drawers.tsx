import { useState, type ReactNode } from 'react';
import { useAnalyticsQuery } from '@databricks/appkit-ui/react';
import { PERSONA, yes } from '../lib/governance';
import { useDemo, type SourcingRecord, type TransferRecord } from '../lib/store';
import { Lock } from './icons';

function Drawer({ title, eyebrow, children, footer, onClose }: { title: string; eyebrow: string; children: ReactNode; footer: ReactNode; onClose: () => void }) {
  return (
    <>
      <div className="dr-scrim" onClick={onClose} />
      <div className="dr" role="dialog" aria-label={title}>
        <div className="dr-hd">
          <div className="eyebrow accent">{eyebrow}</div>
          <div style={{ fontSize: 17, fontWeight: 650, marginTop: 4 }}>{title}</div>
        </div>
        <div className="dr-bd">{children}</div>
        <div className="dr-ft">{footer}</div>
      </div>
    </>
  );
}

function F({ label, children }: { label: string; children: ReactNode }) {
  return <div className="field"><label>{label}</label>{children}</div>;
}

function LakebaseReceipt({ id, table, lines }: { id: string; table: string; lines: [string, string][] }) {
  return (
    <div className="receipt">
      <div className="lb">● Written to Lakebase · {table}</div>
      <div className="mono" style={{ fontSize: 22, fontWeight: 600, margin: '8px 0 10px' }}>{id}</div>
      <table className="table"><tbody>{lines.map(([k, v]) => <tr key={k}><td className="muted">{k}</td><td>{v}</td></tr>)}</tbody></table>
      <div className="dim" style={{ fontSize: 11, marginTop: 8 }}>Serverless Postgres (Lakebase) · project halcyon-ops · transactional, audited, queryable from Unity Catalog.</div>
    </div>
  );
}

export function TransferDrawer() {
  const { drawer, setDrawer, transfer, setTransfer, setScenario } = useDemo();
  const inv = useAnalyticsQuery('donor_inventory', {});
  const approver = inv.data?.[0]?.program_manager ?? 'Dana Whitfield';
  const [qty, setQty] = useState(8);
  const [justification, setJustification] = useState('Corvane IMU-T7 slip (+42 days) violates Lot 1 Production Readiness (29 Jan). NU-30B is an approved alternate on SCD 7731-IMU-04 (ECN-24-0319). TALON-SR need date is Q3 2027; replenishment PO raised to Brightwater.');
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  if (drawer !== 'transfer') return null;

  const submit = async () => {
    setBusy(true); setErr(null);
    try {
      const r = await fetch('/api/actions/transfer', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ fromProgram: 'TALON-SR', toProgram: PERSONA.program, partNumber: 'TSR-NAV-3021', supplierPart: 'NU-30B (alt. for VGP-IMU-T7)', quantity: qty, needBy: '2026-12-07', chargeNumber: 'VGP-L1-4410-07', justification, approver, requestedBy: PERSONA.email }),
      });
      const j = (await r.json()) as TransferRecord & { error?: string };
      if (!r.ok) throw new Error(j.error ?? 'Write failed');
      setTransfer(j);
      setScenario('recovered');
    } catch (e) { setErr((e as Error).message); } finally { setBusy(false); }
  };

  return (
    <Drawer eyebrow="Action · inter-program transfer" title="Create internal transfer PO" onClose={() => setDrawer(null)}
      footer={transfer
        ? <button className="btn primary" onClick={() => setDrawer(null)}>Done</button>
        : <><button className="btn" onClick={() => setDrawer(null)}>Cancel</button><button className="btn primary" onClick={() => void submit()} disabled={busy}>{busy ? 'Writing…' : 'Submit for donor approval'}</button></>}>
      {transfer ? (
        <LakebaseReceipt id={transfer.transfer_id} table="app.transfer_orders" lines={[
          ['Status', 'Pending donor approval'], ['Routed to', `${transfer.approver} (TALON-SR PM)`], ['Quantity', `${transfer.quantity} × NU-30B`],
          ['Ship', 'Tucson → Huntsville, 2 days'], ['Lot 1 impact', 'Back on track · 32 days of margin'], ['Replenishment', 'Brightwater PO raised for TALON-SR Lot 5'],
        ]} />
      ) : (
        <>
          <div className="grid" style={{ gridTemplateColumns: '1fr 1fr' }}>
            <F label="From program"><input className="input" value="TALON-SR · Tucson, AZ" readOnly /></F>
            <F label="To program"><input className="input" value={`${PERSONA.program} · Huntsville, AL`} readOnly /></F>
            <F label="Part"><input className="input mono" value="TSR-NAV-3021 (NU-30B)" readOnly /></F>
            <F label="Quantity"><input className="input mono" type="number" value={qty} min={1} max={8} onChange={(e) => setQty(Number(e.target.value))} /></F>
            <F label="Need by"><input className="input mono" value="2026-12-07" readOnly /></F>
            <F label="Charge number"><input className="input mono" value="VGP-L1-4410-07" readOnly /></F>
          </div>
          <F label="Approver (owning PM)"><input className="input" value={`${approver} · pm_talon_sr`} readOnly /></F>
          <F label="Justification"><textarea className="input" rows={5} value={justification} onChange={(e) => setJustification(e.target.value)} /></F>
          <div className="dim" style={{ fontSize: 11, display: 'flex', gap: 6 }}><Lock /> Unit cost and allocation stay masked until the TALON-SR PM approves. Approval is recorded in Lakebase.</div>
          {err && <div style={{ color: 'var(--bad)' }}>{err}</div>}
        </>
      )}
    </Drawer>
  );
}

export function SourcingDrawer() {
  const { drawer, setDrawer, sourcing, setSourcing } = useDemo();
  const [rationale, setRationale] = useState('Corvane OTD fell from 88% to 53% over the last 12 months, with 7 quality escapes and Meridian financial stress class 4 (deteriorating). Brightwater: 98% OTD, 1 escape, class 1, supports 4 HDS programs, and NU-30B is already approved on SCD 7731-IMU-04.');
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  if (drawer !== 'sourcing') return null;

  const submit = async () => {
    setBusy(true); setErr(null);
    try {
      const r = await fetch('/api/actions/sourcing', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ programId: PERSONA.program, partNumber: 'VGP-IMU-T7', fromSupplier: 'Corvane Navigation (SUP-0117)', toSupplier: 'Brightwater Inertial (SUP-0042)', rationale, evidence: { otd_24m: { corvane: 69.7, brightwater: 97.8 }, escapes_24m: { corvane: 7, brightwater: 1 }, stress_class: { corvane: 4, brightwater: 1 } }, reviewer: 'Priya Natarajan', reviewBoard: 'Sourcing Review Board', reviewDue: '2026-12-10', requestedBy: PERSONA.email }),
      });
      const j = (await r.json()) as SourcingRecord & { error?: string };
      if (!r.ok) throw new Error(j.error ?? 'Write failed');
      setSourcing(j);
    } catch (e) { setErr((e as Error).message); } finally { setBusy(false); }
  };

  return (
    <Drawer eyebrow="Action · requires human review" title="Request preferred-source switch" onClose={() => setDrawer(null)}
      footer={sourcing
        ? <button className="btn primary" onClick={() => setDrawer(null)}>Done</button>
        : <><button className="btn" onClick={() => setDrawer(null)}>Cancel</button><button className="btn primary" onClick={() => void submit()} disabled={busy}>{busy ? 'Writing…' : 'Send to reviewer'}</button></>}>
      {sourcing ? (
        <LakebaseReceipt id={sourcing.request_id} table="app.sourcing_change_requests" lines={[
          ['Status', 'Pending human review'], ['Reviewer', `${sourcing.reviewer} · Director, Supply Chain`], ['Board', sourcing.review_board],
          ['Decision due', String(sourcing.review_due).slice(0, 10)], ['Change', 'VGP-IMU-T7 preferred source: Corvane → Brightwater (Lot 2+)'],
        ]} />
      ) : (
        <>
          <div className="grid" style={{ gridTemplateColumns: '1fr 1fr' }}>
            <F label="Part"><input className="input mono" value="VGP-IMU-T7 · SCD 7731-IMU-04" readOnly /></F>
            <F label="Effective"><input className="input" value="Lot 2 onward" readOnly /></F>
            <F label="Current source"><input className="input" value="Corvane Navigation" readOnly /></F>
            <F label="Proposed source"><input className="input" value="Brightwater Inertial" readOnly /></F>
          </div>
          <F label="Rationale (from Genie analysis)"><textarea className="input" rows={6} value={rationale} onChange={(e) => setRationale(e.target.value)} /></F>
          <F label="Reviewer"><input className="input" value="Priya Natarajan · Sourcing Review Board · due 10 Dec" readOnly /></F>
          <div className="dim" style={{ fontSize: 11 }}>AI recommends; people decide. The change takes effect only after the board approves it.</div>
          {err && <div style={{ color: 'var(--bad)' }}>{err}</div>}
        </>
      )}
    </Drawer>
  );
}

export function DocViewer() {
  const { docOpen, setDocOpen } = useDemo();
  const spec = useAnalyticsQuery('spec_compare', {});
  if (!docOpen) return null;
  const src = '/api/files/files/raw?path=' + encodeURIComponent('docs/Brightwater_NU-30B_Datasheet.pdf');
  return (
    <>
      <div className="dr-scrim" style={{ zIndex: 60 }} onClick={() => setDocOpen(false)} />
      <div className="docv" role="dialog" aria-label="Datasheet">
        <iframe src={src} title="Brightwater NU-30B datasheet" />
        <div className="docv-side">
          <div className="dr-hd row" style={{ justifyContent: 'space-between' }}>
            <div>
              <div className="eyebrow accent">Unstructured · ai_parse_document → ai_extract</div>
              <div style={{ fontSize: 15, fontWeight: 650, marginTop: 4 }}>Extracted specs vs IMU-T7</div>
            </div>
            <button className="btn ghost" onClick={() => setDocOpen(false)}>✕</button>
          </div>
          <div style={{ overflowY: 'auto', padding: '6px 10px' }}>
            <div className="row" style={{ gap: 6, padding: '6px 6px 10px', flexWrap: 'wrap' }}>
              <span className="badge accent">NSN 6605-01-734-2218</span><span className="badge accent">SCD 7731-IMU-04 Rev C</span><span className="badge accent">QTP-IMU-118</span><span className="badge warn"><Lock /> ITAR</span>
            </div>
            <table className="table">
              <thead><tr><th>Attribute</th><th>IMU-T7 (Corvane)</th><th>NU-30B (datasheet)</th><th /></tr></thead>
              <tbody>
                {(spec.data ?? []).map((s) => (
                  <tr key={s.attribute}>
                    <td className="muted">{s.attribute}</td><td className="mono">{s.imu_t7}</td>
                    <td className="mono"><span className={yes(s.exact_match) ? 'hl' : ''}>{s.nu_30b}</span></td>
                    <td style={{ color: yes(s.exact_match) ? 'var(--ok)' : 'var(--warn)' }}>{yes(s.exact_match) ? '✓' : '≈'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <div className="dim" style={{ fontSize: 11, padding: 8 }}>11 exact matches · mass within 0.01 kg · stored in rahul_rokkam.halcyon_scm.part_spec_extract</div>
          </div>
        </div>
      </div>
    </>
  );
}
