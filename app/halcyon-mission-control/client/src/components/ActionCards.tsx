import { useAnalyticsQuery } from '@databricks/appkit-ui/react';
import type { GenieTable } from '../lib/genie';
import { isMasked, POLICIES, yes } from '../lib/governance';
import { useDemo } from '../lib/store';
import { DocIcon, Lock } from './icons';

/** Evidence trail + governed donor record + actions for the IMU-T7 → NU-30B match. */
export function MatchCard() {
  const { setDocOpen, setDrawer, transfer } = useDemo();
  const ev = useAnalyticsQuery('equivalence_evidence', {});
  const inv = useAnalyticsQuery('donor_inventory', {});
  const d = inv.data?.[0];
  return (
    <div className="grid" style={{ gap: 12 }}>
      <div className="row" style={{ justifyContent: 'space-between' }}>
        <div>
          <div className="eyebrow accent">Match · 97% form-fit-function</div>
          <div style={{ fontSize: 15, fontWeight: 650, marginTop: 4 }}>TALON-SR · NAV UNIT, FOG, 3-AXIS <span className="mono muted">(Brightwater NU-30B)</span></div>
        </div>
        <span className="badge ok">Approved alternate · ECN-24-0319</span>
      </div>
      <div className="grid" style={{ gridTemplateColumns: '1fr 1fr', gap: 6 }}>
        {(ev.data ?? []).map((e) => (
          <div key={e.signal} className="subq" style={{ marginTop: 0 }}>
            <span style={{ color: yes(e.matched) ? 'var(--ok)' : 'var(--bad)' }}>{yes(e.matched) ? '✓' : '✗'}</span>
            <span className="t" style={{ fontSize: 11.5 }}><b style={{ color: 'var(--fg)' }}>{e.signal}</b><br /><span className="muted">{e.detail}</span></span>
          </div>
        ))}
        {ev.loading && [0, 1, 2, 3].map((i) => <div key={i} className="skel" style={{ height: 44 }} />)}
      </div>
      <div className="card" style={{ background: 'var(--inset)' }}>
        <div className="cardhd" style={{ padding: '9px 12px' }}>
          <span className="eyebrow">Donor stock record · {d?.program_id ?? 'TALON-SR'} · {d?.site ?? ''}</span>
          <span className="badge warn"><Lock /> Program boundary policy</span>
        </div>
        <table className="table">
          <tbody>
            <tr><td className="muted">On hand / allocated</td><td className="mono">{d ? `${d.qty_on_hand} / ${d.qty_allocated}` : '…'}</td>
              <td className="muted">Transferable</td><td>{yes(d?.transferable) ? <span className="badge ok">Yes · not needed within 120 days</span> : '…'}</td></tr>
            <tr><td className="muted">Unit cost</td><td>{d && isMasked('unit_cost_usd', d.program_id) ? <Masked /> : d?.unit_cost_usd}</td>
              <td className="muted">Allocated work order</td><td>{d && isMasked('allocated_wo', d.program_id) ? <Masked /> : d?.allocated_wo}</td></tr>
            <tr><td className="muted">Need date</td><td>{d && isMasked('need_date', d.program_id) ? <Masked /> : d?.need_date}</td>
              <td className="muted">Owning PM (approver)</td><td>{d?.program_manager ?? '…'}</td></tr>
          </tbody>
        </table>
        <div style={{ padding: '8px 12px', fontSize: 11, color: 'var(--muted)', borderTop: '1px solid var(--card-bd)' }}>
          {POLICIES[1].rule} The TALON-SR PM sees full detail and must approve the transfer.
        </div>
      </div>
      <div className="row">
        <button className="btn" onClick={() => setDocOpen(true)}><DocIcon /> View datasheet (PDF)</button>
        <button className="btn primary" onClick={() => setDrawer('transfer')} disabled={!!transfer}>
          {transfer ? `✓ ${transfer.transfer_id} created` : 'Create internal transfer PO →'}
        </button>
      </div>
    </div>
  );
}

