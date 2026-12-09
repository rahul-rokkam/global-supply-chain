import { useAnalyticsQuery, type QueryRegistry } from '@databricks/appkit-ui/react';
import { createContext, useContext, useMemo, type ReactNode } from 'react';

/**
 * Every number the demo states, read once from the computed backend (config/queries.src/demo_facts.sql).
 * Components read these instead of typed-in constants (B10). While loading, values render as a neutral "…".
 */
export type Facts = QueryRegistry['demo_facts']['result'][number];

interface FactsCtx {
  f: Facts | null;
  /** Ontology counts from ontology_entities / ontology_relationships. */
  onto: { entities: number; relationships: number } | null;
  ontology: QueryRegistry['ontology']['result'] | null;
  loading: boolean;
  error: string | null;
}

const Ctx = createContext<FactsCtx>({ f: null, onto: null, ontology: null, loading: true, error: null });

export function FactsProvider({ children }: { children: ReactNode }) {
  const q = useAnalyticsQuery('demo_facts', {});
  const o = useAnalyticsQuery('ontology', {});
  const value = useMemo<FactsCtx>(() => {
    const ontology = o.data ?? null;
    const onto = ontology
      ? { entities: ontology.filter((r) => r.kind === 'entity').length, relationships: ontology.filter((r) => r.kind === 'relationship').length }
      : null;
    const raw = q.data?.[0];
    // JSON rows carry numbers and booleans as strings; coerce once here so callers can compare and compute.
    const f = raw
      ? (Object.fromEntries(Object.entries(raw).map(([k, x]) => [k,
          typeof x === 'string' && /^-?\d+(\.\d+)?$/.test(x) ? Number(x) : x === 'true' ? true : x === 'false' ? false : x])) as Facts)
      : null;
    return { f, onto, ontology, loading: q.loading, error: q.error ? String(q.error) : null };
  }, [q.data, q.loading, q.error, o.data]);
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useFacts() {
  return useContext(Ctx);
}

export const PENDING = '…';

/** A date string (YYYY-MM-DD) as a local noon Date, so day arithmetic never crosses a time zone boundary. */
export function day(iso: string | null | undefined): Date | null {
  return iso ? new Date(`${iso.slice(0, 10)}T12:00:00`) : null;
}

/** "29 Jan" */
export function dm(iso: string | null | undefined): string {
  const d = day(iso);
  return d ? d.toLocaleDateString('en-GB', { day: 'numeric', month: 'short' }) : PENDING;
}

/** "Aug 2027" */
export function my(iso: string | null | undefined): string {
  const d = day(iso);
  return d ? d.toLocaleDateString('en-US', { month: 'short', year: 'numeric' }) : PENDING;
}

/** A value, or "…" while the facts load. */
export function v(x: string | number | boolean | null | undefined): string {
  return x === null || x === undefined ? PENDING : String(x);
}
