import { edgesFrom, NODES, type NodeId } from '../lib/demo';
import { useFacts } from '../lib/facts';

const W = 124;
const H = 26;

/** Pill-node ontology graph; edges and key labels come from Unity Catalog. `lit` = how many nodes of `path` are lit so far. */
export function OntologyGraph({ path, lit }: { path: NodeId[]; lit: number }) {
  const on = new Set(path.slice(0, lit));
  const pos = Object.fromEntries(NODES.map((n) => [n.id, n]));
  const { ontology } = useFacts();
  const edges = edgesFrom(ontology); // from Unity Catalog keys (ontology_relationships)
  return (
    <svg viewBox="0 15 830 270" role="img" aria-label="Ontology graph of program entities and relationships">
      {edges.map((e) => {
        const a = pos[e.a];
        const b = pos[e.b];
        const active = on.has(e.a) && on.has(e.b);
        const mx = (a.x + b.x) / 2;
        const my = (a.y + b.y) / 2;
        return (
          <g key={`${e.a}-${e.b}`}>
            <line x1={a.x} y1={a.y} x2={b.x} y2={b.y} stroke={active ? '#46c8bd' : '#27313b'} strokeWidth={active ? 1.6 : 1} style={{ transition: 'stroke .4s' }} />
            {active && (
              <g>
                <rect x={mx - e.key.length * 3.1 - 5} y={my - 8} width={e.key.length * 6.2 + 10} height={15} rx={3} fill="#0f1419" stroke="#22313a" />
                <text x={mx} y={my + 3} textAnchor="middle" fontSize="9" fontFamily="IBM Plex Mono, monospace" fill="#8ae7de">{e.key}</text>
              </g>
            )}
          </g>
        );
      })}
      {NODES.map((n) => {
        const active = on.has(n.id);
        return (
          <g key={n.id} style={{ transition: 'opacity .4s' }} opacity={active || lit === 0 ? 1 : 0.55}>
            <rect x={n.x - W / 2} y={n.y - H / 2} width={W} height={H} rx={H / 2}
              fill={active ? 'rgba(70,200,189,0.12)' : '#141a21'} stroke={active ? '#46c8bd' : '#2b3540'} strokeWidth={active ? 1.4 : 1}
              style={{ transition: 'all .4s' }} />
            <circle cx={n.x - W / 2 + 14} cy={n.y} r={2.6} fill={active ? '#46c8bd' : '#4b5866'} />
            <text x={n.x + 4} y={n.y + 4} textAnchor="middle" fontSize="12" fontWeight={600} fontFamily="IBM Plex Sans, sans-serif" fill={active ? '#e6eaf0' : '#8d99a8'}>{n.label}</text>
          </g>
        );
      })}
    </svg>
  );
}
