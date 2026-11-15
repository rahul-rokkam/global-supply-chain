// MOCK governance layer. In production these are Unity Catalog ABAC policies (governed tags +
// row filters + column masks) enforced for the signed-in user; Genie runs on-behalf-of the user.
// For the demo, the app applies the same rules client-side so the story is deterministic.

export const PERSONA = {
  name: 'Alex Morgan',
  initials: 'AM',
  role: 'Program Manager',
  program: 'VANGUARD-GPI',
  email: 'alex.morgan@halcyon-defense.example',
  groups: ['pm_vanguard_gpi', 'hds_supply_chain_readers', 'itar_us_persons'],
};

export interface Policy {
  id: string;
  kind: 'Row filter' | 'Column mask' | 'ABAC tag';
  name: string;
  appliesTo: string;
  rule: string;
}

export const POLICIES: Policy[] = [
  {
    id: 'rf_program_boundary',
    kind: 'Row filter',
    name: 'program_boundary',
    appliesTo: 'inventory_index, po_lines',
    rule: "Rows owned by other programs are visible only when transferable = TRUE (stock not needed within 120 days).",
  },
  {
    id: 'cm_cross_program_cost',
    kind: 'Column mask',
    name: 'mask_cross_program_commercials',
    appliesTo: 'unit_cost_usd, allocated_wo, need_date',
    rule: "Masked unless current user is in the owning program's group (pm_<program>).",
  },
  {
    id: 'tag_itar',
    kind: 'ABAC tag',
    name: 'export_control = ITAR',
    appliesTo: 'parts_master, documents',
    rule: 'Visible only to members of itar_us_persons. Datasheets carry the tag.',
  },
];

export const MASKED_COLUMNS = new Set(['unit_cost_usd', 'allocated_wo', 'need_date', 'unit_cost', 'unit_price_usd']);

/** True if a value in this row should be masked for the current persona. */
export function isMasked(column: string, owningProgram: string | null | undefined): boolean {
  if (!MASKED_COLUMNS.has(column)) return false;
  return !!owningProgram && owningProgram !== PERSONA.program;
}

export const MASK_TEXT = 'masked';

/** SQL booleans can arrive as strings over the wire. */
export const yes = (v: unknown) => v === true || v === 'true';
