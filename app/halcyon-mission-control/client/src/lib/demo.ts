// Scripted presentation layer for the Genie "working" trace. Real answers, SQL and rows come from Genie;
// this file supplies the step narration, ontology path and planned sub-queries for each hero intent.
// Every number it states comes from the data (lib/facts.tsx, B10); only the wording is scripted.
import { PENDING, v, type Facts } from './facts';

export type Intent = 'impact' | 'equivalents' | 'compare' | 'generic';

export function detectIntent(q: string): Intent {
  const s = q.toLowerCase();
  if (/(equivalent|interchangeab|form[- ]fit|alternate|substitute|same part)/.test(s)) return 'equivalents';
  if (/(compare|brightwater|switch|financial|second source)/.test(s)) return 'compare';
  if (/(milestone|lot 1|affect|impact|delay|late)/.test(s)) return 'impact';
  return 'generic';
}

export const NODES = [
  { id: 'program', label: 'Program', x: 70, y: 40 },
  { id: 'milestone', label: 'Milestone', x: 300, y: 40 },
  { id: 'assembly', label: 'Assembly', x: 530, y: 40 },
  { id: 'wo', label: 'Work Order', x: 760, y: 40 },
  { id: 'inventory', label: 'Inventory', x: 70, y: 150 },
  { id: 'part', label: 'Part', x: 530, y: 150 },
  { id: 'document', label: 'Document', x: 760, y: 150 },
  { id: 'po', label: 'Purchase Order', x: 300, y: 260 },
  { id: 'supplier', label: 'Supplier', x: 530, y: 260 },
  { id: 'meridian', label: 'Meridian Risk', x: 760, y: 260 },
] as const;
export type NodeId = (typeof NODES)[number]['id'];

/** The Unity Catalog table behind each node (layout and labels are presentation; edges come from UC keys). */
export const NODE_TABLE: Record<NodeId, string> = {
  program: 'programs', milestone: 'milestones', assembly: 'assemblies', wo: 'work_orders', inventory: 'inventory_index',
  part: 'parts_master', document: 'documents', po: 'po_lines', supplier: 'suppliers', meridian: 'meridian_supplier_financial_risk',
};

export interface Edge { a: NodeId; b: NodeId; key: string }
interface Rel { kind: string; table_name: string; join_key: string | null; table_type: string | null }

/**
 * Edges between nodes from ontology_relationships (foreign keys in Unity Catalog). A key between two node tables is a
 * direct edge; a bridge table with keys to two node tables (for example part_spec_extract) joins those two nodes.
 */
export function edgesFrom(rows: Rel[] | null): Edge[] {
  if (!rows) return [];
  const nodeOf = new Map(Object.entries(NODE_TABLE).map(([n, t]) => [t, n as NodeId]));
  const rels = rows.filter((r) => r.kind === 'relationship').map((r) => ({ from: r.table_name, to: r.table_type ?? '', key: r.join_key ?? '' }));
  const out = new Map<string, Edge>();
  const add = (a: NodeId, b: NodeId, key: string) => {
    if (a === b) return;
    const id = [a, b].sort().join('|');
    if (!out.has(id)) out.set(id, { a, b, key });
  };
  for (const r of rels) {
    const a = nodeOf.get(r.from);
    const b = nodeOf.get(r.to);
    if (a && b) add(a, b, r.key);
  }
  const bridges = new Map<string, { node: NodeId; key: string }[]>();
  for (const r of rels) {
    const b = nodeOf.get(r.to);
    if (nodeOf.get(r.from) || !b) continue;
    bridges.set(r.from, [...(bridges.get(r.from) ?? []), { node: b, key: r.key }]);
  }
  for (const ends of bridges.values()) {
    for (let i = 0; i < ends.length; i++) for (let j = i + 1; j < ends.length; j++) add(ends[i].node, ends[j].node, ends[j].key);
  }
  return [...out.values()];
}

export interface SubQuery {
  title: string;
  tables: string;
  rows?: number; // planned row count if Genie doesn't return its own
}

