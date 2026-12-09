import { useState, type ReactNode } from 'react';
import { useNavigate } from 'react-router';
import { useAnalyticsQuery } from '@databricks/appkit-ui/react';
import { PERSONA, yes } from '../lib/governance';
import { day, dm, useFacts, v } from '../lib/facts';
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

export function TransferAction({ onWritten }: { onWritten: (row: TransferRecord) => void }) {
  const { setDrawer, transfer, setTransfer, setScenario } = useDemo();
  const nav = useNavigate();
  const inv = useAnalyticsQuery('donor_inventory', {});
  const { f } = useFacts();
  const approver = inv.data?.[0]?.program_manager ?? '…';
  const qty = f?.donor_qty ?? 0;
  const justification = f
    ? `Corvane IMU-T7 slip (+${f.delay_days} days) violates Lot 1 Production Readiness (${dm(f.lot1_due)}). ${f.donor_spn} is an approved alternate on SCD ${f.scd_number} (${f.ecn_ref}). ${f.donor_program} stock is transferable (not needed within 120 days); replenishment PO raised to Brightwater.`
    : '';
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const submit = async () => {
    setBusy(true); setErr(null);
    try {
      const r = await fetch('/api/actions/transfer', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ fromProgram: f?.donor_program, toProgram: PERSONA.program, partNumber: f?.donor_hds_pn, supplierPart: `${f?.donor_spn} (alt. for VGP-IMU-T7)`, quantity: qty, needBy: f?.demo_today, chargeNumber: 'VGP-L1-4410-07', justification, approver, requestedBy: PERSONA.email }),
      });
      const j = (await r.json()) as TransferRecord & { error?: string };
      if (!r.ok) throw new Error(j.error ?? 'Write failed');
      setTransfer(j);
      setScenario('recovered');
      onWritten(j);
    } catch (e) { setErr((e as Error).message); } finally { setBusy(false); }
  };

  return (
    <ActionCard eyebrow="Proposed by Genie · inter-program transfer" title={`Transfer ${v(f?.donor_qty)} IMUs from ${v(f?.donor_program)}`}
      footer={transfer
        ? <button className="btn primary" onClick={() => { setDrawer(null); void nav('/'); }}>Back to Mission Control →</button>
        : <><button className="btn primary" onClick={() => void submit()} disabled={busy || !f}>{busy ? 'Writing…' : 'Submit for approval'}</button><button className="btn" onClick={() => setDrawer(null)}>Dismiss</button></>}>
      {transfer ? (
        <LakebaseReceipt id={transfer.transfer_id} table="app.transfer_orders" lines={[
          ['Status', `Waiting for ${v(f?.donor_program)} approval`], ['Approver', transfer.approver], ['Lot 1', `Back on track · ${v(f?.transfer_margin)} days margin`],
        ]} />
      ) : (
        <>
          <Summary rows={[['Part', `${v(f?.donor_qty)} × ${v(f?.donor_spn)}`], ['From → to', `${v(f?.donor_program)} → ${PERSONA.program}`], ['Approver', `${approver} (${v(f?.donor_program)} PM)`]]} />
          {err && <div style={{ color: 'var(--bad)' }}>{err}</div>}
        </>
      )}
    </ActionCard>
  );
}

