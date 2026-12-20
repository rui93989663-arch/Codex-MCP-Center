import assert from 'node:assert/strict';
import { existsSync, mkdtempSync, mkdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import http from 'node:http';
import { tmpdir } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import vm from 'node:vm';

import plugin, { PythonMcpBridge, checkRouteAdmission, createHandler, resolveCoreDir } from '../lib/index.js';
import { verifyCoreInSync } from '../scripts/sync-core.mjs';

const __dirname = dirname(fileURLToPath(import.meta.url));
const pkgRoot = resolve(__dirname, '..');

// 1. Validate DSH bundle manifest & files
const pkg = JSON.parse(readFileSync(join(pkgRoot, 'package.json'), 'utf8'));
assert.equal(pkg.name, 'dsh-mcp-ecosystem-hub');
assert.equal(pkg.engines?.dsh, '>=0.2.3-0 <0.4.0-0');
assert.equal(pkg.peerDependencies?.['@deepseek-ai/dsh'], '>=0.2.3-0 <0.4.0-0');
assert.equal(pkg.dsh?.bundle?.patch, './cordis.patch.yml');
assert.equal(pkg.dsh?.client?.platform, 'web');
assert.equal(pkg.exports?.['./client'], './lib/client.js');
assert.equal(pkg.exports?.['./cordis.patch.yml'], './cordis.patch.yml');
assert.deepEqual(pkg.dependencies, {});
assert(pkg.keywords.includes('dsh-plugin'));
assert(existsSync(join(pkgRoot, 'cordis.patch.yml')));
assert(existsSync(join(pkgRoot, 'icon.svg')));
assert(existsSync(join(pkgRoot, 'icon.png')));

const patchText = readFileSync(join(pkgRoot, 'cordis.patch.yml'), 'utf8');
assert(patchText.includes('id: mcp-ecosystem-hub'));
assert(patchText.includes('name: dsh-mcp-ecosystem-hub'));

// 2. Verify bundled core/ is byte-identical to repo root
const diffs = verifyCoreInSync();
assert.deepEqual(diffs, [], `Core files out of sync: ${diffs.join('; ')}`);

// 3. Verify Cordis host plugin export shape & explicit auth:'required' route registration
assert.equal(plugin.name, 'dsh-mcp-ecosystem-hub');
assert.deepEqual(plugin.inject, ['webServer']);
assert.equal(typeof plugin.apply, 'function');
{
  const regCalls = [];
  let disposed = false;
  const mockHostCtx = {
    get: () => null,
    webServer: {
      register(spec) {
        regCalls.push(spec);
        return () => { disposed = true; };
      },
    },
    effect(fn) {
      const cleanup = fn();
      if (typeof cleanup === 'function') cleanup();
    },
  };
  plugin.apply(mockHostCtx);
  assert.equal(regCalls.length, 1);
  assert.equal(regCalls[0].kind, 'prefix');
  assert.equal(regCalls[0].path, '/mcp-ecosystem-hub');
  assert.equal(regCalls[0].auth, 'required');
  assert.equal(disposed, true);
}

// 3b. Verify DSH host route admission (connection.admit / requestRejection / fail-closed / Host & Origin & Sec-Fetch-Site)
{
  const okReq = {
    socket: { remoteAddress: '127.0.0.1' },
    headers: { host: '127.0.0.1:8080', origin: 'http://127.0.0.1:8080', 'sec-fetch-site': 'same-origin' },
  };
  assert.equal(await checkRouteAdmission(okReq, () => ({ admit: () => ({ peer: { id: 'owner' } }) })), null);
  assert.equal((await checkRouteAdmission(okReq, () => ({ admit: () => ({ rejection: 401 }) }))).status, 401);
  assert.equal((await checkRouteAdmission(okReq, () => ({ admit: () => ({ rejection: 403 }) }))).status, 403);
  assert.equal((await checkRouteAdmission(okReq, () => ({ admit: () => { throw new Error('boom'); } }))).status, 403);
  assert.equal(await checkRouteAdmission(okReq, () => ({ requestRejection: () => undefined })), null);
  assert.equal((await checkRouteAdmission(okReq, () => ({ requestRejection: () => 401 }))).status, 401);
  assert.equal((await checkRouteAdmission(okReq, () => ({ requestRejection: () => { throw new Error('boom'); } }))).status, 403);
  assert.equal((await checkRouteAdmission({ socket: { remoteAddress: '10.0.0.5' }, headers: { host: '127.0.0.1:8080' } })).status, 403);
  assert.equal((await checkRouteAdmission({ socket: { remoteAddress: '127.0.0.1' }, headers: { host: 'evil.example' } })).status, 403);
  assert.equal((await checkRouteAdmission({ socket: { remoteAddress: '127.0.0.1' }, headers: { host: '127.0.0.1:8080', origin: 'https://evil.example' } })).status, 403);
  assert.equal((await checkRouteAdmission({ socket: { remoteAddress: '127.0.0.1' }, headers: { host: '127.0.0.1:8080', 'sec-fetch-site': 'cross-site' } })).status, 403);
}

// 4. End-to-end loopback HTTP bridge test against real bundled Python server.py in isolated temp HOME
const tempHome = mkdtempSync(join(tmpdir(), 'dsh-meh-test-'));
try {
  mkdirSync(join(tempHome, '.codex'), { recursive: true });
  writeFileSync(join(tempHome, '.codex', 'config.toml'), '', 'utf8');
  mkdirSync(join(tempHome, '.dsh', 'skills', 'demo-skill'), { recursive: true });
  writeFileSync(
    join(tempHome, '.dsh', 'skills', 'demo-skill', 'SKILL.md'),
    '---\nname: Demo Skill\ndescription: Smoke test skill\n---\n',
    'utf8',
  );

  const coreDir = resolveCoreDir();
  assert(coreDir.endsWith('core'), `Expected bundled core dir, got ${coreDir}`);

  const bridge = new PythonMcpBridge({
    coreDir,
    env: {
      HOME: tempHome,
      USERPROFILE: tempHome,
      CODEX_HOME: join(tempHome, '.codex'),
      MCP_CENTER_HOME: join(tempHome, '.codex', 'mcp-center'),
    },
  });
  const handler = createHandler(bridge, pkg.version);
  const server = http.createServer(handler);
  await new Promise((res) => server.listen(0, '127.0.0.1', res));
  const { port } = server.address();
  const baseUrl = `http://127.0.0.1:${port}/mcp-ecosystem-hub`;

  try {
    // Health endpoint
    const hRes = await fetch(`${baseUrl}/health`);
    assert.equal(hRes.status, 200);
    const health = await hRes.json();
    assert.equal(health.ok, true);
    assert.equal(health.version, pkg.version);
    assert.equal(health.coreReady, true);

    // App HTML endpoint
    const appRes = await fetch(`${baseUrl}/app`);
    assert.equal(appRes.status, 200);
    assert.equal(appRes.headers.get('x-frame-options'), 'SAMEORIGIN');
    const html = await appRes.text();
    assert(html.includes('MCP 管理中心'));
    assert(html.includes(`v${pkg.version}`));
    assert(html.includes('id="eco"'));
    assert(html.includes('MCP &amp; Skills 中枢'));
    for (const id of ['workspaceSwitch', 'wsMcp', 'wsSkills', 'wsEco', 'mcpWorkspace', 'skillsWorkspace', 'skillsBody', 'skillsRefresh']) {
      assert(html.includes('id="' + id + '"'));
    }
    assert(html.includes('<section id="eco"'));
    assert(!html.includes('<dialog id="eco"') && !html.includes('ecoClose'));
    assert.equal((html.match(/<dialog /g) || []).length, 4);
    assert(html.includes('ecoSkillQ'));
    assert(html.includes('id="skillMetaDlg"'));
    assert(html.includes('skill-sync-batch'));
    assert(html.includes('id="palette"'));

    // RPC ui/initialize
    const initRes = await fetch(`${baseUrl}/rpc`, {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ jsonrpc: '2.0', id: 1, method: 'ui/initialize', params: {} }),
    });
    assert.equal(initRes.status, 200);
    const initJson = await initRes.json();
    assert.equal(initJson.id, 1);
    assert.equal(initJson.result.hostInfo.name, 'dsh-mcp-ecosystem-hub');

    // RPC tools/call center_doctor {key: "ecosystem"}
    const ecoRes = await fetch(`${baseUrl}/rpc`, {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({
        jsonrpc: '2.0',
        id: 2,
        method: 'tools/call',
        params: { name: 'center_doctor', arguments: { key: 'ecosystem' } },
      }),
    });
    assert.equal(ecoRes.status, 200);
    const ecoJson = await ecoRes.json();
    assert.equal(ecoJson.id, 2);
    const ecoData = ecoJson.result.structuredContent;
    assert.equal(ecoData.schema, 'mcp-center-ecosystem/v1');
    assert(ecoData.skills.some((s) => s.name === 'demo-skill'));

    // Disallowed RPC method rejected with 400
    const badRes = await fetch(`${baseUrl}/rpc`, {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ jsonrpc: '2.0', id: 3, method: 'resources/read', params: {} }),
    });
    assert.equal(badRes.status, 400);

    // Non-loopback rejection test
    let nonLoopbackStatus = 0;
    await handler(
      { url: '/mcp-ecosystem-hub/health', method: 'GET', socket: { remoteAddress: '10.0.0.5' } },
      {
        writeHead(code) { nonLoopbackStatus = code; },
        end() {},
      },
    );
    assert.equal(nonLoopbackStatus, 403);
  } finally {
    bridge.dispose();
    await new Promise((res) => server.close(res));
  }
} finally {
  rmSync(tempHome, { recursive: true, force: true });
}

