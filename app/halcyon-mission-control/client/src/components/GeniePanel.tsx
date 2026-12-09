import { useAnalyticsQuery } from '@databricks/appkit-ui/react';
import { useEffect, useMemo, useRef, useState, type ReactNode } from 'react';
import { useNavigate } from 'react-router';
import { detectIntent, scriptsFor, type Intent } from '../lib/demo';
import { askGenie, loadRecording, replayEnabled, saveRecording, type GenieResult, type GenieTable } from '../lib/genie';
import { isMasked, PERSONA, usePolicies } from '../lib/governance';
import { useDemo } from '../lib/store';
import { OntologyGraph } from './OntologyGraph';
import { MatchCard, CompareCard } from './ActionCards';
import { GenieMark, Lock } from './icons';
import { useKnowledge } from '../lib/knowledge';
import { useFacts } from '../lib/facts';

interface Run { id: number; question: string; intent: Intent }

export function GeniePanel() {
  const { genieOpen, closeGenie, draft, setDraft } = useDemo();
  const [runs, setRuns] = useState<Run[]>([]);
  const [busy, setBusy] = useState(false);
  const conv = useRef<string | undefined>(undefined);
  const bodyRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);


  const submit = () => {
    const q = draft.trim();
    if (!q || busy) return;
    setRuns((r) => [...r, { id: Date.now(), question: q, intent: detectIntent(q) }]);
    setDraft('');
    setBusy(true);
  };

  const newInvestigation = () => { setRuns([]); conv.current = undefined; setBusy(false); };

  // Grow the input to fit the question so a pre-filled prompt is fully readable.
  useEffect(() => {
    const el = inputRef.current;
    if (!el) return;
    el.style.height = 'auto';
    el.style.height = `${Math.min(el.scrollHeight + 2, 180)}px`;
  }, [draft, busy, genieOpen]);

  // Stay mounted while closed so finished questions are kept, not re-asked on reopen.
  // AI Gateway usage tracking for the models the backend calls (ai_gateway_usage, published by the semantics task).
  const usage = useAnalyticsQuery('ai_usage', {});
  const gatewayTitle = (usage.data ?? []).length
    ? 'AI Gateway usage tracking, last 30 days: ' + (usage.data ?? []).map((u) => `${u.endpoint_name} ${Number(u.requests).toLocaleString()} requests, ${(Number(u.input_tokens) + Number(u.output_tokens)).toLocaleString()} tokens`).join('; ')
    : 'AI Gateway usage tracking is on for the model endpoints';
  return (
    <div style={genieOpen ? undefined : { display: 'none' }}>
      <div className="gp-scrim" onClick={closeGenie} />
      <aside className="gp" aria-label="Genie supply chain agent">
        <div className="gp-hd">
          <div className="gp-mark"><GenieMark /></div>
          <div style={{ flex: 1 }}>
            <div className="gp-title">Genie <span className="badge bad">Supply chain</span></div>
            <div className="gp-sub">Governed by Unity Catalog · <span title={gatewayTitle} style={{ cursor: 'help' }}>via Unity AI Gateway</span></div>
          </div>
          <button className="btn ghost" onClick={newInvestigation}>↻ New investigation</button>
          <button className="btn ghost" onClick={closeGenie} aria-label="Close">✕</button>
        </div>
        <div className="gov-bar"><Lock /> Answers as <b style={{ color: 'var(--fg-2)' }}>{PERSONA.name}</b> with your Unity Catalog permissions</div>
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
          <textarea ref={inputRef} rows={1} value={busy ? '' : draft} placeholder={busy ? 'Genie is investigating…' : 'Ask Genie…'} disabled={busy}
            onChange={(e) => setDraft(e.target.value)}
            onKeyDown={(e) => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); submit(); } }} autoFocus />
          {busy ? <button className="btn" onClick={() => setBusy(false)}>Stop</button>
            : <button className="btn primary" onClick={submit} disabled={!draft.trim()}>Ask</button>}
        </div>
      </aside>
    </div>
  );
}

// ---------------------------------------------------------------------------------------------
const T_INTERPRET = 1400;
const T_NODE = 420;
const T_RESOLVE = 1800;
const T_SUBQ = 950;
const T_SYNTH = 1300;

