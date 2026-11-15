import { useState, type ReactNode } from 'react';
import { useNavigate } from 'react-router';
import { useAnalyticsQuery } from '@databricks/appkit-ui/react';
import { PERSONA, yes } from '../lib/governance';
import { useDemo, type SourcingRecord, type TransferRecord } from '../lib/store';

function ActionCard({ title, eyebrow, children, footer }: { title: string; eyebrow: string; children: ReactNode; footer: ReactNode }) {
  return (
    <div className="card bar-accent" style={{ padding: '18px 22px', maxWidth: 720 }}>
      <div className="eyebrow accent">{eyebrow}</div>
      <div style={{ fontSize: 20, fontWeight: 650, margin: '6px 0 12px' }}>{title}</div>
      <div className="grid" style={{ gap: 12 }}>{children}</div>
      <div className="row" style={{ gap: 8, marginTop: 16 }}>{footer}</div>
    </div>
  );
}

function Summary({ rows }: { rows: [string, string][] }) {
  return (
    <table className="table" style={{ fontSize: 14 }}>
      <tbody>{rows.map(([k, v]) => <tr key={k}><td className="muted" style={{ width: 120 }}>{k}</td><td style={{ color: 'var(--fg)' }}>{v}</td></tr>)}</tbody>
    </table>
  );
}

function LakebaseReceipt({ id, table, lines }: { id: string; table: string; lines: [string, string][] }) {
  return (
    <div className="receipt">
      <div className="lb">● Written to Lakebase · {table}</div>
      <div className="mono" style={{ fontSize: 22, fontWeight: 600, margin: '8px 0 10px' }}>{id}</div>
      <table className="table"><tbody>{lines.map(([k, v]) => <tr key={k}><td className="muted">{k}</td><td>{v}</td></tr>)}</tbody></table>
    </div>
  );
}

export function TransferAction({ onWritten }: { onWritten: () => void }) {
  const { setDrawer, transfer, setTransfer, setScenario } = useDemo();
  const nav = useNavigate();
  const inv = useAnalyticsQuery('donor_inventory', {});
  const approver = inv.data?.[0]?.program_manager ?? 'Dana Whitfield';
  const qty = 8;
  const [justification] = useState('Corvane IMU-T7 slip (+42 days) violates Lot 1 Production Readiness (29 Jan). NU-30B is an approved alternate on SCD 7731-IMU-04 (ECN-24-0319). TALON-SR need date is Q3 2027; replenishment PO raised to Brightwater.');
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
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
      onWritten();
    } catch (e) { setErr((e as Error).message); } finally { setBusy(false); }
  };

  return (
    <ActionCard eyebrow="Proposed by Genie · inter-program transfer" title="Transfer 8 IMUs from TALON-SR"
      footer={transfer
        ? <button className="btn primary" onClick={() => { setDrawer(null); void nav('/'); }}>Back to Mission Control →</button>
        : <><button className="btn primary" onClick={() => void submit()} disabled={busy}>{busy ? 'Writing…' : 'Submit for approval'}</button><button className="btn" onClick={() => setDrawer(null)}>Dismiss</button></>}>
      {transfer ? (
        <LakebaseReceipt id={transfer.transfer_id} table="app.transfer_orders" lines={[
          ['Status', 'Waiting for TALON-SR approval'], ['Approver', transfer.approver], ['Lot 1', 'Back on track'],
        ]} />
      ) : (
        <>
          <Summary rows={[['Part', `${qty} × NU-30B`], ['From → to', `TALON-SR → ${PERSONA.program}`], ['Approver', `${approver} (TALON-SR PM)`]]} />
          {err && <div style={{ color: 'var(--bad)' }}>{err}</div>}
        </>
      )}
    </ActionCard>
  );
}

export function SourcingAction({ onWritten }: { onWritten: () => void }) {
  const { setDrawer, sourcing, setSourcing } = useDemo();
  const [rationale] = useState('Corvane OTD fell from 88% to 53% over the last 12 months, with 7 quality escapes and Meridian financial stress class 4 (deteriorating). Brightwater: 98% OTD, 1 escape, class 1, supports 4 HDS programs, and NU-30B is already approved on SCD 7731-IMU-04.');
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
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
      onWritten();
    } catch (e) { setErr((e as Error).message); } finally { setBusy(false); }
  };

  return (
    <ActionCard eyebrow="Proposed by Genie · requires human review" title="Switch IMU supplier"
      footer={sourcing
        ? <button className="btn" onClick={() => setDrawer(null)}>Close</button>
        : <><button className="btn primary" onClick={() => void submit()} disabled={busy}>{busy ? 'Writing…' : 'Send to reviewer'}</button><button className="btn" onClick={() => setDrawer(null)}>Dismiss</button></>}>
      {sourcing ? (
        <LakebaseReceipt id={sourcing.request_id} table="app.sourcing_change_requests" lines={[
          ['Status', 'Waiting for human review'], ['Reviewer', sourcing.reviewer], ['Due', String(sourcing.review_due).slice(0, 10)],
        ]} />
      ) : (
        <>
          <Summary rows={[['Part', 'IMU-T7 (Lot 2 onward)'], ['Switch', 'Corvane → Brightwater'], ['Reviewer', 'Priya Natarajan, Sourcing Review Board']]} />
          <div className="muted" style={{ fontSize: 13 }}>AI recommends. A person approves.</div>
          {err && <div style={{ color: 'var(--bad)' }}>{err}</div>}
        </>
      )}
    </ActionCard>
  );
}

const KEY_SPECS = ['Gyro bias stability', 'Sensing axes', 'Mass', 'Power', 'Connector', 'Operating temperature'];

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
              <div className="eyebrow accent">Parsed from PDF</div>
              <div style={{ fontSize: 15, fontWeight: 650, marginTop: 4 }}>NU-30B vs IMU-T7</div>
            </div>
            <button className="btn ghost" onClick={() => setDocOpen(false)}>✕</button>
          </div>
          <div style={{ overflowY: 'auto', padding: '6px 10px' }}>
            <table className="table">
              <thead><tr><th>Attribute</th><th>IMU-T7 (Corvane)</th><th>NU-30B (datasheet)</th><th /></tr></thead>
              <tbody>
                {(spec.data ?? []).filter((s) => KEY_SPECS.includes(s.attribute)).map((s) => (
                  <tr key={s.attribute}>
                    <td className="muted">{s.attribute}</td><td className="mono">{s.imu_t7}</td>
                    <td className="mono"><span className={yes(s.exact_match) ? 'hl' : ''}>{s.nu_30b}</span></td>
                    <td style={{ color: yes(s.exact_match) ? 'var(--ok)' : 'var(--warn)' }}>{yes(s.exact_match) ? '✓' : '≈'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <div className="dim" style={{ fontSize: 12, padding: 8 }}>11 of 12 specs match exactly</div>
          </div>
        </div>
      </div>
    </>
  );
}
