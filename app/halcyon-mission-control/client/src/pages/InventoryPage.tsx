import { useAnalyticsQuery } from '@databricks/appkit-ui/react';
import { sql } from '@databricks/appkit-ui/js';
import { useMemo, useState } from 'react';
import { isMasked } from '../lib/governance';
import { SAMPLE_QUESTIONS } from '../lib/demo';
import { useDemo } from '../lib/store';
import { GenieMark, Lock } from '../components/icons';

export function InventoryPage() {
  const [text, setText] = useState('');
  const [q, setQ] = useState('');
  const { openGenie } = useDemo();
  const params = useMemo(() => ({ q: sql.string(q) }), [q]);
  const { data, loading } = useAnalyticsQuery('inventory_search', params);
  const searched = q.trim().length > 0;

  return (
    <div className="grid" style={{ gap: 16, maxWidth: 1200 }}>
      <div>
        <div className="eyebrow accent">Enterprise inventory · 6 programs · 1,347 stock records</div>
        <h1 className="mc-title" style={{ fontSize: 26 }}>Find stock anywhere in Halcyon</h1>
        <p className="mc-lede" style={{ fontSize: 13.5 }}>Keyword search across part number, nomenclature, supplier and supplier P/N. Results respect the program-boundary policy.</p>
      </div>
      <form className="row" onSubmit={(e) => { e.preventDefault(); setQ(text); }}>
        <input className="input" style={{ fontSize: 15, padding: '12px 14px' }} placeholder="Search part number, nomenclature or supplier (e.g. Corvane IMU-T7)" value={text} onChange={(e) => setText(e.target.value)} autoFocus />
        <button className="btn primary" style={{ padding: '12px 18px' }} type="submit">Search</button>
      </form>
      <div className="row" style={{ gap: 6 }}>
        <span className="dim" style={{ fontSize: 11 }}>Filters:</span>
        <span className="badge">All programs</span><span className="badge">On hand &gt; 0</span><span className="badge">Exact keyword</span>
      </div>

      {searched && (
        <div className="card">
          <div className="cardhd">
            <span className="eyebrow">Results for “{q}”</span>
            <span className="mono muted" style={{ fontSize: 11 }}>{loading ? 'searching…' : `${data?.length ?? 0} records`}</span>
          </div>
          {loading && <div style={{ padding: 16 }}><div className="skel" style={{ height: 60 }} /></div>}
          {!loading && data && data.length === 0 && (
            <div style={{ padding: '34px 20px', textAlign: 'center' }}>
              <div className="kpi-val" style={{ color: 'var(--muted)' }}>0</div>
              <div style={{ fontSize: 14, fontWeight: 600, marginTop: 6 }}>No stock found across 6 programs</div>
              <div className="muted" style={{ fontSize: 12, marginTop: 4, maxWidth: 520, marginInline: 'auto' }}>
                Each program catalogs parts in its own PLM and ERP conventions. The same item can carry a different part number, nomenclature and supplier.
              </div>
              <button className="genie-btn" style={{ marginTop: 16 }} onClick={() => openGenie(SAMPLE_QUESTIONS.equivalents)}><GenieMark size={15} /> Broaden with Genie: specs, NSN, drawings →</button>
            </div>
          )}
          {!loading && data && data.length > 0 && (
            <table className="table">
              <thead><tr>{['Program', 'Site', 'Part number', 'Nomenclature', 'Supplier', 'On hand', 'Unit cost', 'Allocated WO', 'Need date'].map((h) => <th key={h}>{h}</th>)}</tr></thead>
              <tbody>
                {data.map((r) => (
                  <tr key={r.inventory_id}>
                    <td>{r.program_id}</td><td className="muted">{r.site}</td><td className="mono">{r.part_number}</td><td>{r.nomenclature}</td>
                    <td className="muted">{r.supplier_name} · {r.supplier_part_number}</td><td className="mono">{r.qty_on_hand}</td>
                    {(['unit_cost_usd', 'allocated_wo', 'need_date'] as const).map((c) => (
                      <td key={c} className="mono">{isMasked(c, r.program_id) ? <span className="masked"><Lock /> masked</span> : (r[c] ?? '—')}</td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      )}
    </div>
  );
}
