// Scripted presentation layer for the Genie "working" trace. Real answers, SQL and rows come from Genie;
// this file supplies the step narration, ontology path and planned sub-queries for each hero intent.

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

export const EDGES: { a: NodeId; b: NodeId; key: string }[] = [
  { a: 'program', b: 'milestone', key: 'program_id' },
  { a: 'milestone', b: 'assembly', key: 'milestone_id' },
  { a: 'assembly', b: 'wo', key: 'assembly_id' },
  { a: 'wo', b: 'part', key: 'part_id' },
  { a: 'part', b: 'inventory', key: 'part_id' },
  { a: 'inventory', b: 'program', key: 'program_id' },
  { a: 'part', b: 'document', key: 'part_id' },
  { a: 'part', b: 'po', key: 'part_id' },
  { a: 'po', b: 'supplier', key: 'supplier_id' },
  { a: 'part', b: 'supplier', key: 'primary_supplier_id' },
  { a: 'supplier', b: 'meridian', key: 'duns' },
  { a: 'po', b: 'program', key: 'program_id' },
];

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

const ENTITIES = '10 entities · 12 relationships from Unity Catalog';

export const SCRIPTS: Record<Intent, Script> = {
  impact: {
    routing: 'Opening a governed conversation',
    entitiesLine: ENTITIES,
    path: ['supplier', 'po', 'part', 'wo', 'assembly', 'milestone', 'program'],
    legend: 'Supplier → PO → Part → Work order → Milestone',
    resolved: 'Corvane · IMU-T7 · PO 4501-22817 · Lot 1 milestone',
    subqueries: [
      { title: 'Revised ship date', tables: 'PO lines', rows: 1 },
      { title: 'Critical path to Lot 1', tables: 'Schedule', rows: 7 },
      { title: 'Lot 1 completion by scenario', tables: 'Milestone impact' },
    ],
    note: 'The IMU is on the critical path. A 6-week slip uses up all 23 days of float.',
    synth: 'Summarizing impact',
  },
  equivalents: {
    routing: 'Searching all 6 programs',
    entitiesLine: ENTITIES,
    path: ['part', 'document', 'inventory', 'program', 'supplier'],
    legend: 'Part → Documents · Inventory → Program',
    resolved: 'IMU-T7 · NSN 6605-01-734-2218 · drawing 7731-IMU-04',
    subqueries: [
      { title: 'NSN and drawing cross-reference', tables: 'Parts · Documents', rows: 4 },
      { title: 'Datasheet spec comparison', tables: 'Spec extracts', rows: 48 },
      { title: 'Matches with stock on hand', tables: 'Equivalence · Inventory' },
    ],
    note: 'TALON-SR lists this unit as a "NAV UNIT" under another part number, so keyword search missed it.',
    synth: 'Summarizing matches',
  },
  compare: {
    routing: 'Joining Meridian Risk data (Open Sharing)',
    entitiesLine: ENTITIES,
    path: ['supplier', 'po', 'program', 'meridian'],
    legend: 'Supplier → PO → Program · Meridian Risk',
    resolved: 'Corvane Navigation · Brightwater Inertial',
    subqueries: [
      { title: 'Delivery and quality history', tables: 'PO lines · Escapes', rows: 2 },
      { title: 'Programs supported', tables: 'PO lines', rows: 2 },
      { title: 'Size and financial stress', tables: 'Meridian (Open Sharing)' },
    ],
    note: "Corvane's on-time delivery fell 35 points this year.",
    synth: 'Summarizing comparison',
  },
  generic: {
    routing: 'Opening a governed conversation',
    entitiesLine: ENTITIES,
    path: ['program', 'part', 'supplier'],
    legend: '',
    resolved: 'Matched to the program ontology',
    subqueries: [{ title: 'Governed query', tables: 'Unity Catalog' }],
    note: '',
    synth: 'Summarizing answer',
  },
};

export const SAMPLE_QUESTIONS: Record<Exclude<Intent, 'generic'>, string> = {
  impact: 'How does the Corvane IMU delay affect our Lot 1 milestone?',
  equivalents: 'Find form-fit-function equivalents of IMU-T7 anywhere in the company using datasheets, NSN, and qualification records.',
  compare: 'Compare Corvane and Brightwater: on-time delivery last 24 months, quality escapes, company size, how many HDS programs they support, and financial stress.',
};

export const DEMO_TODAY = new Date('2026-12-03T09:00:00');
export const AWARD_DATE = new Date('2027-01-18T12:00:00');

export const LOT1_DUE = new Date('2027-01-29T12:00:00');
/** Projected Lot 1 completion per scenario (matches milestone_impact). */
export const LOT1_PROJECTED = { baseline: new Date('2027-01-06T12:00:00'), delayed: new Date('2027-02-17T12:00:00'), recovered: new Date('2026-12-28T12:00:00') } as const;