function RunView({ run, conv, scrollRef, onDone }: { run: Run; conv: React.MutableRefObject<string | undefined>; scrollRef: React.RefObject<HTMLDivElement | null>; onDone: () => void }) {
  const { f, onto } = useFacts();
  const script = scriptsFor(f, onto)[run.intent];
  const [t0] = useState(() => performance.now());
  const [now, setNow] = useState(0);
  const [result, setResult] = useState<GenieResult | null>(null);
  const [resultAt, setResultAt] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [status, setStatus] = useState('Submitted');
  const [expanded, setExpanded] = useState(false);
  const [knowOpen, setKnowOpen] = useState(false);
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
  // Distinct tables in the SQL Genie ran (was a typed-in "+3").
  const nTables = new Set((result?.queries ?? []).flatMap((q) => [...(q.sql ?? '').matchAll(/halcyon_scm(?:_v2)?`?\.`?([a-z0-9_]+)/gi)].map((m) => m[1].toLowerCase()))).size;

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
        <div className="trace-status" style={phase === 'done' && !expanded ? { borderBottom: 0, paddingBottom: 0, marginBottom: 0 } : undefined}>
          {phase === 'done' ? <span className="ic-done">✓</span> : <span className="spin" />}
          {header}
          {(phase === 'query' || phase === 'synth' || phase === 'done') && <span className="meta">{nQueries} queries{nTables > 0 ? ` · ${nTables} table${nTables === 1 ? '' : 's'}` : ''}{phase !== 'done' ? ` · ${status.toLowerCase().replace(/_/g, ' ')}` : ''}</span>}
          {phase === 'done' && <>
            <button className="btn ghost" style={{ marginLeft: 'auto', padding: '3px 8px', fontSize: 11 }} onClick={() => setKnowOpen(true)}>📖 Glossary &amp; metrics</button>
            <button className="btn ghost" style={{ padding: '3px 8px', fontSize: 11 }} onClick={() => setExpanded((x) => !x)}>{expanded ? 'Collapse trace' : 'Show trace'}</button>
          </>}
        </div>
        {!(phase === 'done' && !expanded) && <div className="steps">
          <Step state={state('interpret', ORDER)} label="Interpreting program question">
            {now < tOnto + 800 && <div className="det">{script.routing}</div>}
          </Step>
          <Step state={state('onto', ORDER)} label="Ontology consulted" show={now >= tOnto}>
            <div className="det">{script.entitiesLine}</div>
            {phase === 'done' && !expanded ? null : <div className="onto"><OntologyGraph path={script.path} lit={lit} /><div className="legend">{script.legend}</div></div>}
          </Step>
          <Step state={state('resolve', ORDER)} label="Resolving entities and relationships" show={now >= tResolve}>
            <div className="det"><b>{script.resolved}</b></div>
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
                  <span className="rc">{doneRow ? (rows === undefined ? 'done' : `${rows} rows`) : 'running'}</span>
                </div>
              );
            })}
            {script.note && sqVisible >= 2 && !(phase === 'done' && !expanded) && (
              <div className="genie-note"><span className="eyebrow">Genie</span>{script.note}</div>
            )}
          </Step>
          <Step state={state('synth', ORDER)} label={script.synth} show />
        </div>}
      </div>
      {error && <div className="answer"><div className="txt" style={{ color: 'var(--bad)' }}>{error}</div></div>}
      {finished && result && <Answer run={run} result={result} />}
      {knowOpen && <KnowledgePopup run={run} sql={(result?.queries ?? []).map((q) => q.sql ?? '')} onClose={() => setKnowOpen(false)} />}
    </>
  );
}

