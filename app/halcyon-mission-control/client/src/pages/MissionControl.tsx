import { useAnalyticsQuery } from '@databricks/appkit-ui/react';
import { useState } from 'react';
import { AWARD_DATE, DEMO_TODAY, SAMPLE_QUESTIONS } from '../lib/demo';
import { useDemo, type Scenario } from '../lib/store';
import { GenieMark } from '../components/icons';

const DAY = 86400000;
const days = (a: Date, b: Date) => Math.round((b.getTime() - a.getTime()) / DAY);
const DUE = new Date('2027-01-29T12:00:00');
const START = new Date('2026-12-01T12:00:00');
const END = new Date('2027-03-01T12:00:00');
const PROJ: Record<Scenario, Date> = { baseline: new Date('2027-01-06T12:00:00'), delayed: new Date('2027-02-17T12:00:00'), recovered: new Date('2026-12-28T12:00:00') };
const pct = (d: Date) => ((d.getTime() - START.getTime()) / (END.getTime() - START.getTime())) * 100;

const BRIEF: Record<Scenario, { eyebrow: string; cls: string; title: string; lede: string }> = {
  baseline: {
    eyebrow: 'On track', cls: 'ok',
    title: 'Lot 1 is on track 23 days ahead of the GPI production downselect',
    lede: 'Six All-Up Rounds are due for flight qualification on 29 January. Production readiness is an evaluated factor in the MDA source selection, and 63% of our long-lead parts come from a single source.',
  },
  delayed: {
    eyebrow: 'At risk · supplier delay', cls: 'bad',
    title: 'Corvane IMU slip puts Lot 1 and the GPI award at risk',
    lede: 'The IMU-T7 is single-source with a 40-week lead time. A 6-week slip pushes Lot 1 19 days past the milestone, and expediting recovers only 4 days.',
  },
  recovered: {
    eyebrow: 'Recovered · cross-program inventory', cls: 'ok',
    title: 'Lot 1 back on track using 8 approved-alternate IMUs from TALON-SR',
    lede: 'An inter-program transfer recovers the schedule with 32 days of margin. A preferred-source change for Lot 2 onward is with the Sourcing Review Board.',
  },
};

export function MissionControl() {
  const { scenario, openGenie } = useDemo();
  const b = BRIEF[scenario];
  return (
    <div className="grid" style={{ gap: 18 }}>
      <section className="mc-brief">
        <div>
          <div className="row" style={{ gap: 8 }}>
            <span className="eyebrow accent">✦ AI program brief</span>
            <span className="mono dim" style={{ fontSize: 10.5 }}>generated from governed data · 7 source systems · {DEMO_TODAY.toDateString().slice(4)}</span>
          </div>
          <h1 className="mc-title">{b.title}</h1>
          <p className="mc-lede">{b.lede}</p>
          <div className="countdown">
            <Count n={days(DEMO_TODAY, AWARD_DATE)} label="days to GPI source selection" />
            <Count n={days(DEMO_TODAY, DUE)} label="days to Lot 1 milestone" />
            <Count n={6} label="All-Up Rounds in Lot 1" />
          </div>
        </div>
        <Tracker scenario={scenario} />
      </section>

      <section className="grid" style={{ gridTemplateColumns: '1.35fr 1fr', gap: 18 }}>
        <Inbox onInvestigate={() => openGenie(SAMPLE_QUESTIONS.impact)} />
        <ThreadCard />
      </section>

      <Foundation />
    </div>
  );
}

function Count({ n, label }: { n: number; label: string }) {
  return <div><div className="kpi-val">{n}</div><div className="unit">{label}</div></div>;
}

