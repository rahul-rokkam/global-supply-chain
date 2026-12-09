// Governance as enforced by Unity Catalog (B08 option (b), wired in B10). Row filters and column masks run in the
// platform: app SQL runs as the app service principal with the persona's entitlements, and Genie runs on behalf of
// the signed-in user. The app no longer masks anything itself. It shows "masked" where UC returned NULL for a column
// that carries a UC column mask, and it reads the policy list from Unity Catalog (config/queries.src/governance_policies.sql).
import { useAnalyticsQuery } from '@databricks/appkit-ui/react';
import { useMemo } from 'react';

/** The demo persona: a row in the entitlements table (presentation label for the signed-in presenter). */
export const PERSONA = {
  name: 'Alex Morgan',
  initials: 'AM',
  role: 'Program Manager',
  program: 'VANGUARD-GPI',
  email: 'alex.morgan@halcyon-defense.example',
};

export interface Policy {
  id: string;
  kind: 'Row filter' | 'Column mask' | 'Tag';
  name: string;
  appliesTo: string;
  rule: string;
}

/** Policies in effect, grouped by policy function, as read from Unity Catalog. */
export function usePolicies(): { policies: Policy[]; maskedColumns: Set<string> } {
  const q = useAnalyticsQuery('governance_policies', {});
  return useMemo(() => {
    const rows = q.data ?? [];
    const byPolicy = new Map<string, Policy>();
    for (const r of rows) {
      const name = r.policy.split('.').pop() ?? r.policy;
      const p = byPolicy.get(name) ?? { id: name, kind: r.kind as Policy['kind'], name, appliesTo: '', rule: r.rule ?? '' };
      const target = r.kind === 'Row filter' ? r.table_name : `${r.table_name}.${r.target}`;
      p.appliesTo = p.appliesTo ? `${p.appliesTo}, ${target}` : target;
      byPolicy.set(name, p);
    }
    const maskedColumns = new Set(rows.filter((r) => r.kind === 'Column mask').map((r) => r.target));
    return { policies: [...byPolicy.values()], maskedColumns };
  }, [q.data]);
}

/** True when Unity Catalog masked this value: the column carries a UC mask and the platform returned NULL. */
export function isMasked(column: string, value: unknown, maskedColumns: Set<string>): boolean {
  return maskedColumns.has(column) && (value === null || value === undefined || value === '');
}

export const MASK_TEXT = 'masked';

/** SQL booleans can arrive as strings over the wire. */
export const yes = (v: unknown) => v === true || v === 'true';
