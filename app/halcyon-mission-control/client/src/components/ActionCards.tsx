import { useAnalyticsQuery } from '@databricks/appkit-ui/react';
import { useNavigate } from 'react-router';
import type { GenieTable } from '../lib/genie';
import { isMasked } from '../lib/governance';
import { useDemo } from '../lib/store';
import { DocIcon, Lock } from './icons';

const SIGNALS = ['NSN', 'Drawing', 'Specs', 'Qualification', 'Engineering approval'];

/** The IMU-T7 → NU-30B match: evidence chips, one governed stock line, two actions. */
export function MatchCard() {
  const { setDocOpen, setDrawer, transfer, closeGenie } = useDemo();
  const nav = useNavigate();
  const inv = useAnalyticsQuery('donor_inventory', {});
  const d = inv.data?.[0];
  const masked = d ? isMasked('unit_cost_usd', d.program_id) : true;
  return (
    <div className="grid" style={{ gap: 14 }}>
      <div className="row" style={{ justifyContent: 'space-between', alignItems: 'flex-start' }}>
        <div>
          <div className="eyebrow accent">97% match · approved alternate</div>
          <div style={{ fontSize: 17, fontWeight: 650, marginTop: 4 }}>NU-30B · TALON-SR</div>
          <div className="muted" style={{ fontSize: 12.5, marginTop: 2 }}>In stock in Tucson · not needed until Aug 2027</div>
        </div>
        <div className="hero-val" style={{ fontSize: 40, color: 'var(--ok)' }}>8</div>
      </div>
      <div className="row" style={{ gap: 6, flexWrap: 'wrap' }}>
        {SIGNALS.map((s) => <span key={s} className="badge ok">✓ {s}</span>)}
      </div>
      <div className="row" style={{ gap: 8, fontSize: 12.5 }}>
        <span className="muted">Unit cost</span>{masked ? <span className="masked"><Lock /> masked</span> : d?.unit_cost_usd}
        <span className="muted" style={{ marginLeft: 10 }}>Need date</span>{masked ? <span className="masked"><Lock /> masked</span> : d?.need_date}
      </div>
      <div className="row">
        <button className="btn" onClick={() => setDocOpen(true)}><DocIcon /> Datasheet</button>
        <button className="btn primary" onClick={() => { setDrawer('transfer'); closeGenie(); void nav('/actions'); }} disabled={!!transfer}>
          {transfer ? `✓ ${transfer.transfer_id} created` : 'Propose transfer PO →'}
        </button>
      </div>
    </div>
  );
}

function col(t: GenieTable, re: RegExp) {
  return t.columns.findIndex((c) => re.test(c));
}

/** Four-metric supplier scorecard built from Genie's result columns. */
export function CompareCard({ table }: { table: GenieTable }) {
  const { setDrawer, sourcing, closeGenie } = useDemo();
  const nav = useNavigate();
  const ni = col(table, /supplier_name|^supplier$/);
  const metrics: { label: string; re: RegExp; fmt: (v: number) => string; better: 'hi' | 'lo'; max?: number }[] = [
    { label: 'On-time, last 12 mo', re: /otd.*12|12.*otd|on_time.*12/, fmt: (v) => `${v.toFixed(0)}%`, better: 'hi', max: 100 },
    { label: 'Quality escapes', re: /escape/, fmt: (v) => v.toFixed(0), better: 'lo' },
    { label: 'HDS programs', re: /program/, fmt: (v) => v.toFixed(0), better: 'hi' },
    { label: 'Financial stress (1–5)', re: /stress/, fmt: (v) => v.toFixed(0), better: 'lo', max: 5 },
  ];
  const rows = table.rows.slice(0, 2);
  return (
    <div className="grid" style={{ gap: 14 }}>
      <div style={{ display: 'grid', gridTemplateColumns: '1fr repeat(2, 120px)', gap: '10px 14px', alignItems: 'center' }}>
        <span />
        {rows.map((r, k) => <span key={k} className="eyebrow" style={{ textAlign: 'right' }}>{(r[ni] ?? '').split(' ')[0]}</span>)}
        {metrics.map((m) => {
          const i = col(table, m.re);
          if (i < 0) return null;
          const vals = rows.map((r) => Number(r[i]));
          const best = m.better === 'hi' ? Math.max(...vals) : Math.min(...vals);
          return [
            <span key={m.label} className="muted" style={{ fontSize: 13 }}>{m.label}</span>,
            ...rows.map((_, k) => (
              <span key={`${m.label}-${k}`} className="kpi-val" style={{ textAlign: 'right', fontSize: 22, color: vals[k] === best ? 'var(--ok)' : 'var(--bad)' }}>
                {Number.isFinite(vals[k]) ? m.fmt(vals[k]) : '—'}
              </span>
            )),
          ];
        })}
      </div>
      <div className="row">
        <button className="btn primary" onClick={() => { setDrawer('sourcing'); closeGenie(); void nav('/actions'); }} disabled={!!sourcing}>
          {sourcing ? `✓ ${sourcing.request_id} sent for review` : 'Propose supplier switch →'}
        </button>
        <span className="dim" style={{ fontSize: 11 }}>Meridian data via Open Sharing</span>
      </div>
    </div>
  );
}
