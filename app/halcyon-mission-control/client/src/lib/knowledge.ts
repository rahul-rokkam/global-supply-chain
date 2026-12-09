// Business-knowledge layer for the Genie "Knowledge used" popup (B10). Definitions, owners, tags, table comments and
// metric-view measures are read from Unity Catalog: the glossary table, information_schema comments and tags, and the
// metric view definitions (config/queries.src/knowledge_*.sql). This file only decides which of them are relevant to a
// question (presentation): the term patterns, the intents each term and view belongs to, and the default tables.
import { useAnalyticsQuery } from '@databricks/appkit-ui/react';
import { useMemo } from 'react';
import type { Intent } from './demo';

export interface Term { term: string; definition: string; mapsTo: string }
export interface MetricView { name: string; fqn: string; owner: string; measures: { name: string; expr: string }[]; dimensions: string[] }
export interface TableMeta { name: string; comment: string; owner: string; tags: string[] }
export interface Knowledge { terms: Term[]; views: MetricView[]; tables: TableMeta[]; tablesFromSql: boolean }

/** Which glossary terms a question mentions, and which intents they belong to (keys are glossary.term). */
const TERM_MATCH: Record<string, { match: RegExp; intents: Intent[] }> = {
  'Lot 1': { match: /lot\s*1/i, intents: ['impact'] },
  Milestone: { match: /milestone/i, intents: ['impact'] },
  'Slip / delay': { match: /delay|slip|late/i, intents: ['impact'] },
  Float: { match: /float|margin/i, intents: ['impact'] },
  IMU: { match: /\bimu\b/i, intents: ['impact', 'equivalents', 'compare'] },
  'Form-fit-function equivalent': { match: /form[- ]fit|equivalent|interchangeab|alternate/i, intents: ['equivalents'] },
  NSN: { match: /\bnsn\b|stock number/i, intents: ['equivalents'] },
  'Qualification record': { match: /qualif/i, intents: ['equivalents'] },
  'Match score': { match: /match|score/i, intents: ['equivalents'] },
  'On-time delivery (OTD)': { match: /on[- ]time|otd/i, intents: ['compare'] },
  'Quality escape': { match: /escape|quality/i, intents: ['compare'] },
  'Financial stress': { match: /financial|stress/i, intents: ['compare'] },
  'HDS programs': { match: /\bhds\b|programs/i, intents: ['compare'] },
};
const VIEW_INTENTS: Record<string, Intent[]> = {
  mv_milestone_readiness: ['impact', 'generic'],
  mv_inventory_availability: ['equivalents'],
  mv_supplier_performance: ['compare'],
};
const DEFAULT_TABLES: Record<Intent, string[]> = {
  impact: ['supplier_emails', 'work_orders', 'milestones', 'milestone_impact'],
  equivalents: ['parts_master', 'documents', 'part_spec_extract', 'part_equivalence_evidence', 'inventory_index'],
  compare: ['po_lines', 'quality_escapes', 'suppliers', 'meridian_supplier_financial_risk', 'meridian_firmographics'],
  generic: ['programs', 'parts_master', 'suppliers'],
};

/** Terms, metric views and tables behind one answer, from Unity Catalog. Tables come from Genie's SQL when it ran any. */
export function useKnowledge(question: string, intent: Intent, sql: string[]): Knowledge | null {
  const g = useAnalyticsQuery('knowledge_glossary', {});
  const t = useAnalyticsQuery('knowledge_tables', {});
  const m = useAnalyticsQuery('knowledge_metric_views', {});
  return useMemo(() => {
    if (!g.data || !t.data || !m.data) return null;
    const all = g.data.map((r) => ({ term: r.term, definition: r.definition, mapsTo: r.maps_to }));
    let terms = all.filter((x) => TERM_MATCH[x.term]?.match.test(question));
    if (terms.length === 0) terms = all.filter((x) => TERM_MATCH[x.term]?.intents.includes(intent)).slice(0, 4);
    const byView = new Map<string, MetricView>();
    for (const r of m.data) {
      if (!VIEW_INTENTS[r.name]?.includes(intent)) continue;
      const mv: MetricView = byView.get(r.name) ?? { name: r.name, fqn: r.fqn, owner: r.owner, measures: [], dimensions: [] };
      if (r.kind === 'measure') mv.measures.push({ name: r.field, expr: r.expr });
      else mv.dimensions.push(r.field);
      byView.set(r.name, mv);
    }
    const meta = new Map(t.data.map((r) => [r.table_name, r]));
    const found = new Set<string>();
    for (const q of sql) for (const x of q.matchAll(/halcyon_scm(?:_v2)?`?\.`?([a-z0-9_]+)/gi)) found.add(x[1].toLowerCase());
    const tablesFromSql = found.size > 0;
    const names = tablesFromSql ? [...found] : DEFAULT_TABLES[intent];
    const tables = names.map((name) => {
      const r = meta.get(name);
      return { name, comment: r?.comment ?? '', owner: r?.owner ?? '', tags: r?.tags ? r.tags.split(' · ') : [] };
    });
    return { terms, views: [...byView.values()], tables, tablesFromSql };
  }, [g.data, t.data, m.data, question, intent, sql]);
}
