/**
 * dsh-mcp-ecosystem-hub — host half for DeepSeek Harness (Cordis).
 *
 * Mounts a loopback-only HTTP bridge on the harness `webServer` under
 * `/mcp-ecosystem-hub`, launching the bundled stdlib-only Python MCP Center
 * engine (`core/server.py`) lazily on demand and cleaning it up on plugin
 * dispose. Zero third-party npm dependencies and zero native build scripts.
 */

import { spawn } from 'node:child_process';
import { existsSync, readFileSync } from 'node:fs';
import { dirname, join, resolve as resolvePath } from 'node:path';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);
const PKG_ROOT = resolvePath(__dirname, '..');

export const name = 'dsh-mcp-ecosystem-hub';
export const inject = ['webServer'];

const API_PREFIX = '/mcp-ecosystem-hub';
const MAX_BODY_BYTES = 2 * 1024 * 1024;
const RPC_TIMEOUT_MS = 35000;
const ALLOWED_RPC_METHODS = new Set(['ui/initialize', 'tools/call', 'tools/list', 'ping']);

function readPackageVersion() {
  try {
    const pkg = JSON.parse(readFileSync(join(PKG_ROOT, 'package.json'), 'utf8'));
    return typeof pkg.version === 'string' ? pkg.version : '2.3.1';
  } catch {
    return '2.3.1';
  }
}

/** Locate bundled `core/server.py` first, falling back to monorepo root during local dev. */
export function resolveCoreDir() {
  const bundled = join(PKG_ROOT, 'core');
  if (existsSync(join(bundled, 'server.py'))) return bundled;
  const monoRoot = resolvePath(PKG_ROOT, '..', '..');
  if (existsSync(join(monoRoot, 'server.py'))) return monoRoot;
  throw new Error('Bundled MCP Center Python engine (server.py) not found.');
}

/**
 * Resolve Python executable:
 * 1. Explicit `DSH_PYTHON` / `MCP_CENTER_PYTHON` override
 * 2. DSH runtime's bundled Python adjacent to `process.execPath`
 * 3. System `python3` / `python`
 */
export function resolvePythonBinary() {
  for (const envKey of ['DSH_PYTHON', 'MCP_CENTER_PYTHON']) {
    const val = process.env[envKey];
    if (val && existsSync(val)) return val;
  }
  const execDir = dirname(process.execPath);
  const candidates = process.platform === 'win32'
    ? [
        resolvePath(execDir, '..', 'python', 'python.exe'),
        resolvePath(execDir, '..', '..', 'python', 'python.exe'),
        resolvePath(execDir, 'python', 'python.exe'),
      ]
    : [
        resolvePath(execDir, '..', 'python', 'bin', 'python3'),
        resolvePath(execDir, '..', '..', 'python', 'bin', 'python3'),
      ];
  for (const cand of candidates) {
    if (existsSync(cand)) return cand;
  }
  return process.platform === 'win32' ? 'python' : 'python3';
}

function isLoopback(req) {
  const addr = req.socket?.remoteAddress || '';
  return (
    addr === '127.0.0.1' ||
    addr === '::1' ||
    addr === '::ffff:127.0.0.1' ||
    addr.startsWith('127.')
  );
}

function sendJson(res, status, value) {
  res.writeHead(status, {
    'content-type': 'application/json; charset=utf-8',
    'cache-control': 'no-store',
    'x-content-type-options': 'nosniff',
  });
  res.end(JSON.stringify(value));
}

function readJsonBody(req) {
  return new Promise((resolve, reject) => {
    const chunks = [];
    let total = 0;
    req.on('data', (chunk) => {
      total += chunk.length;
      if (total > MAX_BODY_BYTES) {
        reject(new Error('Request body too large'));
        req.destroy();
        return;
      }
      chunks.push(chunk);
    });
    req.on('end', () => {
      try {
        const text = Buffer.concat(chunks).toString('utf8');
        resolve(text ? JSON.parse(text) : {});
      } catch {
        reject(new Error('Invalid JSON request body'));
      }
    });
    req.on('error', (err) => reject(err));
  });
}

/** Persistent line-delimited JSON-RPC bridge over stdio to `server.py`. */
export class PythonMcpBridge {
  constructor(options = {}) {
    this.coreDir = options.coreDir || resolveCoreDir();
    this.pythonBin = options.pythonBin || resolvePythonBinary();
    this.env = options.env || null;
    this.proc = null;
    this.buf = '';
    this.seq = 0;
    this.pending = new Map();
    this.disposed = false;
  }

