import { useCallback, useEffect, useState } from 'react';
import { SourcingAction, TransferAction } from '../components/Drawers';
import { useDemo } from '../lib/store';

interface Row { [k: string]: unknown }
const str = (v: unknown): string => (v === null || v === undefined ? '—' : typeof v === 'object' ? JSON.stringify(v) : String(v as string | number | boolean));
interface Data { transfers: Row[]; sourcing: Row[]; log: Row[]; moves?: Row[] }

export function ActionsPage() {
  const { drawer } = useDemo();
  const [data, setData] = useState<Data | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const load = useCallback(async () => {
    try {
      const r = await fetch('/api/actions');
      const j = (await r.json()) as Data & { error?: string };
      if (!r.ok) throw new Error(j.error);
      setData(j);
    } catch (e) { setErr((e as Error).message); }
  }, []);
  useEffect(() => { void load(); const id = setInterval(() => void load(), 5000); return () => clearInterval(id); }, [load]);

  return (
    <div className="grid" style={{ gap: 16, maxWidth: 1200 }}>
      <div>
        <div className="eyebrow accent">Lakebase · project halcyon-ops · schema app</div>
        <h1 className="mc-title" style={{ fontSize: 32 }}>Actions and approvals</h1>
      </div>
      {drawer === 'transfer' && <TransferAction onWritten={() => void load()} />}
      {drawer === 'sourcing' && <SourcingAction onWritten={() => void load()} />}
      {err && <div className="card pad" style={{ color: 'var(--bad)' }}>{err}</div>}
      <Section title="Internal transfer orders" table="app.transfer_orders" rows={data?.transfers} cols={['transfer_id', 'created_at', 'from_program', 'to_program', 'part_number', 'quantity', 'approver', 'status']} />
      <Section title="Sourcing change requests" table="app.sourcing_change_requests" rows={data?.sourcing} cols={['request_id', 'created_at', 'part_number', 'from_supplier', 'to_supplier', 'reviewer', 'review_due', 'status']} />
 <Section title="Order moves" table="app.po_moves" rows={data?.moves} cols={['request_id', 'po_number', 'part_number', 'quantity', 'from_supplier', 'to_supplier', 'status']} />
      <Section title="Audit log" table="app.action_log" rows={data?.log} cols={['created_at', 'actor', 'action', 'reference_id', 'detail']} />
    </div>
  );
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
              {c === 'status' ? <span className={`badge ${str(r[c]).includes('pending') ? 'warn' : 'ok'}`}>{str(r[c]).replace(/_/g, ' ')}</span>
                : c === 'created_at' ? `Dec 3 · ${new Date(str(r[c])).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}` : c === 'review_due' ? str(r[c]).slice(0, 10) : str(r[c])}
            </td>)}</tr>
          ))}</tbody>
        </table>
      )}
    </div>
  );
}
