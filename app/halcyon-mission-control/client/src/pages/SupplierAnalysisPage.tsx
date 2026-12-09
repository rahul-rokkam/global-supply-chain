import { useAnalyticsQuery } from '@databricks/appkit-ui/react';
import { useState } from 'react';
import { PERSONA } from '../lib/governance';
import { useDemo, type SourcingRecord } from '../lib/store';
import { day, useFacts, v } from '../lib/facts';

const CORVANE = 'SUP-0117';
const BRIGHTWATER = 'SUP-0042';
const n = (x: unknown) => Number(x);
/** Which side is better on a metric: higher is better unless lowerIsBetter. */
const side = (a: unknown, b: unknown, lowerIsBetter = false): 'a' | 'b' => ((n(b) > n(a)) !== lowerIsBetter ? 'b' : 'a');

export function SupplierAnalysisPage() {
  const cmp = useAnalyticsQuery('supplier_compare', {});
  const cor = cmp.data?.find((r) => r.supplier_id === CORVANE);
  const bw = cmp.data?.find((r) => r.supplier_id === BRIGHTWATER);

  const rows: { label: string; a: string; b: string; better: 'a' | 'b' }[] = cor && bw ? [
    { label: 'On-time delivery, 12 mo', a: `${n(cor.otd_12m)}%`, b: `${n(bw.otd_12m)}%`, better: side(cor.otd_12m, bw.otd_12m) },
    { label: 'Avg days late, 12 mo', a: `${n(cor.avg_days_late_12m)}`, b: `${n(bw.avg_days_late_12m)}`, better: side(cor.avg_days_late_12m, bw.avg_days_late_12m, true) },
    { label: 'Quality escapes, 24 mo', a: `${n(cor.escapes_24m)}`, b: `${n(bw.escapes_24m)}`, better: side(cor.escapes_24m, bw.escapes_24m, true) },
    { label: 'IMU lead time', a: `${n(cor.imu_lead_time_weeks)} wk`, b: `${n(bw.imu_lead_time_weeks)} wk`, better: side(cor.imu_lead_time_weeks, bw.imu_lead_time_weeks, true) },
    { label: 'HDS programs supported', a: `${n(cor.hds_programs)}`, b: `${n(bw.hds_programs)}`, better: side(cor.hds_programs, bw.hds_programs) },
    { label: 'Employees', a: n(cor.employees).toLocaleString(), b: n(bw.employees).toLocaleString(), better: side(cor.employees, bw.employees) },
    { label: 'Financial stress (Meridian)', a: `${n(cor.financial_stress_class)} · ${cor.risk_trend}`, b: `${n(bw.financial_stress_class)} · ${bw.risk_trend}`, better: side(cor.financial_stress_class, bw.financial_stress_class, true) },
  ] : [];

  return (
    <div className="grid" style={{ gap: 20, maxWidth: 1320 }}>
      <div className="row" style={{ justifyContent: 'space-between', alignItems: 'flex-end' }}>
        <div>
          <div className="eyebrow accent">Supplier analysis · IMU-T7</div>
          <h1 className="mc-title" style={{ fontSize: 32, marginBottom: 0 }}>Brightwater vs Corvane</h1>
        </div>
        {bw && rows.filter((r) => r.better === 'b').length > rows.length / 2 && <span className="badge ok" style={{ fontSize: 12, padding: '5px 10px' }}>Recommended: Brightwater</span>}
      </div>

      <div className="grid" style={{ gridTemplateColumns: '1.1fr 1fr', gap: 18 }}>
        <div className="card" style={{ padding: '6px 4px' }}>
          <table className="table" style={{ fontSize: 14 }}>
            <thead><tr><th /><th style={{ textAlign: 'right' }}>Corvane · current</th><th style={{ textAlign: 'right' }}>Brightwater · proposed</th></tr></thead>
            <tbody>
              {rows.map((r) => (
                <tr key={r.label}>
                  <td className="muted">{r.label}</td>
                  <td className="mono" style={{ textAlign: 'right', color: r.better === 'a' ? 'var(--ok)' : 'var(--bad)' }}>{r.a}</td>
                  <td className="mono" style={{ textAlign: 'right', color: r.better === 'b' ? 'var(--ok)' : 'var(--bad)', fontWeight: 600 }}>{r.b}</td>
                </tr>
              ))}
              {cmp.loading && <tr><td colSpan={3}><div className="skel" style={{ height: 180 }} /></td></tr>}
            </tbody>
          </table>
          <div className="dim" style={{ fontSize: 11, padding: '6px 10px' }}>Internal ERP + QMS history · financials from Meridian Risk via Open Sharing (simulated feed)</div>
        </div>
        <TrendCard />
      </div>

      <MoveOrders />
    </div>
  );
}

