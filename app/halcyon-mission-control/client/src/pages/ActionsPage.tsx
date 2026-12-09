import { useCallback, useEffect, useRef, useState } from 'react';
import { SourcingAction, TransferAction } from '../components/Drawers';
import { useDemo, type SourcingRecord, type TransferRecord } from '../lib/store';
import { actionsUrl } from '../lib/session';

interface Row { [k: string]: unknown }
const str = (v: unknown): string => (v === null || v === undefined ? '—' : typeof v === 'object' ? JSON.stringify(v) : String(v as string | number | boolean));
interface Data { transfers: Row[]; sourcing: Row[]; log: Row[]; moves?: Row[]; shares?: Row[] }
const EMPTY: Data = { transfers: [], sourcing: [], log: [], moves: [] };

// Last data seen, so returning to the page renders at once instead of blank until the first fetch.
let cached: Data | null = null;

export function ActionsPage() {
  const { drawer } = useDemo();
  const [data, setDataState] = useState<Data | null>(cached);
  const [err, setErr] = useState<string | null>(null);
  // Bumped on every write, so a poll that started before the write can't overwrite the new row.
  const gen = useRef(0);
  const setData = useCallback((f: (d: Data) => Data) => {
    setDataState((d) => { cached = f(d ?? EMPTY); return cached; });
  }, []);
  const load = useCallback(async () => {
    const g = gen.current;
    try {
      const r = await fetch(await actionsUrl());
      const j = (await r.json()) as Data & { error?: string };
      if (!r.ok) throw new Error(j.error);
      if (g === gen.current) { setData(() => j); setErr(null); }
    } catch (e) { setErr((e as Error).message); }
  }, [setData]);
  useEffect(() => { void load(); const id = setInterval(() => void load(), 5000); return () => clearInterval(id); }, [load]);

  // Show the written record immediately, then confirm with a fresh read from Lakebase.
  const written = useCallback((key: 'transfers' | 'sourcing', rec: TransferRecord | SourcingRecord, action: string) => {
    gen.current += 1;
    const row: Row = { ...rec };
    const idOf = (r: Row) => str(r.transfer_id ?? r.request_id);
    const ref = idOf(row);
    setData((d) => ({
      ...d,
      [key]: [row, ...d[key].filter((r) => idOf(r) !== ref)],
      log: [{ created_at: row.created_at ?? new Date().toISOString(), actor: row.requested_by, action, reference_id: ref, detail: '' }, ...d.log],
    }));
    void load();
  }, [setData, load]);

  return (
    <div className="grid" style={{ gap: 16, maxWidth: 1200 }}>
      <div>
        <div className="eyebrow accent">Lakebase · project halcyon-ops · schema app</div>
        <h1 className="mc-title" style={{ fontSize: 32 }}>Actions and approvals</h1>
      </div>
      {drawer === 'transfer' && <TransferAction onWritten={(row) => written('transfers', row, 'Internal transfer PO created')} />}
      {drawer === 'sourcing' && <SourcingAction onWritten={(row) => written('sourcing', row, 'Preferred-source change submitted for review')} />}
      {err && <div className="card pad" style={{ color: 'var(--bad)' }}>{err}</div>}
      {!drawer && data && [data.transfers, data.sourcing, data.moves ?? [], data.shares ?? []].every((r) => r.length === 0) && (
        <div className="muted" style={{ fontSize: 14 }}>No actions yet. Transfers, supplier changes and shares you make appear here.</div>
      )}
      <Section title="Internal transfer orders" table="app.transfer_orders" rows={data?.transfers} cols={['transfer_id', 'created_at', 'from_program', 'to_program', 'part_number', 'quantity', 'approver', 'status']} />
      <Section title="Sourcing change requests" table="app.sourcing_change_requests" rows={data?.sourcing} cols={['request_id', 'created_at', 'part_number', 'from_supplier', 'to_supplier', 'reviewer', 'review_due', 'status']} />
 <Section title="Order moves" table="app.po_moves" rows={data?.moves} cols={['request_id', 'po_number', 'part_number', 'quantity', 'from_supplier', 'to_supplier', 'status']} />
      <Section title="Open Sharing · program office" table="app.data_shares" rows={data?.shares} cols={['share_id', 'created_at', 'recipient', 'items', 'mode', 'expires_on', 'status']} />
      <Section title="Audit log" table="app.action_log" rows={data?.log} cols={['created_at', 'actor', 'action', 'reference_id', 'detail']} />
    </div>
  );
}

// Real timestamp of the write, shown in local time, e.g. "Nov 25 · 10:32 AM".
function when(v: string) {
  const d = new Date(v);
  if (Number.isNaN(d.getTime())) return v;
  return `${d.toLocaleDateString([], { month: 'short', day: 'numeric' })} · ${d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}`;
}

function Section({ title, table, rows, cols }: { title: string; table: string; rows?: Row[]; cols: string[] }) {
  if (!rows || rows.length === 0) return null;
  return (
    <div className="card">
      <div className="cardhd"><span className="eyebrow">{title}</span><span className="mono muted" style={{ fontSize: 11 }}>{table} · {rows?.length ?? 0} rows</span></div>
      {!rows && <div style={{ padding: 16 }}><div className="skel" style={{ height: 40 }} /></div>}
      {rows && rows.length === 0 && <div className="muted" style={{ padding: 16 }}>No rows yet.</div>}
      {rows && rows.length > 0 && (
        <table className="table">
          <thead><tr>{cols.map((c) => <th key={c}>{c.replace(/_/g, ' ')}</th>)}</tr></thead>
          <tbody>{rows.map((r, i) => (
            <tr key={i}>{cols.map((c) => <td key={c} className={c.endsWith('_id') || c === 'created_at' ? 'mono' : ''}>
              {c === 'status' ? <span className={`badge ${str(r[c]).includes('pending') ? 'warn' : str(r[c]) === 'revoked' ? '' : 'ok'}`}>{str(r[c]).replace(/_/g, ' ')}</span>
                : c === 'created_at' ? when(str(r[c])) : c === 'review_due' || c === 'expires_on' ? str(r[c]).slice(0, 10) : str(r[c])}
            </td>)}</tr>
          ))}</tbody>
        </table>
      )}
    </div>
  );
}
