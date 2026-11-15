import { useEffect, useMemo, useRef, useState, type ReactNode } from 'react';
import { useNavigate } from 'react-router';
import { detectIntent, SCRIPTS, type Intent } from '../lib/demo';
import { askGenie, loadRecording, replayEnabled, saveRecording, type GenieResult, type GenieTable } from '../lib/genie';
import { isMasked, PERSONA } from '../lib/governance';
import { useDemo } from '../lib/store';
import { OntologyGraph } from './OntologyGraph';
import { MatchCard, CompareCard } from './ActionCards';
import { GenieMark, Lock } from './icons';

interface Run { id: number; question: string; intent: Intent }

export function GeniePanel() {
  const { genieOpen, closeGenie, draft, setDraft } = useDemo();
  const [runs, setRuns] = useState<Run[]>([]);
  const [busy, setBusy] = useState(false);
  const conv = useRef<string | undefined>(undefined);
  const bodyRef = useRef<HTMLDivElement>(null);


  const submit = () => {
    const q = draft.trim();
    if (!q || busy) return;
    setRuns((r) => [...r, { id: Date.now(), question: q, intent: detectIntent(q) }]);
    setDraft('');
    setBusy(true);
  };

  const newInvestigation = () => { setRuns([]); conv.current = undefined; setBusy(false); };

  if (!genieOpen) return null;
  return (
    <>
      <div className="gp-scrim" onClick={closeGenie} />
      <aside className="gp" aria-label="Genie supply chain agent">
        <div className="gp-hd">
          <div className="gp-mark"><GenieMark /></div>
          <div style={{ flex: 1 }}>
            <div className="gp-title">Genie <span className="badge bad">Supply chain</span></div>
            <div className="gp-sub">VANGUARD-GPI Supply Chain agent · governed by Unity Catalog · via Unity AI Gateway</div>
          </div>
          <button className="btn ghost" onClick={newInvestigation}>↻ New investigation</button>
          <button className="btn ghost" onClick={closeGenie} aria-label="Close">✕</button>
        </div>
        <div className="gov-bar">
          <span className="badge accent">Unity Catalog</span> runs as <b className="mono" style={{ color: 'var(--fg-2)' }}>{PERSONA.email}</b>
          <span className="dim">·</span>
          <span className="badge">Row filter · program_boundary</span>
          <span className="badge">Column mask · cross-program commercials</span>
          <span className="badge accent">AI Gateway · guardrails · audit</span>
        </div>
        <div className="gp-body" ref={bodyRef}>
          {runs.length === 0 && (
            <div className="muted" style={{ textAlign: 'center', marginTop: 60 }}>
              Ask about suppliers, parts, inventory across programs, or the Lot 1 schedule.
            </div>
          )}
          {runs.map((r, i) => (
            <RunView key={r.id} run={r} conv={conv} scrollRef={bodyRef}
              onDone={() => i === runs.length - 1 && setBusy(false)} />
          ))}
        </div>
        <div className="gp-in">
          <textarea value={busy ? '' : draft} placeholder={busy ? 'Genie is investigating…' : 'Ask Genie…'} disabled={busy}
            onChange={(e) => setDraft(e.target.value)}
            onKeyDown={(e) => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); submit(); } }} autoFocus />
          {busy ? <button className="btn" onClick={() => setBusy(false)}>Stop</button>
            : <button className="btn primary" onClick={submit} disabled={!draft.trim()}>Ask</button>}
        </div>
      </aside>
    </>
  );
}

// ---------------------------------------------------------------------------------------------
const T_INTERPRET = 1400;
const T_NODE = 420;
const T_RESOLVE = 1800;
const T_SUBQ = 950;
const T_SYNTH = 1300;

