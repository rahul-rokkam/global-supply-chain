// Renders config/queries.src/*.sql into config/queries/*.sql for the target in config/target-schema.json.
// The one setting for which schema the app reads (B10). Runs before dev, typegen and build.
import { readFileSync, readdirSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';

const root = new URL('..', import.meta.url).pathname;
const target = JSON.parse(readFileSync(join(root, 'config/target-schema.json'), 'utf8'));
for (const k of ['catalog', 'schema']) {
  if (!/^[a-z0-9_]+$/.test(target[k] ?? '')) throw new Error(`config/target-schema.json: invalid ${k}`);
}
const src = join(root, 'config/queries.src');
let n = 0;
for (const f of readdirSync(src).filter((x) => x.endsWith('.sql'))) {
  const sql = readFileSync(join(src, f), 'utf8').replaceAll('{{catalog}}', target.catalog).replaceAll('{{schema}}', target.schema);
  if (sql.includes('{{')) throw new Error(`${f}: unknown placeholder`);
  writeFileSync(join(root, 'config/queries', f), `-- GENERATED from config/queries.src/${f} for ${target.catalog}.${target.schema}. Edit the source.\n${sql}`);
  n += 1;
}
console.log(`[queries] rendered ${n} queries for ${target.catalog}.${target.schema}`);
