// MOCK business-knowledge layer for the Genie "Knowledge used" popup. In production these come from
// Unity Catalog: the business glossary (governed terms linked to columns), table/column comments and
// tags, and Unity Catalog metric views. Table names are real; definitions and owners are illustrative.
import type { Intent } from './demo';

export interface Term { term: string; match: RegExp; definition: string; mapsTo: string; intents: Intent[] }
export interface MetricView { name: string; owner: string; measures: { name: string; expr: string }[]; dimensions: string[]; intents: Intent[] }
export interface TableMeta { name: string; comment: string; owner: string; tags: string[] }

export const SCHEMA = 'rahul_rokkam.halcyon_scm';

export const GLOSSARY: Term[] = [
  { term: 'Lot 1', match: /lot\s*1/i, definition: 'First production lot: 6 interceptors for flight qualification. Milestone MS-VGP-L1, due 29 Jan 2027.', mapsTo: 'milestones.milestone_id', intents: ['impact'] },
  { term: 'Milestone', match: /milestone/i, definition: 'A contract event with a fixed due date that counts in source selection. Met only if every assembly is complete.', mapsTo: 'milestones', intents: ['impact'] },
  { term: 'Slip / delay', match: /delay|slip|late/i, definition: "Days between the supplier's revised ship date and the committed promise date.", mapsTo: 'po_lines.promise_date', intents: ['impact'] },
  { term: 'Float', match: /float|margin/i, definition: 'Schedule margin: days an item can slip before the milestone moves.', mapsTo: 'milestone_impact.schedule_margin_days', intents: ['impact'] },
  { term: 'IMU', match: /\bimu\b/i, definition: 'Inertial measurement unit, the navigation sensor. Halcyon part VGP-IMU-T7, single-source from Corvane.', mapsTo: 'parts_master.part_number', intents: ['impact', 'equivalents', 'compare'] },
  { term: 'Form-fit-function equivalent', match: /form[- ]fit|equivalent|interchangeab|alternate/i, definition: 'A part that fits, connects and performs the same, and is approved as an alternate on the source control drawing.', mapsTo: 'part_equivalence_evidence', intents: ['equivalents'] },
  { term: 'NSN', match: /\bnsn\b|stock number/i, definition: 'National Stock Number: the government ID that links the same item across part numbers.', mapsTo: 'parts_master.nsn', intents: ['equivalents'] },
  { term: 'Qualification record', match: /qualif/i, definition: 'Evidence that a part passed the environmental and performance tests the program requires.', mapsTo: 'documents (doc_type = QUAL)', intents: ['equivalents'] },
  { term: 'On-time delivery (OTD)', match: /on[- ]time|otd/i, definition: 'Share of PO lines received on or before the promise date.', mapsTo: 'metric view mv_supplier_performance.otd_pct', intents: ['compare'] },
  { term: 'Quality escape', match: /escape|quality/i, definition: 'A defect found after the part was accepted.', mapsTo: 'quality_escapes', intents: ['compare'] },
  { term: 'Financial stress', match: /financial|stress/i, definition: 'Meridian Risk class from 1 (low) to 5 (high), received through Open Sharing.', mapsTo: 'meridian_supplier_financial_risk.financial_stress_class', intents: ['compare'] },
  { term: 'HDS programs', match: /\bhds\b|programs/i, definition: 'Halcyon Defense Systems programs that buy from a supplier.', mapsTo: 'programs', intents: ['compare'] },
];

export const METRIC_VIEWS: MetricView[] = [
  {
    name: 'mv_milestone_readiness', owner: 'Program Controls', intents: ['impact', 'generic'],
    measures: [
      { name: 'days_late', expr: 'MAX(projected_completion - due_date)' },
      { name: 'schedule_margin_days', expr: 'MIN(due_date - projected_completion)' },
    ],
    dimensions: ['milestone', 'scenario'],
  },
  {
    name: 'mv_inventory_availability', owner: 'Enterprise Materials', intents: ['equivalents'],
    measures: [
      { name: 'transferable_qty', expr: 'SUM(qty_on_hand) FILTER (WHERE transferable)' },
      { name: 'programs_with_stock', expr: 'COUNT(DISTINCT program_id)' },
    ],
    dimensions: ['part', 'program', 'site'],
  },
  {
    name: 'mv_supplier_performance', owner: 'Supply Chain Analytics', intents: ['compare'],
    measures: [
      { name: 'otd_pct', expr: 'AVG(CASE WHEN receipt_date <= promise_date THEN 1 ELSE 0 END) * 100' },
      { name: 'avg_days_late', expr: 'AVG(GREATEST(receipt_date - promise_date, 0))' },
      { name: 'escapes_24m', expr: 'COUNT(escape_id) over the last 24 months' },
    ],
    dimensions: ['supplier', 'quarter'],
  },
];

