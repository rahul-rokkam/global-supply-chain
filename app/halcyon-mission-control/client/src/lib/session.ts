// Each page load is a fresh demo session: the Actions and Share pages show only records created
// after the app was loaded. Older records stay in Lakebase as the audit trail.
let since: Promise<string> | null = null;

/** Database time when this page load started (fetched once, reset by a browser refresh). */
export function sessionSince(): Promise<string> {
  since ??= fetch('/api/actions/now')
    .then(async (r) => {
      const j = (await r.json()) as { now?: string; error?: string };
      if (!r.ok || !j.now) throw new Error(j.error ?? 'Could not read server time');
      return j.now;
    })
    .catch((e: unknown) => { since = null; throw e; });
  return since;
}

/** Actions API URL scoped to this session. */
export async function actionsUrl(): Promise<string> {
  return `/api/actions?since=${encodeURIComponent(await sessionSince())}`;
}
