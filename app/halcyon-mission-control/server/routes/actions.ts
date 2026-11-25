// Lakebase writeback: internal transfer POs, sourcing change requests (human review), Open Sharing grants, action log.
import { z } from 'zod';
import type { Application, Request } from 'express';

interface AppKitWithLakebase {
  lakebase: { query(text: string, params?: unknown[]): Promise<{ rows: Record<string, unknown>[] }> };
  server: { extend(fn: (app: Application) => void): void };
}

const DDL = [
  `CREATE SCHEMA IF NOT EXISTS app`,
  `CREATE TABLE IF NOT EXISTS app.transfer_orders (
     transfer_id     TEXT PRIMARY KEY,
     created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
     requested_by    TEXT NOT NULL,
     from_program    TEXT NOT NULL,
     to_program      TEXT NOT NULL,
     part_number     TEXT NOT NULL,
     supplier_part   TEXT,
     quantity        INT NOT NULL,
     need_by         DATE,
     charge_number   TEXT,
     justification   TEXT,
     approver        TEXT NOT NULL,
     status          TEXT NOT NULL DEFAULT 'pending_donor_approval',
     replenish_po    BOOLEAN NOT NULL DEFAULT true
   )`,
  `CREATE TABLE IF NOT EXISTS app.sourcing_change_requests (
     request_id      TEXT PRIMARY KEY,
     created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
     requested_by    TEXT NOT NULL,
     program_id      TEXT NOT NULL,
     part_number     TEXT NOT NULL,
     from_supplier   TEXT NOT NULL,
     to_supplier     TEXT NOT NULL,
     rationale       TEXT,
     evidence        JSONB,
     reviewer        TEXT NOT NULL,
     review_board    TEXT NOT NULL,
     review_due      DATE NOT NULL,
     status          TEXT NOT NULL DEFAULT 'pending_review',
     decision_at     TIMESTAMPTZ,
     decision_notes  TEXT
   )`,
  `CREATE TABLE IF NOT EXISTS app.po_moves (
     move_id         SERIAL PRIMARY KEY,
     created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
     request_id      TEXT NOT NULL,
     po_number       TEXT NOT NULL,
     part_number     TEXT NOT NULL,
     quantity        INT NOT NULL,
     from_supplier   TEXT NOT NULL,
     to_supplier     TEXT NOT NULL,
     to_part         TEXT,
     status          TEXT NOT NULL DEFAULT 'pending_review'
   )`,
  `CREATE TABLE IF NOT EXISTS app.data_shares (
     share_id        TEXT PRIMARY KEY,
     created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
     shared_by       TEXT NOT NULL,
     program_id      TEXT NOT NULL,
     recipient       TEXT NOT NULL,
     items           TEXT NOT NULL,
     mode            TEXT NOT NULL,
     expires_on      DATE NOT NULL,
     note            TEXT,
     status          TEXT NOT NULL DEFAULT 'active',
     revoked_at      TIMESTAMPTZ
   )`,
  `CREATE TABLE IF NOT EXISTS app.action_log (
     log_id          SERIAL PRIMARY KEY,
     created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
     actor           TEXT NOT NULL,
     action          TEXT NOT NULL,
     reference_id    TEXT,
     detail          TEXT
   )`,
];

const Transfer = z.object({
  fromProgram: z.string(),
  toProgram: z.string(),
  partNumber: z.string(),
  supplierPart: z.string().optional(),
  quantity: z.number().int().positive(),
  needBy: z.string().optional(),
  chargeNumber: z.string().optional(),
  justification: z.string().optional(),
  approver: z.string(),
  requestedBy: z.string().optional(),
});

const MoveOrders = z.object({
  programId: z.string(),
  orders: z.array(z.object({ poNumber: z.string(), partNumber: z.string(), quantity: z.number().int() })).min(1),
  fromSupplier: z.string(),
  toSupplier: z.string(),
  toPart: z.string().optional(),
  rationale: z.string().optional(),
  reviewer: z.string(),
  reviewBoard: z.string(),
  reviewDue: z.string(),
  requestedBy: z.string().optional(),
});

const Sourcing = z.object({
  programId: z.string(),
  partNumber: z.string(),
  fromSupplier: z.string(),
  toSupplier: z.string(),
  rationale: z.string().optional(),
  evidence: z.record(z.string(), z.unknown()).optional(),
  reviewer: z.string(),
  reviewBoard: z.string(),
  reviewDue: z.string(),
  requestedBy: z.string().optional(),
});

