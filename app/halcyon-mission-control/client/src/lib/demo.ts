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

const ENTITIES = '10 program entities · 12 relationships · from 28 Unity Catalog constraints';

export const SCRIPTS: Record<Intent, Script> = {
  impact: {
    routing: 'Routing to the VANGUARD-GPI Supply Chain agent · opening a governed conversation',
    entitiesLine: ENTITIES,
    path: ['supplier', 'po', 'part', 'wo', 'assembly', 'milestone', 'program'],
    legend: '— foreign key · TALON-SR commercials: masked by policy',
    resolved: 'Corvane Navigation · IMU-T7 (VGP-IMU-T7) · PO 4501-22817 · WO-VGP-GS-0412 · Lot 1 milestone MS-VGP-L1',
    subqueries: [
      { title: 'Revised ship date from supplier notice', tables: 'Supplier emails · PO lines', rows: 1 },
      { title: 'Work orders consuming IMU-T7', tables: 'Work orders · Materials', rows: 2 },
      { title: 'Critical path to Lot 1', tables: 'Schedule dependencies', rows: 7 },
      { title: 'Lot 1 completion by supply scenario', tables: 'Milestone impact' },
    ],
    note: 'IMU-T7 feeds only the Guidance Section build, which sits on the Lot 1 critical path with 23 days of float. A 42-day slip consumes all of it, so I am projecting completion against the 29 January milestone next.',
    synth: 'Synthesizing program impact',
  },
  equivalents: {
    routing: 'Routing to the VANGUARD-GPI Supply Chain agent · enterprise scope (all 6 programs)',
    entitiesLine: ENTITIES,
    path: ['part', 'document', 'inventory', 'program', 'supplier'],
    legend: '— foreign key · Documents: ai_parse_document + ai_extract · cross-program rows: row filter applied',
    resolved: 'IMU-T7 · NSN 6605-01-734-2218 · SCD 7731-IMU-04 · QTP-IMU-118 · 6 programs · 1,347 stock records',
    subqueries: [
      { title: 'Keyword match on part number & nomenclature', tables: 'Inventory index', rows: 0 },
      { title: 'NSN cross-reference', tables: 'Parts master', rows: 2 },
      { title: 'SCD & qualification refs in PO text, FAIs, ECNs', tables: 'Documents · PO lines', rows: 4 },
      { title: 'Datasheet spec similarity (12 attributes)', tables: 'Spec extracts', rows: 48 },
      { title: 'Ranked equivalents with stock on hand', tables: 'Part equivalence · Inventory' },
    ],
    note: 'Keyword search finds nothing because TALON-SR catalogued this unit as a "NAV UNIT" under a Brightwater part number. Its NSN and the SCD cited in its PO text both match IMU-T7, so I am checking specs and qualification records next.',
    synth: 'Synthesizing equivalence evidence',
  },
  compare: {
    routing: 'Routing to the VANGUARD-GPI Supply Chain agent · joining Meridian Risk (Open Sharing)',
    entitiesLine: ENTITIES,
    path: ['supplier', 'po', 'program', 'meridian'],
    legend: '— foreign key · Meridian Risk Intelligence via Open Sharing (Databricks Marketplace)',
    resolved: 'Corvane Navigation (SUP-0117) · Brightwater Inertial (SUP-0042) · 24-month window · DUNS match to Meridian',
    subqueries: [
      { title: 'On-time delivery, 24 and 12 months', tables: 'PO lines · Supplier performance metric', rows: 2 },
      { title: 'Quality escapes', tables: 'Quality escapes', rows: 2 },
      { title: 'HDS programs supported', tables: 'PO lines · Programs', rows: 2 },
      { title: 'Firmographics and financial stress', tables: 'Meridian (Open Sharing)' },
    ],
    note: "Corvane's on-time delivery fell 35 points in a year, and Meridian flags its finances as deteriorating. Pulling Brightwater's footprint across HDS programs to compare.",
    synth: 'Synthesizing supplier assessment',
  },
  generic: {
    routing: 'Routing to the VANGUARD-GPI Supply Chain agent · opening a governed conversation',
    entitiesLine: ENTITIES,
    path: ['program', 'part', 'supplier'],
    legend: '— foreign key',
    resolved: 'Resolved from the question against the VANGUARD-GPI ontology',
    subqueries: [{ title: 'Governed query', tables: 'Unity Catalog' }],
    note: '',
    synth: 'Synthesizing answer',
  },
};

export const SAMPLE_QUESTIONS: Record<Exclude<Intent, 'generic'>, string> = {
  impact: 'How does the Corvane IMU delay affect our Lot 1 milestone?',
  equivalents: 'Find form-fit-function equivalents of IMU-T7 anywhere in the company using datasheets, NSN, and qualification records.',
  compare: 'Compare Corvane and Brightwater: on-time delivery last 24 months, quality escapes, company size, how many HDS programs they support, and financial stress.',
};

export const DEMO_TODAY = new Date('2026-12-03T09:00:00');
export const AWARD_DATE = new Date('2027-01-18T12:00:00');
