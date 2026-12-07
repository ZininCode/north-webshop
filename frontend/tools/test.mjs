import { build } from 'esbuild';
import { mkdir } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import { spawnSync } from 'node:child_process';

const output = fileURLToPath(new URL('../../.tools/frontend-tests/', import.meta.url));
await mkdir(output, { recursive: true });
const entry = fileURLToPath(new URL('../test/catalogue.test.jsx', import.meta.url));
const file = output + 'catalogue.test.mjs';
await build({
  entryPoints: [entry],
  outfile: file,
  bundle: true,
  platform: 'node',
  format: 'esm',
  jsx: 'automatic',
  packages: 'bundle',
  // React's Node server renderer uses require for builtins; createRequire supports those in ESM.
  banner: {
    js: "import { createRequire } from 'node:module'; const require = createRequire(import.meta.url);",
  },
});
const result = spawnSync(process.execPath, ['--test', '--experimental-test-isolation=none', file], {
  stdio: 'inherit',
});
if (result.error) throw result.error;
process.exitCode = result.status ?? 1;