const Share = z.object({
  programId: z.string(),
  recipient: z.string(),
  items: z.array(z.string()).min(1),
  mode: z.enum(['live', 'snapshot']),
  expiresOn: z.string(),
  note: z.string().optional(),
  sharedBy: z.string().optional(),
});

function actor(req: Request, fallback?: string) {
  return req.header('x-forwarded-email') || fallback || 'alex.morgan@halcyon-defense.example';
}

function stamp(prefix: string) {
  // IDs carry the demo's storyline date (2026-12-03), not the wall clock.
  return `${prefix}-261203-${Math.floor(1000 + Math.random() * 9000)}`;
}

export async function setupActionRoutes(appkit: AppKitWithLakebase) {
  try {
    for (const stmt of DDL) await appkit.lakebase.query(stmt);
    console.log('[lakebase] app schema ready');
  } catch (err) {
    console.warn('[lakebase] setup failed:', (err as Error).message);
  }

  appkit.server.extend((app) => {
    // Database clock, so a browser session can show only the records it created (see ?since=).
    app.get('/api/actions/now', async (_req, res) => {
      try {
        const r = await appkit.lakebase.query('SELECT NOW() AS now');
        res.json({ now: r.rows[0].now });
      } catch (err) {
        res.status(500).json({ error: (err as Error).message });
      }
    });

    app.get('/api/actions', async (req, res) => {
      // Optional ?since=<timestamp>: only rows created at or after it. Without it, everything.
      const since = typeof req.query.since === 'string' && !Number.isNaN(Date.parse(req.query.since)) ? req.query.since : '-infinity';
      const q = (table: string, limit: number) =>
        appkit.lakebase.query(`SELECT * FROM ${table} WHERE created_at >= $1::timestamptz ORDER BY created_at DESC LIMIT ${limit}`, [since]);
      try {
        const [t, s, l, m, sh] = await Promise.all([
          q('app.transfer_orders', 50),
          q('app.sourcing_change_requests', 50),
          q('app.action_log', 100),
          q('app.po_moves', 100),
          q('app.data_shares', 50),
        ]);
        res.json({ transfers: t.rows, sourcing: s.rows, log: l.rows, moves: m.rows, shares: sh.rows });
      } catch (err) {
        res.status(500).json({ error: (err as Error).message });
      }
    });

    app.post('/api/actions/transfer', async (req, res) => {
      const p = Transfer.safeParse(req.body);
      if (!p.success) return void res.status(400).json({ error: p.error.message });
      const b = p.data;
      const id = stamp('ITO');
      const who = actor(req, b.requestedBy);
      try {
        const r = await appkit.lakebase.query(
          `INSERT INTO app.transfer_orders (transfer_id, requested_by, from_program, to_program, part_number, supplier_part, quantity, need_by, charge_number, justification, approver)
           VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11) RETURNING *`,
          [id, who, b.fromProgram, b.toProgram, b.partNumber, b.supplierPart ?? null, b.quantity, b.needBy ?? null, b.chargeNumber ?? null, b.justification ?? null, b.approver],
        );
        await appkit.lakebase.query(
          `INSERT INTO app.action_log (actor, action, reference_id, detail) VALUES ($1,$2,$3,$4)`,
          [who, 'Internal transfer PO created', id, `${b.quantity}x ${b.partNumber} ${b.fromProgram} -> ${b.toProgram}; routed to ${b.approver}`],
        );
        res.status(201).json(r.rows[0]);
      } catch (err) {
        res.status(500).json({ error: (err as Error).message });
      }
    });

    app.post('/api/actions/sourcing', async (req, res) => {
      const p = Sourcing.safeParse(req.body);
      if (!p.success) return void res.status(400).json({ error: p.error.message });
      const b = p.data;
      const id = stamp('SCR');
      const who = actor(req, b.requestedBy);
      try {
        const r = await appkit.lakebase.query(
          `INSERT INTO app.sourcing_change_requests (request_id, requested_by, program_id, part_number, from_supplier, to_supplier, rationale, evidence, reviewer, review_board, review_due)
           VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11) RETURNING *`,
          [id, who, b.programId, b.partNumber, b.fromSupplier, b.toSupplier, b.rationale ?? null, JSON.stringify(b.evidence ?? {}), b.reviewer, b.reviewBoard, b.reviewDue],
        );
        await appkit.lakebase.query(
          `INSERT INTO app.action_log (actor, action, reference_id, detail) VALUES ($1,$2,$3,$4)`,
          [who, 'Preferred-source change submitted for review', id, `${b.partNumber}: ${b.fromSupplier} -> ${b.toSupplier}; reviewer ${b.reviewer} (${b.reviewBoard})`],
        );
        res.status(201).json(r.rows[0]);
      } catch (err) {
        res.status(500).json({ error: (err as Error).message });
      }
    });

    // Move open orders to a new supplier: one sourcing change request (human review) + one row per PO.
    app.post('/api/actions/move-orders', async (req, res) => {
      const p = MoveOrders.safeParse(req.body);
      if (!p.success) return void res.status(400).json({ error: p.error.message });
      const b = p.data;
      const id = stamp('SCR');
      const who = actor(req, b.requestedBy);
      try {
        const r = await appkit.lakebase.query(
          `INSERT INTO app.sourcing_change_requests (request_id, requested_by, program_id, part_number, from_supplier, to_supplier, rationale, evidence, reviewer, review_board, review_due)
           VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11) RETURNING *`,
          [id, who, b.programId, [...new Set(b.orders.map((o) => o.partNumber))].join(', '), b.fromSupplier, b.toSupplier, b.rationale ?? null,
            JSON.stringify({ orders: b.orders }), b.reviewer, b.reviewBoard, b.reviewDue],
        );
        for (const o of b.orders) {
          await appkit.lakebase.query(
            `INSERT INTO app.po_moves (request_id, po_number, part_number, quantity, from_supplier, to_supplier, to_part) VALUES ($1,$2,$3,$4,$5,$6,$7)`,
            [id, o.poNumber, o.partNumber, o.quantity, b.fromSupplier, b.toSupplier, b.toPart ?? null],
          );
        }
        await appkit.lakebase.query(
          `INSERT INTO app.action_log (actor, action, reference_id, detail) VALUES ($1,$2,$3,$4)`,
          [who, 'Order move submitted for review', id, `${b.orders.length} PO(s) ${b.fromSupplier} -> ${b.toSupplier}; reviewer ${b.reviewer}`],
        );
        res.status(201).json(r.rows[0]);
      } catch (err) {
        res.status(500).json({ error: (err as Error).message });
      }
    });

    // Open Sharing: grant the program office read access to the chosen data products.
    app.post('/api/actions/share', async (req, res) => {
      const p = Share.safeParse(req.body);
      if (!p.success) return void res.status(400).json({ error: p.error.message });
      const b = p.data;
      const id = stamp('OSH');
      const who = actor(req, b.sharedBy);
      try {
        const r = await appkit.lakebase.query(
          `INSERT INTO app.data_shares (share_id, shared_by, program_id, recipient, items, mode, expires_on, note)
           VALUES ($1,$2,$3,$4,$5,$6,$7,$8) RETURNING *`,
          [id, who, b.programId, b.recipient, b.items.join('; '), b.mode, b.expiresOn, b.note ?? null],
        );
        await appkit.lakebase.query(
          `INSERT INTO app.action_log (actor, action, reference_id, detail) VALUES ($1,$2,$3,$4)`,
          [who, 'Delivery progress shared (Open Sharing)', id, `${b.items.length} items to ${b.recipient}; ${b.mode}; expires ${b.expiresOn}`],
        );
        res.status(201).json(r.rows[0]);
      } catch (err) {
        res.status(500).json({ error: (err as Error).message });
      }
    });

    app.post('/api/actions/share/:id/revoke', async (req, res) => {
      const who = actor(req);
      try {
        const r = await appkit.lakebase.query(
          `UPDATE app.data_shares SET status = 'revoked', revoked_at = NOW() WHERE share_id = $1 RETURNING *`,
          [req.params.id],
        );
        if (r.rows.length === 0) return void res.status(404).json({ error: 'Share not found' });
        await appkit.lakebase.query(
          `INSERT INTO app.action_log (actor, action, reference_id, detail) VALUES ($1,$2,$3,$4)`,
          [who, 'Share revoked', req.params.id, 'Recipient access removed'],
        );
        res.json(r.rows[0]);
      } catch (err) {
        res.status(500).json({ error: (err as Error).message });
      }
    });

    app.post('/api/actions/reset', async (_req, res) => {
      try {
        for (const t of ['app.transfer_orders', 'app.sourcing_change_requests', 'app.po_moves', 'app.data_shares', 'app.action_log']) await appkit.lakebase.query(`DELETE FROM ${t}`);
        res.json({ ok: true });
      } catch (err) {
        res.status(500).json({ error: (err as Error).message });
      }
    });
  });
}