export function SourcingAction({ onWritten }: { onWritten: (row: SourcingRecord) => void }) {
  const { setDrawer, sourcing, setSourcing } = useDemo();
  const { f } = useFacts();
  const rationale = f
    ? `Corvane OTD fell from ${f.corvane_otd_prior_12m}% to ${f.corvane_otd_12m}% over the last 12 months, with ${f.corvane_escapes_24m} quality escapes and Meridian financial stress class ${f.corvane_stress}. Brightwater: ${f.brightwater_otd_24m}% OTD, ${f.brightwater_escapes_24m} escape${f.brightwater_escapes_24m === 1 ? '' : 's'}, class ${f.brightwater_stress}, supports ${f.brightwater_programs} HDS programs, and ${f.donor_spn} is already approved on SCD ${f.scd_number}.`
    : '';
  const reviewDue = f ? new Date(day(f.demo_today)!.getTime() + 3 * 86400000).toISOString().slice(0, 10) : undefined;
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const submit = async () => {
    setBusy(true); setErr(null);
    try {
      const r = await fetch('/api/actions/sourcing', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ programId: PERSONA.program, partNumber: 'VGP-IMU-T7', fromSupplier: 'Corvane Navigation (SUP-0117)', toSupplier: 'Brightwater Inertial (SUP-0042)', rationale, evidence: { otd_24m: { corvane: f?.corvane_otd_24m, brightwater: f?.brightwater_otd_24m }, escapes_24m: { corvane: f?.corvane_escapes_24m, brightwater: f?.brightwater_escapes_24m }, stress_class: { corvane: f?.corvane_stress, brightwater: f?.brightwater_stress } }, reviewer: 'Priya Natarajan', reviewBoard: 'Sourcing Review Board', reviewDue, requestedBy: PERSONA.email }),
      });
      const j = (await r.json()) as SourcingRecord & { error?: string };
      if (!r.ok) throw new Error(j.error ?? 'Write failed');
      setSourcing(j);
      onWritten(j);
    } catch (e) { setErr((e as Error).message); } finally { setBusy(false); }
  };

  return (
    <ActionCard eyebrow="Proposed by Genie · requires human review" title="Switch IMU supplier"
      footer={sourcing
        ? <button className="btn" onClick={() => setDrawer(null)}>Close</button>
        : <><button className="btn primary" onClick={() => void submit()} disabled={busy || !f}>{busy ? 'Writing…' : 'Send to reviewer'}</button><button className="btn" onClick={() => setDrawer(null)}>Dismiss</button></>}>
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
  const { f } = useFacts();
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
            <div className="dim" style={{ fontSize: 12, padding: 8 }}>{v(f?.specs_exact)} of {v(f?.specs_compared)} specs match exactly</div>
          </div>
        </div>
      </div>
    </>
  );
}

const NOTICE_PDF = 'docs/Corvane_Delay_Notice_4501-22817.pdf';

/** The supplier's 1-page delay notice (PDF in the UC volume) beside the fields AI extracted from it. */
export function NoticeViewer({ onClose }: { onClose: () => void }) {
  const { data } = useAnalyticsQuery('inbox', {});
  const { f } = useFacts();
  const e = data?.find((r) => r.priority === 'Critical');
  const src = '/api/files/files/raw?path=' + encodeURIComponent(NOTICE_PDF);
  const rows: [string, string][] = e ? [
    ['PO', String(e.x_po_number)],
    ['Part', String(e.x_part_number)],
    ['Ship date', `${String(e.x_original_date)} → ${String(e.x_revised_date)}`],
    ['Delay', `${Math.round(Number(e.x_delay_days))} days`],
    ['Root cause', String(e.x_root_cause)],
    ['Expedite', String(e.x_expedite_possible)],
  ] : [];
  return (
    <>
      <div className="dr-scrim" style={{ zIndex: 60 }} onClick={onClose} />
      <div className="docv" role="dialog" aria-label="Supplier delay notice">
        <iframe src={src} title="Corvane supplier delay notice" />
        <div className="docv-side">
          <div className="dr-hd row" style={{ justifyContent: 'space-between' }}>
            <div>
              <div className="eyebrow accent">Read by AI · ai_query</div>
              <div style={{ fontSize: 15, fontWeight: 650, marginTop: 4 }}>Corvane delay notice</div>
            </div>
            <div className="row" style={{ gap: 6 }}>
              <a className="btn ghost" href={src} target="_blank" rel="noreferrer">Open in new tab ↗</a>
              <button className="btn ghost" onClick={onClose} aria-label="Close">✕</button>
            </div>
          </div>
          <div style={{ overflowY: 'auto', padding: '6px 10px' }}>
            <table className="table">
              <tbody>{rows.map(([k, v]) => <tr key={k}><td className="muted" style={{ width: 110 }}>{k}</td><td className={k === 'Ship date' || k === 'PO' ? 'mono' : ''}>{v}</td></tr>)}</tbody>
            </table>
            {e && <div className="dim" style={{ fontSize: 12, padding: 8 }}>Confidence {Math.round(Number(e.x_confidence) * 100)}% · source {v(f?.notice_path)}</div>}
          </div>
        </div>
      </div>
    </>
  );
}