// 5. Verify lib/client.js loads cleanly via DSH lazy-CJS module loader and registers settings.section
const clientCode = readFileSync(join(pkgRoot, 'lib', 'client.js'), 'utf8');
let loadedDef = null;
const sandbox = {
  window: {
    __ModuleLoader__: {
      load(def) { loadedDef = def; },
    },
  },
  document: undefined,
  console,
};
vm.runInNewContext(clientCode, sandbox);
assert(loadedDef && loadedDef.id === 'dsh-mcp-ecosystem-hub');
const clientExports = loadedDef.factory((mod) => {
  assert.equal(mod, 'react');
  return {
    createElement: (type, props, ...children) => ({ type, props, children }),
    useEffect: () => {},
    useRef: (v) => ({ current: v }),
    useState: (v) => [v, () => {}],
  };
});
assert.equal(clientExports.name, 'dsh-mcp-ecosystem-hub');
assert.deepEqual([...clientExports.inject], ['slots']);
const registered = [];
const mockCtx = {
  get: () => undefined,
  effect: (fn) => fn(),
  slots: {
    inject: (_name, fn) => fn(),
    register: (meta, comp) => { registered.push({ meta, comp }); return () => {}; },
  },
};
clientExports.apply(mockCtx);
assert(registered.some((r) => r.meta.name === 'settings.section' && r.meta.id === 'mcp-ecosystem-hub'));
assert(registered.some((r) => r.meta.name === 'settings.section.icon' && r.meta.id === 'mcp-ecosystem-hub'));

console.log('dsh-mcp-ecosystem-hub test suite OK');
