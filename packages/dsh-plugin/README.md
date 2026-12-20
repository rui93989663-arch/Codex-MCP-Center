# dsh-mcp-ecosystem-hub

DeepSeek Harness (`dsh`) plugin adapter for [Codex MCP Center](https://github.com/rui93989663-arch/Codex-MCP-Center) — embeds the offline-first **Probe Station & Multi-Agent Ecosystem Hub** directly inside DSH Web Settings.

## What It Provides

- **Settings Page (`MCP & Skills 中枢` / `MCP & Skills Hub`)**: Registers a dedicated section in DSH Web Settings (`settings.section`, id `mcp-ecosystem-hub`) backed by a loopback-only HTTP bridge (`/mcp-ecosystem-hub/*`).
- **Dual-Core MCP & Skills Workbench**: Three peer main-canvas workspaces (`MCP 服务` / `Skills 技能` / `多 Agent 生态`) spanning **Codex, Antigravity, Claude Code, DeepSeek Harness (`dsh`) and shared `~/.agents`** with 10-domain auto-classification, custom categories/tags/favorites/notes, multi-facet filtering & grouping, single-file & batch safe `SKILL.md` sync, rules/hooks inspection (never opens `~/.claude/settings.json`), 3D context ledger, and secret-free MCP import/export.
- **Full MCP Workbench**: 122 curated/catalog MCP entries, Command Palette (`Ctrl+K`), Signal Rail budget gauge, Config Time-Machine snapshots, zero-plaintext environment variable drawer, and read-only hardware diagnostics.
- **Zero npm dependencies & zero native builds**: Uses only Node.js built-ins plus the bundled Python standard-library backend (automatically prefers DSH's bundled Python runtime).

## Installation

Install from a GitHub Release tarball (recommended):

```bash
dsh plugin --profile web add https://github.com/rui93989663-arch/Codex-MCP-Center/releases/download/v2.4.0/dsh-mcp-ecosystem-hub-2.4.0.tgz
```

Or install from source:

```bash
dsh plugin --profile web add github:rui93989663-arch/Codex-MCP-Center#path:packages/dsh-plugin
```

Then restart or open DSH Web Settings → **MCP 生态中枢** (**MCP Ecosystem Hub**).

## Security & Privacy

- All `/mcp-ecosystem-hub/*` HTTP routes explicitly declare `auth: 'required'` on `webServer.register` (requiring DSH `>=0.2.3-0 <0.4.0-0`), delegate to host `connection.admit` / `connection.requestRejection` (failing closed with `403` on error), and enforce a loopback + `Host` (DNS-rebinding) + `Origin` + `Sec-Fetch-Site` fence plus `X-Frame-Options: SAMEORIGIN`.
- Never reads `~/.claude/settings.json`, `.env*`, `.credentials*`, `*token*`, `*.dpapi`, or session/chat histories.
- Never copies environment variable values during cross-agent MCP import or template export (`<SET_VALUE>`).

## Development & Test

```bash
node packages/dsh-plugin/scripts/sync-core.mjs
node packages/dsh-plugin/test/run.mjs
```