function RunView({ run, conv, scrollRef, onDone }: { run: Run; conv: React.MutableRefObject<string | undefined>; scrollRef: React.RefObject<HTMLDivElement | null>; onDone: () => void }) {
  const script = SCRIPTS[run.intent];
  const [t0] = useState(() => performance.now());
  const [now, setNow] = useState(0);
  const [result, setResult] = useState<GenieResult | null>(null);
  const [resultAt, setResultAt] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [status, setStatus] = useState('Submitted');
  const [expanded, setExpanded] = useState(false);
  const doneRef = useRef(false);

  // ask Genie (or replay a rehearsal recording)
  useEffect(() => {
    const ctl = new AbortController();
    const rec = loadRecording(run.intent);
    const finish = (r: GenieResult) => { setResult(r); setResultAt(performance.now() - t0); };
    if (replayEnabled() && rec) {
      const id = setTimeout(() => finish(rec), 5200);
      return () => clearTimeout(id);
    }
    askGenie(run.question, conv.current, { onStatus: setStatus }, ctl.signal)
      .then((r) => { conv.current = r.conversationId ?? conv.current; saveRecording(run.intent, r); finish(r); })
      .catch((e) => {
        if (ctl.signal.aborted) return;
        if (rec) finish(rec); else setError((e as Error).message);
      });
    return () => ctl.abort();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    const id = setInterval(() => setNow(performance.now() - t0), 120);
    return () => clearInterval(id);
  }, [t0]);

  const tOnto = T_INTERPRET;
  const tResolve = tOnto + script.path.length * T_NODE + 700;
  const tQuery = tResolve + T_RESOLVE;
  const tQueryMin = tQuery + script.subqueries.length * T_SUBQ;
  const tSynth = resultAt === null ? Infinity : Math.max(tQueryMin, resultAt);
  const tDone = tSynth + T_SYNTH;
  const finished = now >= tDone;

  useEffect(() => {
    if ((finished || error) && !doneRef.current) { doneRef.current = true; onDone(); }
  }, [finished, error, onDone]);


  const lit = Math.max(0, Math.min(script.path.length, Math.floor((now - tOnto) / T_NODE) + 1));
  const sqVisible = now < tQuery ? 0 : Math.min(script.subqueries.length, Math.floor((now - tQuery) / T_SUBQ) + 1);
  const mainTable = result?.queries.find((q) => q.table)?.table;
  const nQueries = result ? Math.max(result.queries.length, script.subqueries.length) : sqVisible;

  const phase = error ? 'error' : finished ? 'done' : now >= tSynth ? 'synth' : now >= tQuery ? 'query' : now >= tResolve ? 'resolve' : now >= tOnto ? 'onto' : 'interpret';
  const state = (p: string, order: string[]) => {
    const i = order.indexOf(phase);
    const j = order.indexOf(p);
    return i > j ? 'done' : i === j ? 'active' : '';
  };
  const stage = phase;
  useEffect(() => {
    const id = setTimeout(() => {
      const el = scrollRef.current;
      if (!el) return;
      const ans = [...el.querySelectorAll('.answer')].pop();
      if (stage === 'done' && ans) (ans as HTMLElement).scrollIntoView({ behavior: 'smooth', block: 'start' });
      else el.scrollTop = el.scrollHeight;
    }, 80);
    return () => clearTimeout(id);
  }, [stage, sqVisible, scrollRef]);
  const ORDER = ['interpret', 'onto', 'resolve', 'query', 'synth', 'done'];
  const header = { interpret: 'Interpreting program question', onto: 'Ontology consulted', resolve: 'Resolving entities and relationships', query: 'Querying governed data', synth: script.synth, done: 'Investigation complete', error: 'Genie error' }[phase];

  return (
    <>
      <div className="gp-q">
        <div className="eyebrow">Program question · supply chain</div>
        <div className="t">{run.question}</div>
      </div>
      <div className="trace">
        <div className="trace-status">
          {phase === 'done' ? <span className="ic-done">✓</span> : <span className="spin" />}
          {header}
          {(phase === 'query' || phase === 'synth' || phase === 'done') && <span className="meta">{nQueries} queries · {nQueries + 3} tables{phase !== 'done' ? ` · ${status.toLowerCase().replace(/_/g, ' ')}` : ''}</span>}
          {phase === 'done' && <button className="btn ghost" style={{ marginLeft: 'auto', padding: '3px 8px', fontSize: 11 }} onClick={() => setExpanded((x) => !x)}>{expanded ? 'Collapse trace' : 'Show trace'}</button>}
        </div>
        <div className="steps">
          <Step state={state('interpret', ORDER)} label="Interpreting program question">
            {now < tOnto + 800 && <div className="det">{script.routing}</div>}
          </Step>
          <Step state={state('onto', ORDER)} label="Ontology consulted" show={now >= tOnto}>
            <div className="det"><b>{script.entitiesLine.split(' · ')[0]}</b> · {script.entitiesLine.split(' · ').slice(1).join(' · ')}</div>
            {phase === 'done' && !expanded ? null : <div className="onto"><OntologyGraph path={script.path} lit={lit} /><div className="legend">{script.legend}</div></div>}
          </Step>
          <Step state={state('resolve', ORDER)} label="Resolving entities and relationships" show={now >= tResolve}>
            <div className="det">Resolved from the question: <b>{script.resolved}</b></div>
          </Step>
          <Step state={state('query', ORDER)} label="Querying governed data" show={now >= tQuery}>
            {!(phase === 'done' && !expanded) && script.subqueries.slice(0, sqVisible).map((sq, i) => {
              const last = i === script.subqueries.length - 1;
              const doneRow = last ? resultAt !== null && now >= tQueryMin : now >= tQuery + (i + 1.2) * T_SUBQ;
              const rows = last ? (mainTable ? mainTable.rows.length : undefined) : sq.rows;
              return (
                <div className="subq" key={sq.title}>
                  {doneRow ? <span style={{ color: 'var(--accent)' }}>✓</span> : <span className="spin" />}
                  <span className="t">{sq.title}</span>
                  <span className="tb">{sq.tables}</span>
                  <span className="rc">{doneRow ? `${rows ?? 0} rows` : 'running'}</span>
                </div>
              );
            })}
            {script.note && sqVisible >= 2 && !(phase === 'done' && !expanded) && (
              <div className="genie-note"><span className="eyebrow">Genie</span>{script.note}</div>
            )}
          </Step>
          <Step state={state('synth', ORDER)} label={script.synth} show />
        </div>
      </div>
      {error && <div className="answer"><div className="txt" style={{ color: 'var(--bad)' }}>{error}</div></div>}
      {finished && result && <Answer run={run} result={result} />}
    </>
  );
}