function Tracker({ scenario }: { scenario: Scenario }) {
  const proj = PROJ[scenario];
  const late = days(DUE, proj);
  const color = late > 0 ? 'var(--bad)' : 'var(--ok)';
  return (
    <div className={`card tracker ${late > 0 ? 'bar-bad' : 'bar-ok'}`}>
      <div className="row" style={{ justifyContent: 'space-between' }}>
        <div>
          <div className="eyebrow">Milestone · MS-VGP-L1</div>
          <div style={{ fontSize: 15, fontWeight: 650, marginTop: 4 }}>Lot 1 Production Readiness</div>
          <div className="muted" style={{ fontSize: 11.5 }}>6 AURs delivered for flight qualification · Factor 2 (evaluated)</div>
        </div>
        <span className={`badge ${late > 0 ? 'bad' : 'ok'}`}>{late > 0 ? `${late} days late` : `${-late} days margin`}</span>
      </div>
      <div className="track">
        <div className="line" />
        <div className="fill" style={{ width: `${pct(proj)}%`, background: color }} />
        <div className="due" style={{ left: `${pct(DUE)}%` }}><span>Due 29 Jan</span></div>
        <div className="pin" style={{ left: `${pct(proj)}%`, background: color }} />
      </div>
      <div className="row" style={{ justifyContent: 'space-between', fontSize: 10.5 }}>
        <span className="mono dim">Dec 1</span>
        <span className="mono" style={{ color }}>Projected completion {proj.toDateString().slice(4, 10)}</span>
        <span className="mono dim">Mar 1</span>
      </div>
      <div className="grid" style={{ gridTemplateColumns: 'repeat(4, 1fr)', gap: 6, marginTop: 14 }}>
        {[['IMU receipt', scenario === 'delayed' ? '25 Jan' : scenario === 'recovered' ? '5 Dec' : '14 Dec'], ['Guidance section', '9 days'], ['AUR integration', '9 days'], ['Acceptance / DD250', '2 days']].map(([k, v], i) => (
          <div key={k} className="extract" style={{ display: 'block', marginTop: 0 }}>
            <div className="f" style={i === 0 && scenario === 'delayed' ? { borderColor: 'rgba(240,131,122,.5)' } : undefined}>
              <div className="k">{k}</div><div className="v" style={i === 0 && scenario === 'delayed' ? { color: 'var(--bad)' } : undefined}>{v}</div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

function Inbox({ onInvestigate }: { onInvestigate: () => void }) {
  const { data, loading } = useAnalyticsQuery('inbox', {});
  const [open, setOpen] = useState(false);
  const hero = data?.find((e) => e.priority === 'Critical');
  const rest = data?.filter((e) => e !== hero) ?? [];
  return (
    <div className="card">
      <div className="cardhd">
        <span className="eyebrow">Supplier inbox · SAP Ariba + email</span>
        <span className="badge accent">ai_extract · structured on arrival</span>
      </div>
      {loading && <div style={{ padding: 16 }}><div className="skel" style={{ height: 120 }} /></div>}
      {hero && (
        <div className="inbox-item critical" onClick={() => setOpen((o) => !o)}>
          <div className="row" style={{ justifyContent: 'space-between' }}>
            <span className="eyebrow bad">Critical · supplier delay notice</span>
            <span className="mono dim" style={{ fontSize: 10.5 }}>{hero.received_at.slice(0, 16)}</span>
          </div>
          <div style={{ fontSize: 15, fontWeight: 650, marginTop: 6 }}>{hero.subject}</div>
          <div className="muted" style={{ fontSize: 12, marginTop: 2 }}>{hero.from_name} · Corvane Navigation · {hero.from_address}</div>
          <div style={{ fontSize: 12.5, color: 'var(--fg-2)', marginTop: 8, lineHeight: 1.55, whiteSpace: 'pre-wrap' }}>
            {open ? hero.body : hero.body.split('\n\n').slice(1, 2).join('') }
          </div>
          <div className="extract">
            <div className="f"><div className="k">Part</div><div className="v">VGP-IMU-T7</div></div>
            <div className="f"><div className="k">PO</div><div className="v">{hero.x_po_number}</div></div>
            <div className="f"><div className="k">Ship date</div><div className="v" style={{ color: 'var(--bad)' }}>{hero.x_original_date.slice(5)} → {hero.x_revised_date.slice(5)}</div></div>
            <div className="f"><div className="k">Expedite</div><div className="v">No · ≤4 days</div></div>
          </div>
          <div className="row" style={{ marginTop: 14, justifyContent: 'space-between' }}>
            <button className="genie-btn" onClick={(e) => { e.stopPropagation(); onInvestigate(); }}><GenieMark size={15} /> Investigate with Genie →</button>
            <span className="dim" style={{ fontSize: 11 }}>root cause: {hero.x_root_cause}</span>
          </div>
        </div>
      )}
      {rest.map((e) => (
        <div key={e.email_id} className="inbox-item" style={{ padding: '10px 16px' }}>
          <div className="row" style={{ justifyContent: 'space-between' }}>
            <span style={{ fontSize: 12.5, color: 'var(--fg-2)' }}>{e.subject}</span>
            <span className="badge">{e.category}</span>
          </div>
        </div>
      ))}
    </div>
  );
}

function ThreadCard() {
  const { data } = useAnalyticsQuery('source_systems', {});
  return (
    <div className="card">
      <div className="cardhd">
        <span className="eyebrow">Unified digital thread</span>
        <span className="badge accent">Governed by Unity Catalog</span>
      </div>
      <div className="thread" style={{ gridTemplateColumns: '1fr 1fr', padding: 14 }}>
        {(data ?? []).map((s) => (
          <div key={s.system} className="sys">
            <span className="pulse" />
            <div className="nm">{s.system}</div>
            <div className="pd">{s.product}</div>
            <div className="muted" style={{ fontSize: 11 }}>{s.domain}</div>
            <div className="cad" style={{ marginTop: 4 }}>{s.cadence}</div>
          </div>
        ))}
        {!data && [0, 1, 2, 3, 4, 5].map((i) => <div key={i} className="skel" style={{ height: 78 }} />)}
      </div>
    </div>
  );
}

function Foundation() {
  const { data } = useAnalyticsQuery('kpis', {});
  const k = data?.[0];
  const items: [string, string][] = k ? [
    [String(k.active_suppliers), 'Active suppliers'], [`${k.single_source_long_lead_pct}%`, 'Long-lead parts single-source'],
    [String(k.programs), 'Programs'], [Number(k.parts).toLocaleString(), 'Configured parts'],
    [Number(k.po_lines).toLocaleString(), 'PO lines (24 mo)'], [Number(k.open_po_lines).toLocaleString(), 'Open PO lines'],
  ] : [];
  return (
    <div className="card foundation">
      <div>
        <div className="eyebrow warn">One governed data foundation</div>
        <div className="muted" style={{ fontSize: 11.5, marginTop: 3 }}>Halcyon Defense Systems · rahul_rokkam.halcyon_scm</div>
      </div>
      {items.map(([v, l]) => <div key={l}><div className="kpi-val">{v}</div><div className="muted" style={{ fontSize: 11 }}>{l}</div></div>)}
      {!k && <div className="skel" style={{ height: 40, flex: 1 }} />}
    </div>
  );
}
