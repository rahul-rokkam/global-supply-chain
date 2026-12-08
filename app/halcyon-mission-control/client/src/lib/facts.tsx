import { useAnalyticsQuery, type QueryRegistry } from '@databricks/appkit-ui/react';
import { createContext, useContext, useMemo, type ReactNode } from 'react';

/**
 * Every number the demo states, read once from the computed backend (config/queries.src/demo_facts.sql).
 * Components read these instead of typed-in constants (B10). While loading, values render as a neutral "…".
 */
export type Facts = QueryRegistry['demo_facts']['result'][number];

interface FactsCtx {
  f: Facts | null;
  loading: boolean;
  error: string | null;
}

const Ctx = createContext<FactsCtx>({ f: null, loading: true, error: null });

export function FactsProvider({ children }: { children: ReactNode }) {
  const q = useAnalyticsQuery('demo_facts', {});
  const value = useMemo<FactsCtx>(
    () => ({ f: q.data?.[0] ?? null, loading: q.loading, error: q.error ? String(q.error) : null }),
    [q.data, q.loading, q.error],
  );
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