  _ensureRunning() {
    if (this.disposed) throw new Error('Bridge disposed');
    if (this.proc && !this.proc.killed && this.proc.exitCode === null) return;
    const bridgeScript = join(__dirname, 'bridge.py');
    const childEnv = {
      ...process.env,
      ...(this.env || {}),
      PYTHONUTF8: '1',
      PYTHONIOENCODING: 'utf-8',
    };
    const child = spawn(this.pythonBin, ['-I', bridgeScript, '--core', this.coreDir], {
      cwd: this.coreDir,
      env: childEnv,
      stdio: ['pipe', 'pipe', 'pipe'],
      windowsHide: true,
    });
    this.proc = child;
    this.buf = '';

    child.stdout.on('data', (chunk) => {
      this.buf += chunk.toString('utf8');
      let nl;
      while ((nl = this.buf.indexOf('\n')) !== -1) {
        const line = this.buf.slice(0, nl).trim();
        this.buf = this.buf.slice(nl + 1);
        if (!line) continue;
        let msg;
        try {
          msg = JSON.parse(line);
        } catch {
          continue;
        }
        const entry = this.pending.get(msg.id);
        if (entry) {
          this.pending.delete(msg.id);
          clearTimeout(entry.timer);
          if (msg.error) entry.reject(new Error(msg.error.message || 'MCP backend error'));
          else entry.resolve(msg.result);
        }
      }
    });

    const failAll = (reason) => {
      if (this.proc === child) this.proc = null;
      for (const [id, entry] of this.pending.entries()) {
        clearTimeout(entry.timer);
        entry.reject(new Error(reason));
        this.pending.delete(id);
      }
    };

    child.on('error', (err) => failAll(`Failed to spawn Python backend: ${err.message}`));
    child.on('exit', (code) => failAll(`Python backend exited (code=${code ?? 'null'})`));
  }

  request(method, params = {}) {
    return new Promise((resolve, reject) => {
      try {
        this._ensureRunning();
      } catch (err) {
        reject(err);
        return;
      }
      const id = ++this.seq;
      const timer = setTimeout(() => {
        this.pending.delete(id);
        reject(new Error('MCP backend request timed out'));
      }, RPC_TIMEOUT_MS);
      this.pending.set(id, { resolve, reject, timer });
      try {
        this.proc.stdin.write(JSON.stringify({ jsonrpc: '2.0', id, method, params }) + '\n', 'utf8');
      } catch (err) {
        clearTimeout(timer);
        this.pending.delete(id);
        reject(err);
      }
    });
  }

  dispose() {
    this.disposed = true;
    for (const [id, entry] of this.pending.entries()) {
      clearTimeout(entry.timer);
      entry.reject(new Error('Bridge disposed'));
      this.pending.delete(id);
    }
    if (this.proc && !this.proc.killed) {
      try {
        this.proc.kill();
      } catch {
        // ignore cleanup errors
      }
    }
    this.proc = null;
  }
}

/** Build the loopback HTTP handler (also exported for unit testing). */
export function createHandler(bridge, version = readPackageVersion()) {
  return async (req, res) => {
    if (!isLoopback(req)) {
      sendJson(res, 403, { error: 'Loopback access only' });
      return;
    }
    const url = new URL(req.url ?? '/', 'http://127.0.0.1');
    const route = url.pathname.startsWith(API_PREFIX)
      ? url.pathname.slice(API_PREFIX.length)
      : url.pathname;

    try {
      if ((route === '/health' || route === '') && req.method === 'GET') {
        sendJson(res, 200, {
          ok: true,
          name,
          version,
          python: bridge.pythonBin,
          coreReady: existsSync(join(bridge.coreDir, 'server.py')),
        });
        return;
      }

      if (route === '/app' && req.method === 'GET') {
        const listed = await bridge.request('resources/list', {});
        const uri = listed?.resources?.[0]?.uri;
        if (typeof uri !== 'string' || !uri) {
          sendJson(res, 500, { error: 'App resource URI unavailable from backend' });
          return;
        }
        const result = await bridge.request('resources/read', { uri });
        const html = result?.contents?.[0]?.text;
        if (typeof html !== 'string' || !html) {
          sendJson(res, 500, { error: 'Empty app HTML from backend' });
          return;
        }
        res.writeHead(200, {
          'content-type': 'text/html; charset=utf-8',
          'cache-control': 'no-store',
          'x-frame-options': 'SAMEORIGIN',
          'x-content-type-options': 'nosniff',
        });
        res.end(html);
        return;
      }

      if (route === '/rpc' && req.method === 'POST') {
        const body = await readJsonBody(req);
        const method = body?.method;
        const id = body?.id;
        const params = body?.params && typeof body.params === 'object' ? body.params : {};
        if (typeof method !== 'string' || !ALLOWED_RPC_METHODS.has(method)) {
          sendJson(res, 400, {
            jsonrpc: '2.0',
            id: id ?? null,
            error: { code: -32601, message: 'Method not allowed' },
          });
          return;
        }
        if (method === 'ui/initialize') {
          sendJson(res, 200, {
            jsonrpc: '2.0',
            id,
            result: {
              protocolVersion: '2026-01-26',
              hostInfo: { name, version },
              hostCapabilities: {},
            },
          });
          return;
        }
        const result = await bridge.request(method, params);
        sendJson(res, 200, { jsonrpc: '2.0', id, result });
        return;
      }

      sendJson(res, 404, { error: `Unknown route: ${route}` });
    } catch (err) {
      sendJson(res, 500, {
        error: String(err?.message ?? err),
      });
    }
  };
}

export function apply(ctx) {
  const version = readPackageVersion();
  const bridge = new PythonMcpBridge();
  const handler = createHandler(bridge, version);

  ctx.effect(
    () => {
      const disposeRoute = ctx.webServer.register({
        kind: 'prefix',
        path: API_PREFIX,
        handler,
      });
      return () => {
        if (typeof disposeRoute === 'function') disposeRoute();
        bridge.dispose();
      };
    },
    'dsh-mcp-ecosystem-hub: web bridge',
  );
}

export default { name, inject, apply };