function TrendCard() {
  const { data } = useAnalyticsQuery('supplier_otd_trend', {});
  const quarters = [...new Set((data ?? []).map((r) => r.quarter))].sort();
  const W = 560;
  const H = 220;
  const pad = { l: 36, r: 26, t: 14, b: 28 };
  const x = (i: number) => pad.l + (i * (W - pad.l - pad.r)) / Math.max(1, quarters.length - 1);
  const y = (v: number) => pad.t + ((100 - v) * (H - pad.t - pad.b)) / 100;
  const line = (sid: string) =>
    quarters
      .map((q, i) => ({ i, r: data?.find((d) => d.quarter === q && d.supplier_id === sid) }))
      .filter((p) => p.r)
      .map((p) => `${x(p.i)},${y(Number(p.r?.otd_pct))}`)
      .join(' ');
  return (
    <div className="card" style={{ padding: '14px 16px' }}>
      <div className="row" style={{ justifyContent: 'space-between' }}>
        <span className="eyebrow">On-time delivery by quarter</span>
        <span className="row" style={{ gap: 12, fontSize: 11.5 }}>
          <span style={{ color: 'var(--ok)' }}>● Brightwater</span><span style={{ color: 'var(--bad)' }}>● Corvane</span>
        </span>
      </div>
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label="Quarterly on-time delivery" style={{ width: '100%', marginTop: 8 }}>
        {[0, 50, 100].map((v) => (
          <g key={v}>
            <line x1={pad.l} x2={W - pad.r} y1={y(v)} y2={y(v)} stroke="#222a33" />
            <text x={pad.l - 6} y={y(v) + 4} textAnchor="end" fontSize="10" fill="#66727f" fontFamily="IBM Plex Mono">{v}%</text>
          </g>
        ))}
        {quarters.map((q, i) => (
          <text key={q} x={x(i)} y={H - 8} textAnchor="middle" fontSize="10" fill="#66727f" fontFamily="IBM Plex Mono">{q.replace('20', "'")}</text>
        ))}
        <polyline points={line(BRIGHTWATER)} fill="none" stroke="#6fcf8a" strokeWidth="2.5" strokeLinejoin="round" strokeLinecap="round" />
        <polyline points={line(CORVANE)} fill="none" stroke="#f0837a" strokeWidth="2.5" strokeLinejoin="round" strokeLinecap="round" />
      </svg>
    </div>
  );
}

function MoveOrders() {
  const { data } = useAnalyticsQuery('corvane_open_orders', {});
  const { sourcing, setSourcing } = useDemo();
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const orders = data ?? [];
  const total = orders.reduce((s, o) => s + Number(o.value_musd), 0);
  const { f } = useFacts();

  const move = async () => {
    setBusy(true); setErr(null);
    try {
      const r = await fetch('/api/actions/move-orders', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          programId: PERSONA.program,
          orders: orders.map((o) => ({ poNumber: o.po_number, partNumber: o.part_number, quantity: Number(o.quantity) })),
          fromSupplier: 'Corvane Navigation (SUP-0117)', toSupplier: 'Brightwater Inertial (SUP-0042)', toPart: f?.donor_spn,
          rationale: f ? `Corvane on-time delivery ${f.corvane_otd_12m}% (12 mo), ${f.corvane_escapes_24m} quality escapes, Meridian stress class ${f.corvane_stress}. Brightwater ${f.brightwater_otd_12m}% on time, ${f.brightwater_escapes_24m} escape${f.brightwater_escapes_24m === 1 ? '' : 's'}, class ${f.brightwater_stress}; ${f.donor_spn} approved alternate on SCD ${f.scd_number} (${f.ecn_ref}).` : '',
          reviewer: 'Priya Natarajan', reviewBoard: 'Sourcing Review Board',
          reviewDue: f ? new Date(day(f.demo_today)!.getTime() + 3 * 86400000).toISOString().slice(0, 10) : undefined, requestedBy: PERSONA.email,
        }),
      });
      const j = (await r.json()) as SourcingRecord & { error?: string };
      if (!r.ok) throw new Error(j.error ?? 'Write failed');
      setSourcing(j);
    } catch (e) { setErr((e as Error).message); } finally { setBusy(false); }
  };

  return (
    <div className="card bar-accent" style={{ padding: '18px 22px' }}>
      <div className="row" style={{ justifyContent: 'space-between', alignItems: 'flex-start' }}>
        <div>
          <div className="eyebrow accent">Open IMU-T7 orders with Corvane</div>
          <div style={{ fontSize: 19, fontWeight: 650, marginTop: 6 }}>Move Lot 2 and Lot 3 to Brightwater {v(f?.donor_spn)}</div>
        </div>
        <div style={{ textAlign: 'right' }}>
          <div className="kpi-val">${total.toFixed(1)}M</div>
          <div className="muted" style={{ fontSize: 11 }}>{orders.length} orders</div>
        </div>
      </div>
      <table className="table" style={{ fontSize: 14, marginTop: 10 }}>
        <thead><tr><th>PO</th><th>Lot</th><th>Qty</th><th>Due</th><th>Supplier</th></tr></thead>
        <tbody>
          {orders.map((o) => (
            <tr key={o.po_number}>
              <td className="mono">{o.po_number}</td>
              <td>{/Lot \d/.exec(o.status)?.[0] ?? '—'}</td>
              <td className="mono">{o.quantity}</td>
              <td className="mono">{o.promise_date}</td>
              <td>{sourcing
                ? <span className="row" style={{ gap: 6 }}><s className="dim">Corvane</s> → <b>Brightwater</b> <span className="badge warn">Pending review</span></span>
                : 'Corvane'}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <div className="row" style={{ marginTop: 14, gap: 12 }}>
        {sourcing ? (
          <div className="receipt" style={{ padding: '10px 14px', flex: 1 }}>
            <div className="lb">● Written to Lakebase · {sourcing.request_id} · sent to {sourcing.reviewer} (Sourcing Review Board)</div>
          </div>
        ) : (
          <>
            <button className="btn primary" onClick={() => void move()} disabled={busy || orders.length === 0}>
              {busy ? 'Writing…' : `Move ${orders.length} orders to Brightwater →`}
            </button>
            <span className="muted" style={{ fontSize: 12.5 }}>Goes to a reviewer before the change reaches SAP.</span>
          </>
        )}
        {err && <span style={{ color: 'var(--bad)' }}>{err}</span>}
      </div>
    </div>
  );
}
