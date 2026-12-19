import { copyFileSync, mkdirSync, readFileSync, existsSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = dirname(fileURLToPath(import.meta.url));
const pkgRoot = resolve(__dirname, '..');
const repoRoot = resolve(pkgRoot, '..', '..');
const coreDir = join(pkgRoot, 'core');

export const CORE_FILES = [
  'server.py',
  'center.py',
  'updater.py',
  'library.py',
  'deploy.py',
  'community.py',
  'handshake.py',
  'doctor.py',
  'clients.py',
  'scenes.json',
  'recipes.json',
  'market.json',
  'catalog.json',
  'index.html',
];

export function syncCore() {
  mkdirSync(coreDir, { recursive: true });
  for (const file of CORE_FILES) {
    copyFileSync(join(repoRoot, file), join(coreDir, file));
  }
  if (existsSync(join(repoRoot, 'LICENSE'))) {
    copyFileSync(join(repoRoot, 'LICENSE'), join(pkgRoot, 'LICENSE'));
  }
  if (existsSync(join(repoRoot, 'docs', 'logo.svg'))) {
    copyFileSync(join(repoRoot, 'docs', 'logo.svg'), join(pkgRoot, 'icon.svg'));
  }
}

export function verifyCoreInSync() {
  const diffs = [];
  for (const file of CORE_FILES) {
    const a = join(repoRoot, file);
    const b = join(coreDir, file);
    if (!existsSync(b)) {
      diffs.push(`${file}: missing in packages/dsh-plugin/core`);
      continue;
    }
    const ba = readFileSync(a);
    const bb = readFileSync(b);
    if (!ba.equals(bb)) diffs.push(`${file}: out of sync with repo root`);
  }
  return diffs;
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  syncCore();
  console.log(`Synced ${CORE_FILES.length} core files into packages/dsh-plugin/core`);
}