// Business glossary, metric views and table metadata behind one answer (see lib/knowledge.ts).
function KnowledgePopup({ run, sql, onClose }: { run: Run; sql: string[]; onClose: () => void }) {
  const k = useKnowledge(run.question, run.intent, sql);
  if (!k) return null;
  return (
    <div className="kp-scrim" onClick={onClose}>
      <div className="kp" role="dialog" aria-label="Glossary and metrics used" onClick={(e) => e.stopPropagation()}>
        <div className="kp-hd">
          <div>
            <div className="eyebrow accent">Why you can trust this answer</div>
            <div className="kp-title">Genie used your business language</div>
          </div>
          <button className="btn ghost" onClick={onClose} aria-label="Close">✕</button>
        </div>
        <div className="kp-body">
          <div className="kp-sec">
            <div className="eyebrow">Your terms → governed definitions · business glossary</div>
            {k.terms.map((t) => (
              <div key={t.term} className="kp-term">
                <b>{t.term}</b>
                <span className="muted">{t.definition}</span>
                <span className="mono dim">↳ {t.mapsTo}</span>
              </div>
            ))}
          </div>
          {k.views.length > 0 && <div className="kp-sec">
            <div className="eyebrow">Metric views · one definition everyone uses</div>
            {k.views.map((v) => (
              <div key={v.name} className="kp-mv">
                <div className="row" style={{ justifyContent: 'space-between' }}>
                  <span className="mono" style={{ fontSize: 12 }}>{v.fqn}</span>
                  <span className="badge ok">✓ Certified</span>
                </div>
                {v.measures.map((m) => <div key={m.name} className="kp-measure"><span className="mono">{m.name}</span><span className="mono dim">{m.expr}</span></div>)}
                <div className="dim" style={{ fontSize: 11, marginTop: 4 }}>By {v.dimensions.join(' · ')} · owner {v.owner}</div>
              </div>
            ))}
          </div>}
          <div className="kp-sec">
            <div className="eyebrow">{k.tablesFromSql ? 'Tables in the SQL Genie ran' : 'Tables in scope'} · Unity Catalog metadata</div>
            {k.tables.map((t) => (
              <div key={t.name} className="kp-term">
                <span className="mono" style={{ fontSize: 12 }}>{t.name}</span>
                <span className="muted">{t.comment}</span>
                <span className="row" style={{ gap: 6, flexWrap: 'wrap' }}>
                  {t.owner && <span className="dim" style={{ fontSize: 11 }}>owner {t.owner}</span>}
                  {t.tags.map((g) => <span key={g} className={`badge ${g === 'certified' ? 'ok' : ''}`}>{g}</span>)}
                </span>
              </div>
            ))}
          </div>
        </div>
        <div className="kp-ft"><Lock /> Definitions from the Unity Catalog business glossary and metric views, read with your permissions.</div>
      </div>
    </div>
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
function firstSentence(t: string) {
  const m = t.match(/^[\s\S]*?\.(\s|$)/);
  return (m ? m[0] : t).trim();
}

function md(text: string) {
  const parts = text.split(/(\*\*[^*]+\*\*)/g);
  return parts.map((p, i) => (p.startsWith('**') ? <strong key={i}>{p.slice(2, -2)}</strong> : <span key={i}>{p}</span>));
}

export function ResultTable({ table, max = 8 }: { table: GenieTable; max?: number }) {
  const { maskedColumns } = usePolicies();
  return (
    <div style={{ overflowX: 'auto' }}>
      <table className="table">
        <thead><tr>{table.columns.map((c) => <th key={c}>{c.replace(/_/g, ' ')}</th>)}</tr></thead>
        <tbody>
          {table.rows.slice(0, max).map((r, i) => (
            <tr key={i}>
              {r.map((v, j) => {
                const col = table.columns[j];
                return <td key={j} className={/^-?[\d.]+$/.test(v ?? '') ? 'mono' : ''}>
                  {isMasked(col, v, maskedColumns) ? <span className="masked" title="Masked by a Unity Catalog column mask"><Lock /> masked</span> : fmt(v)}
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
            <div className="eyebrow bad">Lot 1 milestone missed</div>
            <div style={{ fontSize: 13, marginTop: 4, color: 'var(--fg-2)' }}>Expediting Corvane still misses.</div>
          </div>
        </div>
      )}
      {(showSql || run.intent === 'impact' || run.intent === 'generic') && (
        <div className="txt">{md(showSql ? result.text : firstSentence(result.text || 'Here is what I found.'))}</div>
      )}
      {run.intent === 'equivalents' && <div className="sec"><MatchCard /></div>}
      {run.intent === 'compare' && table && <div className="sec"><CompareCard table={table} /></div>}
      {impact !== null && impact > 0 && (
        <div className="sec">
          <button className="btn primary" onClick={() => { closeGenie(); void nav('/inventory'); }}>Search enterprise inventory →</button>
        </div>
      )}
      {showSql && table && <div className="sec"><ResultTable table={table} /></div>}
      {showSql && <div className="sec">{result.queries.map((q) => <div key={q.attachmentId} className="sqlbox">{q.sql}</div>)}</div>}
      <div className="trust"><Lock /> AI-generated · verify with the SQL
        <button className="btn ghost" style={{ marginLeft: 'auto', padding: '3px 8px', fontSize: 11 }} onClick={() => setShowSql((s) => !s)}>{showSql ? 'Hide details' : 'Show details'}</button>
      </div>
    </div>
  );
}
