import { useAnalyticsQuery } from '@databricks/appkit-ui/react';
import { useNavigate } from 'react-router';
import type { GenieTable } from '../lib/genie';
import { isMasked, usePolicies, yes } from '../lib/governance';
import { useFacts, v } from '../lib/facts';
import { useDemo } from '../lib/store';
import { DocIcon, Lock } from './icons';

// Chip label per B06 evidence signal (part_equivalence_evidence.signal).
const SIGNALS: [string, string][] = [['NSN cross-reference', 'NSN'], ['Source control drawing', 'Drawing'], ['Datasheet specs (12 attributes)', 'Specs'],
  ['Qualification record', 'Qualification'], ['Engineering approval', 'Engineering approval']];

/** The IMU-T7 → NU-30B match: evidence chips, one governed stock line, two actions. */
export function MatchCard() {
  const { setDocOpen, setDrawer, transfer, closeGenie } = useDemo();
  const nav = useNavigate();
  const inv = useAnalyticsQuery('donor_inventory', {});
  const ev = useAnalyticsQuery('equivalence_evidence', {});
  const { f } = useFacts();
  const { maskedColumns } = usePolicies();
  const d = inv.data?.[0];
  const matched = new Map((ev.data ?? []).map((r) => [r.signal, yes(r.matched)]));
  const cell = (c: 'unit_cost_usd' | 'need_date') => (!d || isMasked(c, d[c], maskedColumns) ? <span className="masked"><Lock /> masked</span> : d[c]);
  return (
    <div className="grid" style={{ gap: 14 }}>
      <div className="row" style={{ justifyContent: 'space-between', alignItems: 'flex-start' }}>
        <div>
          <div className="eyebrow accent">{v(f?.match_pct)}% match · {f && !f.donor_proposed ? 'not proposed' : 'approved alternate'}</div>
          <div style={{ fontSize: 17, fontWeight: 650, marginTop: 4 }}>{v(f?.donor_spn)} · {v(f?.donor_program)}</div>
          <div className="muted" style={{ fontSize: 12.5, marginTop: 2 }}>In stock in {v(f?.donor_site?.split(',')[0])} · not needed for at least 120 days</div>
        </div>
        <div className="hero-val" style={{ fontSize: 40, color: 'var(--ok)' }}>{v(f?.donor_qty)}</div>
      </div>
      <div className="row" style={{ gap: 6, flexWrap: 'wrap' }}>
        {SIGNALS.map(([sig, label]) => (matched.get(sig) === false
          ? <span key={sig} className="badge bad">✕ {label}</span>
          : <span key={sig} className="badge ok">✓ {label}</span>))}
      </div>
      <div className="row" style={{ gap: 8, fontSize: 12.5 }}>
        <span className="muted">Unit cost</span>{cell('unit_cost_usd')}
        <span className="muted" style={{ marginLeft: 10 }}>Need date</span>{cell('need_date')}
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
  const { sourcing, closeGenie } = useDemo();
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
        <button className="btn primary" onClick={() => { closeGenie(); void nav('/suppliers'); }}>
          {sourcing ? `✓ ${sourcing.request_id} sent for review` : 'Open supplier analysis →'}
        </button>
        <span className="dim" style={{ fontSize: 11 }}>Meridian data via Open Sharing (simulated feed)</span>
      </div>
    </div>
  );
}