function Masked() {
  return <span className="masked" title="Column mask: cross-program commercials (UC ABAC)"><Lock /> masked</span>;
}

function col(t: GenieTable, re: RegExp) {
  return t.columns.findIndex((c) => re.test(c));
}

/** Side-by-side supplier scorecard built from Genie's result columns. */
export function CompareCard({ table }: { table: GenieTable }) {
  const { setDrawer, sourcing, transfer } = useDemo();
  const ni = col(table, /supplier_name|^supplier$/);
  const metrics: { label: string; re: RegExp; fmt: (v: number) => string; better: 'hi' | 'lo'; max?: number }[] = [
    { label: 'On-time delivery, 24 mo', re: /otd.*24|24.*otd|on_time.*24/, fmt: (v) => `${v.toFixed(1)}%`, better: 'hi', max: 100 },
    { label: 'On-time delivery, 12 mo', re: /otd.*12|12.*otd|on_time.*12/, fmt: (v) => `${v.toFixed(1)}%`, better: 'hi', max: 100 },
    { label: 'Quality escapes, 24 mo', re: /escape/, fmt: (v) => v.toFixed(0), better: 'lo' },
    { label: 'Employees', re: /employee/, fmt: (v) => v.toLocaleString(), better: 'hi' },
    { label: 'HDS programs supported', re: /program/, fmt: (v) => v.toFixed(0), better: 'hi' },
    { label: 'Financial stress class (1 = low)', re: /stress/, fmt: (v) => v.toFixed(0), better: 'lo', max: 5 },
  ];
  const rows = table.rows.slice(0, 2);
  return (
    <div className="grid" style={{ gap: 10 }}>
      <div className="row" style={{ justifyContent: 'space-between' }}>
        <span className="eyebrow">Supplier scorecard · internal history + Meridian Risk (Open Sharing)</span>
      </div>
      {metrics.map((m) => {
        const i = col(table, m.re);
        if (i < 0) return null;
        const vals = rows.map((r) => Number(r[i]));
        const max = m.max ?? Math.max(...vals, 1);
        const best = m.better === 'hi' ? Math.max(...vals) : Math.min(...vals);
        return (
          <div key={m.label} style={{ display: 'grid', gridTemplateColumns: '170px 1fr', gap: 10, alignItems: 'center' }}>
            <div className="muted" style={{ fontSize: 11.5 }}>{m.label}</div>
            <div className="grid" style={{ gap: 4 }}>
              {rows.map((r, k) => (
                <div key={k} style={{ display: 'grid', gridTemplateColumns: '130px 1fr 70px', gap: 8, alignItems: 'center', fontSize: 11.5 }}>
                  <span style={{ color: 'var(--fg-2)' }}>{r[ni]}</span>
                  <div style={{ height: 8, background: 'var(--track)', borderRadius: 4 }}>
                    <div style={{ width: `${Math.max(3, (vals[k] / max) * 100)}%`, height: '100%', borderRadius: 4, background: vals[k] === best ? 'var(--ok)' : 'var(--bad)', transition: 'width .6s' }} />
                  </div>
                  <span className="mono" style={{ textAlign: 'right' }}>{Number.isFinite(vals[k]) ? m.fmt(vals[k]) : '—'}</span>
                </div>
              ))}
            </div>
          </div>
        );
      })}
      <div className="row" style={{ marginTop: 4 }}>
        <button className="btn primary" onClick={() => setDrawer('sourcing')} disabled={!!sourcing}>
          {sourcing ? `✓ ${sourcing.request_id} sent for review` : 'Request preferred-source switch →'}
        </button>
        {!transfer && <span className="dim" style={{ fontSize: 11 }}>Tip: the transfer covers Lot 1; this fixes Lot 2 onward.</span>}
      </div>
    </div>
  );
}
