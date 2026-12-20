<img src="docs/logo.svg" width="84" alt="Codex MCP Center">

# Codex MCP Center · Multi-Agent Ecosystem Workbench

[简体中文](README.md) · [Multi-Agent Guide](docs/MULTI_AGENT.md) · [Antigravity Guide](docs/ANTIGRAVITY.md) · [DSH Plugin](packages/dsh-plugin/README.md) · [Contribute a listing](CONTRIBUTING.md) · [Release notes](RELEASES.md)

An unofficial, offline-first local MCP App & multi-agent control plane for desktop clients that support global sidebar entries (Codex & Antigravity). The interface is in Simplified Chinese. Manage **MCP servers, Skills, Rules/Hooks, and Context Ledgers** across **Codex, Antigravity, Claude Code, DeepSeek Harness (dsh), and shared `~/.agents`**, alongside 122 catalog entries (116 in the curated market) focusing on firmware, EasyEDA Pro, SolidWorks and software development.

![Animated example: search and bookmark](docs/demo.svg)

## Install

[Download Windows ZIP & SHA256](https://github.com/rui93989663-arch/Codex-MCP-Center/releases/latest) · [Installation, upgrade & rollback](docs/INSTALL.md#english)

After release, v1.5.x–v2.3.x can update directly. For manual setup verify `Codex-MCP-Center-v2.4.0-Windows.zip`, extract to `center-240` and restart to open **MCP 管理中心 v2.4.0**. DeepSeek Harness (`dsh` `>=0.2.3`) users can install the attached `dsh-mcp-ecosystem-hub-2.4.0.tgz` tarball directly via `dsh plugin --profile web add <tarball-url>`.

Checks prefer the installed Python `mcp` SDK (first page). Only import failure selects built-in dependency-free stdio discovery (initialize, initialized notification and tools/list, up to 20 pages or 2000 tools). No tools are called. Verify remote HTTPS in Codex. Budgets exclude unmeasured services and estimate declaration size, not conversation usage.

Open 变更与报告 for changes and trends. Each successful check adds a sample. The installation root holds `journal.jsonl` and optional Markdown exports under `reports/`, separate from global configuration. Neither stores secrets, arguments, URLs, environment values or tool names. Undo remains single-step.

**v2.4.0** · Upgrades to a **Dual-Core MCP & Skills Workbench** with three peer main-canvas workspaces (**MCP 服务 / Skills 技能 / 多 Agent 生态**) and a cleaner, decluttered Probe Station layout: adds deterministic 10-domain Skills auto-classification, local `skill_meta.json` (custom categories, tags, favorites & notes without editing `SKILL.md`), multi-facet filtering/sorting/grouped views, and safe batch `SKILL.md` sync (up to 50 items / 8 MiB, no-overwrite default) alongside the 5-source ecosystem radar (**Codex, Antigravity, Claude Code, DeepSeek Harness, and `~/.agents`**), Rules & Hooks inspector (never opens `~/.claude/settings.json`), 3D Context Ledger, secret-free Claude/DSH MCP import (`env_vars`-only) & `<SET_VALUE>` template export, and the zero-dependency DSH `>=0.2.3` plugin (`packages/dsh-plugin` / `dsh-mcp-ecosystem-hub@2.4.0` with `auth: 'required'` and `connection.admit`). See [docs/MULTI_AGENT.md](docs/MULTI_AGENT.md) and [packages/dsh-plugin/README.md](packages/dsh-plugin/README.md). For v1.4.0 use `python -I install.py --upgrade` once. Automatic stable updates are opt-in under **版本更新**.

Choose files or paste filenames under 识别工程. Review global changes and hardware/COM conflict warnings in 一键切换环境 and restart after confirming. 全量体检 and manual checks start enabled services, record startup latency (ms) and estimate tool declarations at four UTF-8 bytes per token (only retrieved pages when truncated), cached locally by config fingerprint. Missing `env_vars` names are flagged without reading secret values, and unreferenced `runtimes/` directories can be cleaned from the workbench.

**Engineering Workbench (工程工作台)** groups tools for STM32, EasyEDA, SolidWorks, robotics and software testing. It shows local prerequisites and unfinished deployments. Selecting a view does not toggle servers.

Python and GitHub source installs show steps and elapsed time every second. Percentages refer to the current file or Git operation, not the whole installation.


1. Launch Codex Desktop at least once. Install Python 3.11 or later (3.13 recommended) and make sure the Codex CLI works. Verify the Windows ZIP filename and SHA256 against SHA256SUMS.txt from the same release before extracting it.
2. Review the scripts. Open PowerShell in the folder containing `install.py` and run:

   ```powershell
   python -I install.py --check
   python -I install.py
   ```

3. Quit and reopen Codex. Look under **More → MCP 管理中心**. Check registration with `codex mcp get mcp-center`. New installs register as `mcp-center`. Migration keeps the original directory and name. For legacy `sidebar-probe` registrations use that name in both get and remove commands.
4. Install Git and Node.js/npm if a recipe needs them. To unregister the center, run `codex mcp remove mcp-center` and restart. This leaves other servers and local files intact.

## Before adding a server

The center edits user-wide configuration, not per-project settings. Configuration backups may contain secrets. Never publish your installed directory. Selecting a recipe may download, build and run third-party code with your privileges. Virtual environments are not security sandboxes. Review dependencies, licenses, permissions, and network access. Remote endpoints may require OAuth and receive tool inputs. Credentials, CAD licenses, EDA bridges, drivers and hardware are not included.

Across the full catalog, the 48 shortcuts include 12 npm packages and 36 recipes (21 Python, 6 GitHub source and 9 HTTPS). The curated market has 47 shortcuts including 20 Python recipes because it excludes PlatformIO. Compatibility varies. A successful handshake is not a hardware test. Do not use configuration status as permission to flash or move a device.

## Community

Open **社区目录与投稿**, enter a trusted public GitHub repository as `owner/repo`, and subscribe. While the page is visible and idle it checks the main branch every five minutes. Refresh manually for another check. Community listings contain metadata only. Subscribing does not run code or update the plugin.
