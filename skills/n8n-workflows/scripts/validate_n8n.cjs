// Strict check with n8n's own @n8n/workflow-sdk validateWorkflow (node parameter schemas, connections,
// hard-coded credentials, expressions). Needs an n8n install: N8N_HOME=<dir containing node_modules/n8n>.
// Usage: N8N_HOME=... node scripts/validate_n8n.cjs workflows/*.json
const path = require('path'); const fs = require('fs');
const home = process.env.N8N_HOME;
if (!home) { console.error('set N8N_HOME to a folder with node_modules/@n8n/workflow-sdk'); process.exit(2); }
const req = m => require(require.resolve(m, { paths: [home] }));
const sdk = req('@n8n/workflow-sdk');
const base = path.dirname(require.resolve('n8n-nodes-base/package.json', { paths: [home] }));
if (sdk.setSchemaBaseDirs) sdk.setSchemaBaseDirs([path.join(base, 'dist/node-definitions')]);
let bad = 0;
for (const f of process.argv.slice(2)) {
  const wf = JSON.parse(fs.readFileSync(f, 'utf8'));
  const r = sdk.validateWorkflow(wf, { validateSchema: true });
  const warns = r.warnings.filter(w => w.severity !== 'informational');
  console.log(`${!r.errors.length && !warns.length ? 'OK  ' : 'FAIL'} ${f}: ${r.errors.length} errors, ${warns.length} warnings`);
  for (const e of r.errors) console.log(`  E ${e.code} [${e.nodeName || ''}] ${e.message}`);
  for (const w of warns) console.log(`  W ${w.code} [${w.nodeName || ''}] ${w.message}`);
  if (r.errors.length || warns.length) bad++;
}
process.exit(bad ? 1 : 0);