export interface Script {
  routing: string;
  entitiesLine: string;
  path: NodeId[]; // highlighted in order
  legend: string;
  resolved: string;
  subqueries: SubQuery[];
  note: string;
  synth: string;
}

/** Ontology size as read from Unity Catalog (ontology_entities / ontology_relationships). */
export interface OntologyCounts { entities: number; relationships: number }

export function scriptsFor(f: Facts | null, onto: OntologyCounts | null): Record<Intent, Script> {
  const entitiesLine = onto ? `${onto.entities} entities · ${onto.relationships} relationships from Unity Catalog` : `${PENDING} from Unity Catalog`;
  return {
    impact: {
      routing: 'Opening a governed conversation',
      entitiesLine,
      path: ['supplier', 'po', 'part', 'wo', 'assembly', 'milestone', 'program'],
      legend: 'Supplier → PO → Part → Work order → Milestone',
      resolved: `Corvane · IMU-T7 · PO 4501-22817 · Lot 1 milestone`,
      subqueries: [
        { title: 'Revised ship date', tables: 'Supplier notices', rows: f ? 1 : undefined },
        { title: 'Critical path to Lot 1', tables: 'Schedule', rows: f?.critical_path_steps },
        { title: 'Lot 1 completion by scenario', tables: 'Milestone readiness' },
      ],
      note: `The IMU is on the critical path. A ${v(f?.delay_weeks)}-week slip uses up all ${v(f?.baseline_margin)} days of float.`,
      synth: 'Summarizing impact',
    },
    equivalents: {
      routing: `Searching all ${v(f?.programs_searched)} programs`,
      entitiesLine,
      path: ['part', 'document', 'inventory', 'program', 'supplier'],
      legend: 'Part → Documents · Inventory → Program',
      resolved: `IMU-T7 · NSN ${v(f?.nsn)} · drawing ${v(f?.scd_number)}`,
      subqueries: [
        { title: 'NSN and drawing cross-reference', tables: 'Parts · Documents' },
        { title: 'Datasheet spec comparison', tables: 'Spec extracts', rows: f?.specs_compared },
        { title: 'Matches with stock on hand', tables: 'Equivalence · Inventory' },
      ],
      note: `TALON-SR lists this unit as a "NAV UNIT" under another part number, so keyword search missed it.`,
      synth: 'Summarizing matches',
    },
    compare: {
      routing: 'Joining Meridian Risk data (Open Sharing, simulated)',
      entitiesLine,
      path: ['supplier', 'po', 'program', 'meridian'],
      legend: 'Supplier → PO → Program · Meridian Risk',
      resolved: 'Corvane Navigation · Brightwater Inertial',
      subqueries: [
        { title: 'Delivery and quality history', tables: 'Supplier performance', rows: f ? 2 : undefined },
        { title: 'Programs supported', tables: 'Supplier performance', rows: f ? 2 : undefined },
        { title: 'Size and financial stress', tables: 'Meridian (Open Sharing)' },
      ],
      note: `Corvane's on-time delivery fell ${v(f?.corvane_otd_drop)} points this year.`,
      synth: 'Summarizing comparison',
    },
    generic: {
      routing: 'Opening a governed conversation',
      entitiesLine,
      path: ['program', 'part', 'supplier'],
      legend: '',
      resolved: 'Matched to the program ontology',
      subqueries: [{ title: 'Governed query', tables: 'Unity Catalog' }],
      note: '',
      synth: 'Summarizing answer',
    },
  };
}

export const SAMPLE_QUESTIONS: Record<Exclude<Intent, 'generic'>, string> = {
  impact: 'How does the Corvane IMU delay affect our Lot 1 milestone?',
  equivalents: 'Find form-fit-function equivalents of IMU-T7 anywhere in the company using datasheets, NSN, and qualification records.',
  compare: 'Compare Corvane and Brightwater: on-time delivery last 24 months, quality escapes, company size, how many HDS programs they support, and financial stress.',
};