const TABLES: Record<string, Omit<TableMeta, 'name'>> = {
  milestones: { comment: 'Contract milestones per program with due dates and source-selection weight.', owner: 'Program Controls', tags: ['certified'] },
  milestone_impact: { comment: 'Projected Lot 1 completion for each supply scenario.', owner: 'Program Controls', tags: ['certified'] },
  work_orders: { comment: 'Shop-floor work orders linking assemblies to the parts they consume.', owner: 'Manufacturing', tags: [] },
  po_lines: { comment: 'Purchase order lines from SAP with promise and receipt dates.', owner: 'Procurement', tags: ['certified', 'source: SAP'] },
  parts_master: { comment: 'Enterprise part master with NSN, drawing and sourcing attributes.', owner: 'Engineering', tags: ['certified', 'export_control = ITAR'] },
  part_spec_extract: { comment: 'Specs extracted from supplier datasheets by AI document parsing.', owner: 'Engineering', tags: ['AI-generated'] },
  part_equivalence_evidence: { comment: 'Evidence that two parts are interchangeable: NSN, drawing, spec and qualification matches.', owner: 'Engineering', tags: ['certified'] },
  inventory_index: { comment: 'On-hand stock across all programs and sites, with transferability.', owner: 'Enterprise Materials', tags: ['row filter: program_boundary'] },
  documents: { comment: 'Datasheets, drawings and qualification records stored in a UC volume.', owner: 'Engineering', tags: ['export_control = ITAR'] },
  suppliers: { comment: 'Supplier master with status and primary commodities.', owner: 'Procurement', tags: ['certified'] },
  quality_escapes: { comment: 'Defects found after acceptance, by supplier and part.', owner: 'Quality', tags: [] },
  meridian_supplier_financial_risk: { comment: 'Supplier financial stress scores from Meridian Risk.', owner: 'Meridian Risk (Open Sharing)', tags: ['external', 'Open Sharing'] },
  meridian_firmographics: { comment: 'Supplier size and ownership from Meridian Risk.', owner: 'Meridian Risk (Open Sharing)', tags: ['external', 'Open Sharing'] },
  programs: { comment: 'Halcyon programs and their owning groups.', owner: 'Program Controls', tags: ['certified'] },
};

const DEFAULT_TABLES: Record<Intent, string[]> = {
  impact: ['po_lines', 'work_orders', 'milestones', 'milestone_impact'],
  equivalents: ['parts_master', 'documents', 'part_spec_extract', 'part_equivalence_evidence', 'inventory_index'],
  compare: ['po_lines', 'quality_escapes', 'suppliers', 'meridian_supplier_financial_risk', 'meridian_firmographics'],
  generic: ['programs', 'parts_master', 'suppliers'],
};

export interface Knowledge { terms: Term[]; views: MetricView[]; tables: TableMeta[]; tablesFromSql: boolean }

/** Terms, metric views and tables behind one answer. Tables come from Genie's SQL when it ran any. */
export function knowledgeFor(question: string, intent: Intent, sql: string[]): Knowledge {
  let terms = GLOSSARY.filter((t) => t.match.test(question));
  if (terms.length === 0) terms = GLOSSARY.filter((t) => t.intents.includes(intent)).slice(0, 4);
  const views = METRIC_VIEWS.filter((v) => v.intents.includes(intent));
  const found = new Set<string>();
  for (const q of sql) for (const m of q.matchAll(/halcyon_scm`?\.`?([a-z0-9_]+)/gi)) found.add(m[1].toLowerCase());
  const tablesFromSql = found.size > 0;
  const names = tablesFromSql ? [...found] : DEFAULT_TABLES[intent];
  const tables = names.map((name) => ({ name, ...(TABLES[name] ?? { comment: 'Governed table in Unity Catalog.', owner: 'Halcyon data team', tags: [] }) }));
  return { terms, views, tables, tablesFromSql };
}
