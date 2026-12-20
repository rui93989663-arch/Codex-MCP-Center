# 多 Agent 生态中枢指南 · Multi-Agent Ecosystem Hub

从 `v2.3.0` 起（并在 `v2.4.0` 升级为三大平行主画布工作区），Codex MCP Center 扩展为**本地、离线、零密钥泄露的多 Agent MCP & Skills 集成工作台**，在一个窗口内只读巡检并安全整理本机主流 Coding Agent 的 **MCP、Skills、规则/Hooks 与上下文总账**。

> 入口：点击顶部主工作区切换栏中的 **「Skills 技能」** 或 **「多 Agent 生态」**，或按 `Ctrl+K` / `⌘K` 打开指令台直达任意工作区与缓存的 Skills。页面启动默认进入 MCP 工作区且不执行自动扫描，仅在你主动切入 Skills / 生态工作区或点击「重新扫描」时执行一次白名单只读扫描。

---

## 1. 支持的 5 个来源与白名单路径

所有界面路径均以逻辑路径（`~/...` 或 `$CODEX_HOME/...`）展示，不暴露系统用户名或绝对路径，且一律拒绝符号链接与越界路径。

| 来源 | 逻辑根目录 | 只读白名单 |
|---|---|---|
| **Codex** (`codex`) | `$CODEX_HOME` 或 `~/.codex` | `config.toml`、`skills/*/SKILL.md`、`plugins/*/skills/*/SKILL.md`、`AGENTS.md` |
| **Antigravity** (`antigravity`) | `~/.gemini/config` / `~/.gemini/antigravity` | `mcp_config.json`、`plugins/*/mcp_config.json`、`skills/*/SKILL.md`、`plugins/*/skills/*/SKILL.md`、`AGENTS.md`、`plugins/*/rules/AGENTS.md`、`hooks.json` |
| **Claude Code** (`claude`) | `~/.claude` 与 `~/.claude.json` | `~/.claude.json` 顶层 `mcpServers`（不读 `projects`）、`~/.claude/skills/*/SKILL.md`、`~/.claude/CLAUDE.md`、`~/.claude/hooks.json`、`~/.claude/hooks/*.json` |
| **DeepSeek Harness** (`dsh`) | `~/.dsh` | `mcp_connector.json`、`settings.yaml`（受限解析 `mcp_servers` 块）、`skills/*/SKILL.md`、`prompt-inject.md`、`hooks.json`、`profiles/`（仅计目录数不读内容） |
| **共享技能目录** (`agents`) | `~/.agents` | `skills/*/SKILL.md` |

---

## 2. 隐私与安全红线

1. **严禁打开 `~/.claude/settings.json`**：生态扫描仅检查该文件是否存在并标注 `skipped_privacy`，从不打开或读取其中的权限、令牌与敏感设置。
2. **绝不读取高敏文件**：不读取 `.env*`、`.credentials*`、`*token*`、`*.dpapi`、对话会话/历史记录以及 `~/.claude.json` 中的 `projects` 映射。
3. **YAML 受限解析**：解析 `~/.dsh/settings.yaml` 时仅查看 `mcp_servers` / `mcpServers` 块，遇到 `env` 仅采集变量键名，遇到 `headers` / `*token*` / `*key*` / `*secret*` / `password` / `authorization` / `credential` / `cookie` 整块跳过。
4. **MCP 零密钥摘要与导入**：
   - 列表与扫描结果永不返回 URL、完整启动参数、`env` 值或 `headers`；
   - 启动参数命中密钥关键词（如 `--api-key`、`--token`、`password`、`bearer`）时标记 `secret_like_args: true` 且禁止导入；
   - 导入外部 MCP 到当前宿主时**绝不复制任何 `env` 值**，仅把合法环境变量名写入 `env_vars`，便于随后通过「配置环境变量」密码框安全补填；
   - 导出 Claude Code（`~/.claude.json`）或 DSH（`~/.dsh/mcp_connector.json`）模板时，所有环境变量值统一替换为 `"<SET_VALUE>"`。
5. **Skill 单文件原子同步**：
   - 同步前必须经过确认弹窗明确展示来源与目标逻辑路径；
   - 仅原子复制单个 `SKILL.md`（上限 `256 KiB`），不复制附属脚本、不执行任何代码；
   - 默认不覆盖同名目标（返回 `exists`），目标 Agent 根目录不存在时不自动创建（返回 `target_root_missing`）；
   - 严格校验技能名，拒绝 `.` / `..` / 隐藏目录 / 路径穿越 / 符号链接及 Windows 保留设备名（`CON`、`PRN`、`AUX`、`NUL`、`COM1–9`、`LPT1–9`）。

---

## 3. 五大视图说明

1. **概览（Overview）**：展示 5 个来源的探测状态、MCP 启用/总数、Skills 数、规则文件与粗估 tokens、Hooks 事件数及隐私跳过提示。
2. **Skills 技能工作区（一级主工作区）**：支持 10 大功能域自动分类与本地 `skill_meta.json` 自定义分类/标签/收藏/备注（不改 `SKILL.md`），可按宿主来源、用户/插件性质、功能分类、同步状态与标签组合筛选，提供分组折叠视图、只读详情抽屉，以及单项/批量（≤50 项、≤8 MiB）安全补齐 `SKILL.md`。
3. **规则与 Hooks（Rules & Hooks）**：列出各 Agent 白名单规则文件大小与粗估 tokens，以及 Hooks 事件名与计数（绝不读取或展示命令脚本）。
4. **上下文总账（Context Ledger）**：按「规则文件 + 技能索引 + 当前管理宿主实测 MCP」三维汇总粗估 tokens（UTF-8 字节数 ÷ 4）。非当前管理宿主或含未测服务时明确标注 **「MCP 未测 / 部分合计」**，绝不伪造其他宿主的 MCP 开销。
5. **MCP 互通（MCP Interop）**：支持从 Claude Code / DeepSeek Harness / 另一宿主只读筛选并确认导入到当前管理宿主，以及一键生成当前宿主的 Claude Code / DSH 无密钥模板。

---

## English Summary

Since `v2.3.0`, Codex MCP Center includes an offline **Multi-Agent Ecosystem Hub** (`生态中枢` button or `Ctrl+K` → `生态中枢`) covering **Codex, Antigravity, Claude Code, DeepSeek Harness (`~/.dsh`), and shared `~/.agents`**:

- **Strict Read-Only Whitelist & Privacy Redlines**: Never opens `~/.claude/settings.json` (flagged `skipped_privacy`), `.env*`, `.credentials*`, `*.dpapi`, chat histories, or `~/.claude.json` `projects`. Rejects symlinks and path traversal; displays logical `~/...` paths only.
- **Skills Hub**: Parses `SKILL.md` frontmatter and 8-char `sha256` digests to detect cross-agent drift, and atomically copies only `SKILL.md` (≤ 256 KiB, no-overwrite default, refuses missing target roots and Windows reserved names) after explicit confirmation.
- **Rules, Hooks & 3D Context Ledger**: Summarizes `AGENTS.md` / `CLAUDE.md` / `prompt-inject.md`, counts hook events without reading commands/secrets, and reports a 3-axis rough context estimate (marking non-active harnesses as partial / unmeasured MCP).
- **Secret-Free MCP Interop**: Scans Claude Code & DSH MCP definitions without exposing URLs, raw args, or env values; imports only `env_vars` key names after confirmation; exports `<SET_VALUE>` templates for `~/.claude.json` and `~/.dsh/mcp_connector.json`.