function Step({ state, label, show = true, children }: { state: string; label: string; show?: boolean; children?: ReactNode }) {
  return (
    <div className={`step ${state}`}>
      <div className="ic">{state === 'done' && <svg width="9" height="9" viewBox="0 0 10 10"><path d="M2 5.2l2 2 4-4.4" stroke="#06211f" strokeWidth="1.8" fill="none" /></svg>}</div>
      <div className="lbl">{label}</div>
      {show && state !== '' && children}
    </div>
  );
}

// ---------------------------------------------------------------------------------------------
function md(text: string) {
  const parts = text.split(/(\*\*[^*]+\*\*)/g);
  return parts.map((p, i) => (p.startsWith('**') ? <strong key={i}>{p.slice(2, -2)}</strong> : <span key={i}>{p}</span>));
}

const PROGRAM_COLS = ['candidate_program_id', 'program_id', 'owning_program'];

export function ResultTable({ table, max = 8 }: { table: GenieTable; max?: number }) {
  const progIdx = table.columns.findIndex((c) => PROGRAM_COLS.includes(c));
  return (
    <div style={{ overflowX: 'auto' }}>
      <table className="table">
        <thead><tr>{table.columns.map((c) => <th key={c}>{c.replace(/_/g, ' ')}</th>)}</tr></thead>
        <tbody>
          {table.rows.slice(0, max).map((r, i) => (
            <tr key={i}>
              {r.map((v, j) => {
                const col = table.columns[j];
                const owner = progIdx >= 0 ? r[progIdx] : null;
                return <td key={j} className={/^-?[\d.]+$/.test(v ?? '') ? 'mono' : ''}>
                  {isMasked(col, owner) ? <span className="masked" title="Column mask: cross-program commercials"><Lock /> masked</span> : fmt(v)}
                </td>;
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function fmt(v: string | null) {
  if (v === null) return '—';
  if (v === 'true') return '✓';
  if (v === 'false') return '✗';
  if (/^\d+\.\d+E\d+$/i.test(v)) return `$${(Number(v) / 1e6).toFixed(0)}M`;
  return v;
}

function Answer({ run, result }: { run: Run; result: GenieResult }) {
  const [showSql, setShowSql] = useState(false);
  const { setScenario, scenario, closeGenie } = useDemo();
  const nav = useNavigate();
  const table = result.queries.find((q) => q.table)?.table;

  const impact = useMemo(() => {
    if (run.intent !== 'impact' || !table) return null;
    const si = table.columns.indexOf('scenario');
    const di = table.columns.indexOf('days_late');
    const row = table.rows.find((r) => /revised|\+6/i.test(r[si] ?? ''));
    return row ? Number(row[di]) : null;
  }, [run.intent, table]);

  useEffect(() => {
    if (impact && impact > 0 && scenario === 'baseline') setScenario('delayed');
  }, [impact, scenario, setScenario]);

  return (
    <div className="answer">
      {impact !== null && impact > 0 && (
        <div className="sec" style={{ borderTop: 0, display: 'flex', alignItems: 'center', gap: 18, background: 'var(--bad-soft)' }}>
          <div className="hero-val" style={{ color: 'var(--bad)', fontSize: 44 }}>+{impact}<span style={{ fontSize: 18 }}> days</span></div>
          <div>
            <div className="eyebrow bad">Lot 1 milestone · will be violated</div>
            <div style={{ fontSize: 13, marginTop: 4, color: 'var(--fg-2)' }}>Projected completion after the 29 Jan 2027 due date. Expediting Corvane still misses.</div>
          </div>
        </div>
      )}
      <div className="txt">{md(result.text || 'Here is what I found.')}</div>
      {run.intent === 'equivalents' && <div className="sec"><MatchCard /></div>}
      {run.intent === 'compare' && table && <div className="sec"><CompareCard table={table} /></div>}
      {table && <div className="sec"><ResultTable table={table} /></div>}
      {impact !== null && impact > 0 && (
        <div className="sec row">
          <button className="btn" onClick={() => { closeGenie(); void nav('/inventory'); }}>Search enterprise inventory →</button>
          <span className="dim" style={{ fontSize: 11.5 }}>Expedite is not an option; look for the part elsewhere in HDS.</span>
        </div>
      )}
      <div className="sec">
        <button className="btn ghost" onClick={() => setShowSql((s) => !s)}>{showSql ? 'Hide' : 'Show'} generated SQL ({result.queries.length})</button>
        {showSql && result.queries.map((q) => <div key={q.attachmentId} className="sqlbox">{q.sql}</div>)}
      </div>
      <div className="trust"><Lock /> AI-generated · verify against generated SQL and sources · answered under your Unity Catalog permissions · logged by Unity AI Gateway</div>
    </div>
  );
}
