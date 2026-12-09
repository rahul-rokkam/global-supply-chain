import { useAnalyticsQuery } from '@databricks/appkit-ui/react';
import { useState } from 'react';
import { NoticeViewer } from '../components/Drawers';
import { SAMPLE_QUESTIONS } from '../lib/demo';
import { day, dm, PENDING, useFacts, v, type Facts } from '../lib/facts';
import { useDemo, type Scenario } from '../lib/store';
import { GenieMark } from '../components/icons';

const DAY = 86400000;
const days = (a: Date, b: Date) => Math.round((b.getTime() - a.getTime()) / DAY);

/** Projected Lot 1 completion for each UI scenario, from milestone_impact (B04 engine). */
function projected(f: Facts, s: Scenario) {
  return day(s === 'baseline' ? f.baseline_completion : s === 'delayed' ? f.revised_completion : f.transfer_completion);
}

function brief(f: Facts | null, s: Scenario): { title: string; lede: string } {
  if (s === 'delayed') return { title: 'A late IMU puts Lot 1 at risk', lede: `Corvane slipped ${v(f?.delay_weeks)} weeks. Lot 1 now misses by ${v(f?.revised_days_late)} days.` };
  if (s === 'recovered') return { title: 'Lot 1 is back on track', lede: `${v(f?.donor_qty)} approved-alternate IMUs transferred from ${v(f?.donor_program)}.` };
  return { title: 'Lot 1 is on track for source selection', lede: `Six interceptors due for flight qualification on ${f ? day(f.lot1_due)?.toLocaleDateString('en-GB', { day: 'numeric', month: 'long' }) : PENDING}.` };
}

export function MissionControl() {
  const { scenario, openGenie } = useDemo();
  const { f } = useFacts();
  const b = brief(f, scenario);
  return (
    <div className="grid" style={{ gap: 22, maxWidth: 1320 }}>
      <section className="mc-brief" style={{ alignItems: 'stretch' }}>
        <div>
          <span className="eyebrow accent">✦ Program brief</span>
          <h1 className="mc-title" style={{ fontSize: 40 }}>{b.title}</h1>
          <p className="mc-lede" style={{ fontSize: 16 }}>{b.lede}</p>
          <div className="countdown" style={{ marginTop: 26 }}>
            <Count n={f?.days_to_award} label="days to source selection" />
            <Count n={f?.days_to_lot1} label="days to Lot 1 milestone" />
          </div>
        </div>
        <Tracker scenario={scenario} />
      </section>

      <Inbox hidden={scenario !== 'baseline'} onInvestigate={() => openGenie(SAMPLE_QUESTIONS.impact)} />

      <ThreadStrip />
    </div>
  );
}

function Count({ n, label }: { n: number | undefined; label: string }) {
  return <div><div className="kpi-val" style={{ fontSize: 34 }}>{v(n)}</div><div className="unit" style={{ fontSize: 12 }}>{label}</div></div>;
}

function Tracker({ scenario }: { scenario: Scenario }) {
  const { f } = useFacts();
  if (!f) return <div className="card tracker" style={{ padding: 24 }}><div className="skel" style={{ height: 140 }} /></div>;
  const due = day(f.lot1_due)!;
  const proj = projected(f, scenario)!;
  const today = day(f.demo_today)!;
  // Timeline window: 2 days before demo_today to 88 days after (dates roll with demo_today).
  const start = new Date(today.getTime() - 2 * DAY);
  const end = new Date(today.getTime() + 88 * DAY);
  const pct = (d: Date) => ((d.getTime() - start.getTime()) / (end.getTime() - start.getTime())) * 100;
  const late = days(due, proj);
  const color = late > 0 ? 'var(--bad)' : 'var(--ok)';
  return (
    <div className={`card tracker ${late > 0 ? 'bar-bad' : 'bar-ok'}`} style={{ display: 'flex', flexDirection: 'column', justifyContent: 'center', padding: 24 }}>
      <div className="row" style={{ justifyContent: 'space-between' }}>
        <div className="eyebrow">Lot 1 milestone</div>
        <span className={`badge ${late > 0 ? 'bad' : 'ok'}`}>{late > 0 ? 'At risk' : 'On track'}</span>
      </div>
      <div className="hero-val" style={{ color, marginTop: 14, fontSize: 56 }}>
        {late > 0 ? `+${late}` : -late}<span style={{ fontSize: 20, marginLeft: 8 }}>{late > 0 ? 'days late' : 'days margin'}</span>
      </div>
      <div className="track" style={{ marginTop: 26 }}>
        <div className="line" />
        <div className="fill" style={{ width: `${pct(proj)}%`, background: color }} />
        <div className="due" style={{ left: `${pct(due)}%` }}><span>Due {dm(f.lot1_due)}</span></div>
        <div className="pin" style={{ left: `${pct(proj)}%`, background: color }} />
      </div>
    </div>
  );
}

function Inbox({ onInvestigate, hidden }: { onInvestigate: () => void; hidden: boolean }) {
  const { data, loading } = useAnalyticsQuery('inbox', {});
  const { f } = useFacts();
  const hero = data?.find((e) => e.priority === 'Critical');
  const [pdfOpen, setPdfOpen] = useState(false);
  if (hidden) return null;
  return (
    <div className="card bar-bad" style={{ padding: '20px 24px' }}>
      {loading && <div className="skel" style={{ height: 90 }} />}
      {hero && (
        <div className="row" style={{ justifyContent: 'space-between', gap: 24 }}>
          <div>
            <div className="eyebrow bad">New supplier email · Corvane Navigation</div>
            <div style={{ fontSize: 19, fontWeight: 650, marginTop: 8 }}>IMU-T7 ship date moves {v(f?.delay_weeks)} weeks</div>
            <div className="row" style={{ gap: 18, marginTop: 10, fontSize: 13 }}>
              <span className="muted">Ship date <b className="mono" style={{ color: 'var(--bad)' }}>{dm(hero.x_original_date)} → {dm(hero.x_revised_date)}</b></span>
              <span className="muted">Expedite <b style={{ color: 'var(--fg)' }}>{f?.expedite_recovery_days ? `max ${f.expedite_recovery_days} days` : 'not possible'}</b></span>
              <span className="muted">Source <b style={{ color: 'var(--fg)' }}>{f ? (f.single_source ? 'single' : 'multiple') : PENDING}</b></span>
            </div>
          </div>
          <div className="row" style={{ gap: 10 }}>
            <button className="btn" style={{ fontSize: 14, padding: '11px 16px' }} onClick={() => setPdfOpen(true)}>📄 Open PDF</button>
            <button className="genie-btn" style={{ fontSize: 14, padding: '11px 16px' }} onClick={onInvestigate}><GenieMark size={16} /> Investigate with Genie →</button>
          </div>
        </div>
      )}
      {pdfOpen && <NoticeViewer onClose={() => setPdfOpen(false)} />}
    </div>
  );
}

function ThreadStrip() {
  const { data } = useAnalyticsQuery('source_systems', {});
  return (
    <div className="row" style={{ gap: 8, flexWrap: 'wrap' }}>
      <span className="eyebrow" style={{ marginRight: 6 }}>One digital thread · Unity Catalog</span>
      {(data ?? []).map((s) => (
        <span key={s.system} className="badge" style={{ textTransform: 'none', fontSize: 11.5, padding: '4px 9px', color: 'var(--fg-2)' }}>
          <span style={{ width: 6, height: 6, borderRadius: 3, background: 'var(--ok)', display: 'inline-block' }} />{s.product}
        </span>
      ))}
    </div>
  );
}
