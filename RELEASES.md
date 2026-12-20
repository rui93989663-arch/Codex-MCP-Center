# v2.4.0 · Dual-Core MCP & Skills Workbench

内置目录 122 项，其中精选市场 116 项。全目录有 48 项支持快捷接入（12 项 npm、21 项 Python、6 项 GitHub 源码、9 项 HTTPS）。精选市场有 47 项快捷接入，其中 20 项 Python。PlatformIO 的 Python 配方仅计入全目录。

发布后从[同一版本的 Assets](https://github.com/rui93989663-arch/Codex-MCP-Center/releases/tag/v2.4.0) 获取 `Codex-MCP-Center-v2.4.0-Windows.zip` 和 `SHA256SUMS.txt`，核对文件名及 SHA256 后再解压。同源校验不能替代签名。DSH 用户请安装同一 Release 附带的 `dsh-mcp-ecosystem-hub-2.4.0.tgz`。

- **主画布双核 UI 转型（MCP 服务 · Skills 技能 · 多 Agent 生态）**：从单一 MCP 管理器升级为 **MCP & Skills 集成管理中枢**，移除嵌套模态生态弹窗，升级为三大平行一级工作区；启动默认进入 MCP 零额外扫描，首次切入 Skills 或生态工作区时按需只读扫描并共享缓存；信号轨支持一键直达 Skills、上下文总账与漂移筛选；指令台（`Ctrl+K`）支持搜索缓存的 Skills 并打开详情抽屉。
- **Skills 多维分类工作台与批量安全补齐**：后端新增纯标准库 10 大功能域确定性自动分类（支持 frontmatter `category`/`tags` 与中英文关键词），本地 `skill_meta.json`（跨进程文件锁、≤256 KiB / 1000 项）持久化自定义分类、标签、收藏与备注而不改动任何 `SKILL.md`；前端支持宿主来源、用户/插件性质、功能分类、同步状态（漂移/单来源/一致/收藏/重载）与标签多维组合筛选、5 种排序、4 种分组折叠视图、只读详情抽屉，以及上限 50 项 / 8 MiB 的筛选结果批量安全补齐（仅原子复制缺失 `SKILL.md`，绝不覆盖，兼容无硬链接卷）。
- **界面去冗余与视觉减负**：统一单行遥测 KPI 条、克制分段工作区切换栏、无框轻量化筛选标签、单行技能同步栏与弱化缺失来源胶囊，扁平化生态区取消盒中盒嵌套边框，深浅双主题全组合保持 WCAG AA 对比度与 `320–1280px` 零横向溢出。
- **零热更新破坏**：`updater.FILES` 保持 14 项不变，`server.py` / `ag_server.py` 零改动，Codex / Antigravity 老版本可直接平滑升级；同步发布 `dsh-mcp-ecosystem-hub@2.4.0`。

Upgrades Codex MCP Center into a **Dual-Core MCP & Skills Workbench** with three peer main-canvas workspaces (**MCP 服务 / Skills 技能 / 多 Agent 生态**), removing the nested ecosystem modal while keeping zero extra scans at startup. Adds a deterministic 10-domain Skills auto-classifier (`clients.py`), cross-process locked local `skill_meta.json` (custom categories, tags, favorites, notes without touching `SKILL.md`), multi-facet filtering/sorting/grouped views, read-only detail drawer, and safe batch `SKILL.md` sync (up to 50 items / 8 MiB, no-overwrite, non-hardlink volume fallback). Polishes visual hierarchy with unified single-row KPI strips, calm segmented tabs, flattened ecosystem cards, and compact single-row skill sync bars while keeping `updater.FILES` unchanged at 14 files and shipping `dsh-mcp-ecosystem-hub@2.4.0`.

[安装与回退 / Installation and rollback](https://github.com/rui93989663-arch/Codex-MCP-Center/blob/v2.4.0/docs/INSTALL.md) · [多 Agent 生态中枢指南 / Multi-Agent Guide](https://github.com/rui93989663-arch/Codex-MCP-Center/blob/v2.4.0/docs/MULTI_AGENT.md) · [DSH 插件说明 / DSH Plugin](https://github.com/rui93989663-arch/Codex-MCP-Center/blob/v2.4.0/packages/dsh-plugin/README.md)

# v2.3.2 · DSH Route Admission Hardening

内置目录 122 项，其中精选市场 116 项。全目录有 48 项支持快捷接入（12 项 npm、21 项 Python、6 项 GitHub 源码、9 项 HTTPS）。精选市场有 47 项快捷接入，其中 20 项 Python。PlatformIO 的 Python 配方仅计入全目录。

发布后从[同一版本的 Assets](https://github.com/rui93989663-arch/Codex-MCP-Center/releases/tag/v2.3.2) 获取 `Codex-MCP-Center-v2.3.2-Windows.zip` 和 `SHA256SUMS.txt`，核对文件名及 SHA256 后再解压。同源校验不能替代签名。DSH 用户请安装同一 Release 附带的 `dsh-mcp-ecosystem-hub-2.3.2.tgz`。

- **DSH 宿主 HTTP 路由准入与纵深防御**：`packages/dsh-plugin`（`dsh-mcp-ecosystem-hub@2.3.2`）在 `webServer.register` 显式声明 `auth: 'required'`，并将 `engines.dsh` 与 `peerDependencies["@deepseek-ai/dsh"]` 收紧为 `>=0.2.3-0 <0.4.0-0`；同时接入宿主 `connection.admit` / `connection.requestRejection`（异常按 `403` fail-closed），并叠加回环地址、`Host`（防 DNS 重绑定）、`Origin` 同源与 `Sec-Fetch-Site: cross-site` 拦截测试。
- **零热更新影响**：`updater.FILES` 保持 14 项不变，Codex / Antigravity 老版本可直接平滑升级。

Hardens the `packages/dsh-plugin` (`dsh-mcp-ecosystem-hub@2.3.2`) HTTP bridge with explicit DSH host route admission (`auth: 'required'` on `webServer.register`, tightened `engines.dsh: ">=0.2.3-0 <0.4.0-0"`), host `connection.admit` / `connection.requestRejection` gating (fail-closed `403` on error), and a loopback + `Host` (DNS-rebinding) + `Origin` + `Sec-Fetch-Site` fence verified by automated unit tests. Keeps `updater.FILES` unchanged at 14 files.

[安装与回退 / Installation and rollback](https://github.com/rui93989663-arch/Codex-MCP-Center/blob/v2.3.2/docs/INSTALL.md) · [多 Agent 生态中枢指南 / Multi-Agent Guide](https://github.com/rui93989663-arch/Codex-MCP-Center/blob/v2.3.2/docs/MULTI_AGENT.md) · [DSH 插件说明 / DSH Plugin](https://github.com/rui93989663-arch/Codex-MCP-Center/blob/v2.3.2/packages/dsh-plugin/README.md)

# v2.3.1 · DeepSeek Harness Plugin Package

内置目录 122 项，其中精选市场 116 项。全目录有 48 项支持快捷接入（12 项 npm、21 项 Python、6 项 GitHub 源码、9 项 HTTPS）。精选市场有 47 项快捷接入，其中 20 项 Python。PlatformIO 的 Python 配方仅计入全目录。

发布后从[同一版本的 Assets](https://github.com/rui93989663-arch/Codex-MCP-Center/releases/tag/v2.3.1) 获取 `Codex-MCP-Center-v2.3.1-Windows.zip` 和 `SHA256SUMS.txt`，核对文件名及 SHA256 后再解压。同源校验不能替代签名。DSH 用户可直接安装同一 Release 附带的 `dsh-mcp-ecosystem-hub-2.3.1.tgz`。

- **DeepSeek Harness (`dsh`) 原生插件适配包（`packages/dsh-plugin`）**：新增零 npm 依赖、零原生编译构建的 DSH Cordis 插件 `dsh-mcp-ecosystem-hub`（含 `dsh.bundle` manifest、`cordis.patch.yml`、仅限本机回环的 `/mcp-ecosystem-hub/*` HTTP 桥接与免构建 Web Settings 侧栏页面「MCP 生态中枢」），在 DSH Web 内直接运行完整「探针台」UI 与多 Agent 生态中枢，自动优先使用 DSH 内置 Python 运行时。
- **DSH 插件市场发行支持**：CI 自动运行 `packages/dsh-plugin/test/run.mjs`（校验核心文件同步、真实 Node→Python 桥接、回环限制与客户端槽位注册），Release 自动附带预打包 `dsh-mcp-ecosystem-hub-2.3.1.tgz` 与 180×180 位图图标 `icon.png`，兼容 `awesome-dsh-plugin` / `dsh-market` 收录规范；不改变 `updater.FILES`（仍为 14 项），Codex / Antigravity 热更新零影响。

Adds an official zero-dependency **DeepSeek Harness (`dsh`) plugin subpackage** (`packages/dsh-plugin`, package `dsh-mcp-ecosystem-hub`) with `dsh.bundle` / `cordis.patch.yml`, a loopback-only HTTP-to-Python bridge (auto-preferring DSH's bundled Python), and a build-free DSH Web Settings page embedding the full Probe Station & Multi-Agent Ecosystem Hub. CI runs end-to-end plugin tests on Windows & Ubuntu and attaches a ready-to-install `dsh-mcp-ecosystem-hub-2.3.1.tgz` tarball to the GitHub Release while keeping `updater.FILES` unchanged at 14 files.

[安装与回退 / Installation and rollback](https://github.com/rui93989663-arch/Codex-MCP-Center/blob/v2.3.1/docs/INSTALL.md) · [多 Agent 生态中枢指南 / Multi-Agent Guide](https://github.com/rui93989663-arch/Codex-MCP-Center/blob/v2.3.1/docs/MULTI_AGENT.md) · [DSH 插件说明 / DSH Plugin](https://github.com/rui93989663-arch/Codex-MCP-Center/blob/v2.3.1/packages/dsh-plugin/README.md)

# v2.3.0 · Multi-Agent Ecosystem Hub

内置目录 122 项，其中精选市场 116 项。全目录有 48 项支持快捷接入（12 项 npm、21 项 Python、6 项 GitHub 源码、9 项 HTTPS）。精选市场有 47 项快捷接入，其中 20 项 Python。PlatformIO 的 Python 配方仅计入全目录。

发布后从[同一版本的 Assets](https://github.com/rui93989663-arch/Codex-MCP-Center/releases/tag/v2.3.0) 获取 `Codex-MCP-Center-v2.3.0-Windows.zip` 和 `SHA256SUMS.txt`，核对文件名及 SHA256 后再解压。同源校验不能替代签名。

- **多 Agent 生态中枢（Agent Ecosystem Hub）**：从单一 MCP 管理器升级为本地多 Agent 控制面，页头新增「生态中枢」入口与指令台「生态中枢」分组，只读扫描 **Codex / Antigravity / Claude Code / DeepSeek Harness (dsh) / 共享 `~/.agents`** 五大来源，启动零额外 RPC、零新增运行模块、`updater.FILES` 保持 14 项不变，老版本可平滑热更新。
- **Skills Hub（覆盖矩阵、漂移检测与安全同步）**：纯标准库解析 `SKILL.md` frontmatter（`name` / `description`）与 sha256 短哈希，标记跨 Agent 内容漂移；经确认弹窗后仅原子复制单个 `SKILL.md`（≤256 KiB），默认不覆盖同名文件、不自动创建缺失根目录、拒绝 symlink / 路径穿越 / Windows 保留名。
- **规则与 Hooks 透视 + 三维上下文总账**：白名单只读统计 `AGENTS.md` / `CLAUDE.md` / `prompt-inject.md` / 插件 rules 体积与粗估 tokens，汇总 `hooks.json` 事件计数（不读取命令与密钥），并按「规则 + 技能索引 + 当前宿主实测 MCP」生成三维上下文总账（非当前宿主明确标注「MCP 未测 / 部分合计」）。
- **Claude Code / DSH MCP 互通与严格隐私红线**：只读扫描 `~/.claude.json` 顶层 `mcpServers`（不读 `projects`）、`~/.dsh/mcp_connector.json` 与受限解析 `~/.dsh/settings.yaml`；支持导出无密钥模板（`"<SET_VALUE>"`）与确认后导入当前宿主（不复制 env 值，仅将合法键名写入 `env_vars`，拦截占位符与疑似含密钥参数）；**严禁打开 `~/.claude/settings.json`**（状态标记 `skipped_privacy`）及 `.env*` / `.credentials*` / 会话历史。

Upgrades Codex MCP Center into an offline-first **Multi-Agent Ecosystem Hub** covering **Codex, Antigravity, Claude Code, DeepSeek Harness (dsh), and shared `~/.agents`** while keeping zero new runtime modules (`updater.FILES` unchanged at 14 files for seamless auto-updates): adds a dedicated 5-view Ecosystem Hub dialog (Overview Radar, Skills Hub with sha256 drift detection & atomic single-file `SKILL.md` sync, Rules & Hooks inspector with strict privacy guards that never open `~/.claude/settings.json`, 3D Context Ledger, and secret-free Claude/DSH MCP import & `<SET_VALUE>` template export).

[安装与回退 / Installation and rollback](https://github.com/rui93989663-arch/Codex-MCP-Center/blob/v2.3.0/docs/INSTALL.md) · [多 Agent 生态中枢指南 / Multi-Agent Guide](https://github.com/rui93989663-arch/Codex-MCP-Center/blob/v2.3.0/docs/MULTI_AGENT.md)

# v2.2.0 · Probe Station UI & Creative UX

内置目录 122 项，其中精选市场 116 项。全目录有 48 项支持快捷接入（12 项 npm、21 项 Python、6 项 GitHub 源码、9 项 HTTPS）。精选市场有 47 项快捷接入，其中 20 项 Python。PlatformIO 的 Python 配方仅计入全目录。

发布后从[同一版本的 Assets](https://github.com/rui93989663-arch/Codex-MCP-Center/releases/tag/v2.2.0) 获取 `Codex-MCP-Center-v2.2.0-Windows.zip` 和 `SHA256SUMS.txt`，核对文件名及 SHA256 后再解压。同源校验不能替代签名。

- **「探针台 · Probe Station」双主题视觉升级**：单文件零外链落地石墨蓝黑 + 荧光青主强调 + 信号蓝副通道色阶、1px 发丝边界与静态仪器网格、吸顶导航与三态主题（跟随系统 / 浅色 / 深色）+ 标准/紧凑密度持久化切换，深浅全组合通过 WCAG AA 对比度自动断言。
- **指令台（`Ctrl+K` / `⌘K`）与键盘优先**：零开合动画秒开，纯本地模糊匹配 122 项服务、视图、工程场景、面板、偏好与维护动作，支持 `↑↓` / `Enter` / `Esc` 导航、`/` 快速聚焦搜索框与 `Esc` 清空。
- **信号轨遥测条（Signal Rail）**：页头下方实时汇总当前宿主规模、上下文预算能量条（含 `progressbar` ARIA 与正常 / 偏高 / 超限 / 未设上限四态，标明粗估口径）与本地配置检查（未测、缺变量、互斥冲突、中断任务、闲置目录与趋势激增 `Δ +N%`，不伪造在线健康），支持一键直达「设置预算」与「查看报告」。
- **右侧检查器抽屉与微遥测体验**：桌面宽屏详情/报告/诊断等面板升级为右侧全高抽屉并附粘性顶栏；危险确认弹窗增加警示色调；主界面新增轻量 Toast 反馈；已测服务卡片展示工具数 / tokens / 耗时 / Top3 微指标条与重载预警，分类标签附带当前筛选计数。

Probe Station UI refresh (zero external assets, single-file `index.html`): dark/light/system 3-state theme & standard/compact density persistence with WCAG AA contrast checks, zero-animation `Ctrl+K`/`⌘K` Command Palette with local fuzzy search across 122 services and all views/panels, Signal Rail telemetry bar with 4-state budget energy gauge and local config inspection, right-side inspector drawer with sticky header, danger-toned confirmation modals, lightweight toasts, card telemetry micro-pills, category chip counts, and `/` quick search focus.

[安装与回退 / Installation and rollback](https://github.com/rui93989663-arch/Codex-MCP-Center/blob/v2.2.0/docs/INSTALL.md)

# v2.1.2 · Live Update Progress Bar

内置目录 122 项，其中精选市场 116 项。全目录有 48 项支持快捷接入（12 项 npm、21 项 Python、6 项 GitHub 源码、9 项 HTTPS）。精选市场有 47 项快捷接入，其中 20 项 Python。PlatformIO 的 Python 配方仅计入全目录。

发布后从[同一版本的 Assets](https://github.com/rui93989663-arch/Codex-MCP-Center/releases/tag/v2.1.2) 获取 `Codex-MCP-Center-v2.1.2-Windows.zip` 和 `SHA256SUMS.txt`，核对文件名及 SHA256 后再解压。同源校验不能替代签名。

- **版本更新实时进度条**：下载发行包改为 32 KiB 分块流式读取并每 0.5 秒刷新进度（检查 → 下载字节数/百分比 → 校验解压 → 完成），关闭弹窗后顶部「版本更新」按钮仍实时显示进度百分比（`更新中 XX%`），重开弹窗可无缝继续查看。

Adds a real-time 4-step version update progress bar with chunked 32 KiB download streaming, live byte count & percentage feedback in the modal and header button (`更新中 XX%`), and seamless resume when reopening the dialog.

[安装与回退 / Installation and rollback](https://github.com/rui93989663-arch/Codex-MCP-Center/blob/v2.1.2/docs/INSTALL.md)

# v2.1.1 · Auto-Update Hotfix

内置目录 122 项，其中精选市场 116 项。全目录有 48 项支持快捷接入（12 项 npm、21 项 Python、6 项 GitHub 源码、9 项 HTTPS）。精选市场有 47 项快捷接入，其中 20 项 Python。PlatformIO 的 Python 配方仅计入全目录。

发布后从[同一版本的 Assets](https://github.com/rui93989663-arch/Codex-MCP-Center/releases/tag/v2.1.1) 获取 `Codex-MCP-Center-v2.1.1-Windows.zip` 和 `SHA256SUMS.txt`，核对文件名及 SHA256 后再解压。同源校验不能替代签名。

- **紧急修复跨版本自动更新崩溃**：将 `ag_server.py` 从 Codex `updater.FILES` 移出（仍由 `install.py --target antigravity` 完整安装），并在 `center.BUILD` 中增加文件存在性防护，彻底解决从 `v2.0.x` 自动升级至 `v2.1.0` 时因缺少 `ag_server.py` 导致启动报错的问题。

Hotfix for cross-version auto-update crash when upgrading from `v2.0.x` to `v2.1.0`: moves `ag_server.py` out of Codex `updater.FILES` (still installed by `install.py --target antigravity`) and guards `center.BUILD` against missing optional files.

[安装与回退 / Installation and rollback](https://github.com/rui93989663-arch/Codex-MCP-Center/blob/v2.1.1/docs/INSTALL.md)

# v2.1.0 · Antigravity Installer, Env Drawer & Smart Switch

内置目录 122 项，其中精选市场 116 项。全目录有 48 项支持快捷接入（12 项 npm、21 项 Python、6 项 GitHub 源码、9 项 HTTPS）。精选市场有 47 项快捷接入，其中 20 项 Python。PlatformIO 的 Python 配方仅计入全目录。

发布后从[同一版本的 Assets](https://github.com/rui93989663-arch/Codex-MCP-Center/releases/tag/v2.1.0) 获取 `Codex-MCP-Center-v2.1.0-Windows.zip` 和 `SHA256SUMS.txt`，核对文件名及 SHA256 后再解压。同源校验不能替代签名。

- **Antigravity 一键安装器**：`install.py` 新增 `--target codex|antigravity|all`，一条命令即可部署为 Antigravity 原生 MCP App 插件；新增 `docs/ANTIGRAVITY.md` 安装指南，`updater.FILES` 纳入 `ag_server.py`。
- **零明文环境变量引导抽屉**：新增 `center_env` 工具与卡片/详情「配置环境变量」入口，支持复制 PowerShell 设置命令或通过密码框直接写入当前宿主配置（绝不写入日志、报告或回显至界面）。
- **智能最小启用方案**：切换预览新增「智能最小启用方案」，一键保留当前场景、消解硬件/桥接互斥组并结合预算上限自动精简超标项。
- **跨宿主同步体验优化**：从 Codex 同步到 Antigravity 时支持勾选「导入时自动启用（不继承原宿主的停用状态）」，并在 Antigravity 模式下启用服务后提示原生列表 `tools disabled` 确认机制。

Adds one-click Antigravity installation (`install.py --target antigravity|all`, `docs/ANTIGRAVITY.md`, `ag_server.py` in `updater.FILES`), secret-free guided environment variable configuration (`center_env`), a Smart Minimal Enable Set button in switch preview, and `enable_all` sync polish with Antigravity `tools disabled` guidance.

[安装与回退 / Installation and rollback](https://github.com/rui93989663-arch/Codex-MCP-Center/blob/v2.1.0/docs/INSTALL.md)

# v2.0.1 · Bugfix & Dual-Harness

内置目录 122 项，其中精选市场 116 项。全目录有 48 项支持快捷接入（12 项 npm、21 项 Python、6 项 GitHub 源码、9 项 HTTPS）。精选市场有 47 项快捷接入，其中 20 项 Python。PlatformIO 的 Python 配方仅计入全目录。

发布后从[同一版本的 Assets](https://github.com/rui93989663-arch/Codex-MCP-Center/releases/tag/v2.0.1) 获取 `Codex-MCP-Center-v2.0.1-Windows.zip` 和 `SHA256SUMS.txt`，核对文件名及 SHA256 后再解压。同源校验不能替代签名。

- **双宿主原生管理修复**：新增 `ag_server.py`（Antigravity MCP App 专用入口，UTF-8 stdio，`aux_pane` + `global` 入口），支持顶部一键切换 `Antigravity` / `Codex` 宿主并直接管理各自配置与插件 MCP，支持双向同步。
- **导入与占位符防护**：扫描 Antigravity 插件时自动排除 `codex-mcp-center` 自身；拦截含 `${PLUGIN_ROOT}` / `${PLUGIN_DATA}` 占位符或 `ag_server.py` 的条目防止误导入独立配置；在同步列表中标注「原宿主已停用」与「含插件占位符（不可直接导入）」。

Dual-harness Antigravity/Codex native MCP management via `ag_server.py` (UTF-8 stdio, `aux_pane` + `global` entrypoints, header harness switcher, bidirectional sync), plus self-exclusion and `${PLUGIN_ROOT}` / `${PLUGIN_DATA}` placeholder guards preventing broken imports into standalone configs.

[安装与回退 / Installation and rollback](https://github.com/rui93989663-arch/Codex-MCP-Center/blob/v2.0.1/docs/INSTALL.md)

# v2.0.0 · Cross-Platform & Antigravity

内置目录 122 项，其中精选市场 116 项。全目录有 48 项支持快捷接入（12 项 npm、21 项 Python、6 项 GitHub 源码、9 项 HTTPS）。精选市场有 47 项快捷接入，其中 20 项 Python。PlatformIO 的 Python 配方仅计入全目录。

发布后从[同一版本的 Assets](https://github.com/rui93989663-arch/Codex-MCP-Center/releases/tag/v2.0.0) 获取 `Codex-MCP-Center-v2.0.0-Windows.zip` 和 `SHA256SUMS.txt`，核对文件名及 SHA256 后再解压。同源校验不能替代签名。

- **可靠性修复**：后台部署完成后改为在锁内重新读取最新 `config.toml` 提交，消除并发修改竞态；Windows 清理孤立 Git 源码目录支持自动解除只读属性；`[mcp_servers.<id>.env]` 改为通用序列化；统一兼容 UTF-8 BOM 并使用锚定正则删除区块；`mcp` SDK 体检分支补齐多页分页；自定义本地服务现已支持体检与预算统计。
- **治理升级**：新增配置时光机（`backups/snaps/` 内容寻址快照 + 20 份轮转上限 + 变更记录一键恢复）；新增上下文预算护栏与工具级膨胀透视（`max_tool_tokens` / `top3_pct` + 切换预览一键按预算精简）；新增只读硬件与桥接诊断医生（STM32 工具链、串口列表、SolidWorks 年份与可选本地 TCP 端口探针）；项目组合支持覆盖更新与删除；版本更新弹窗新增一键回退至上一版本按钮。
- **生态与跨平台**：新增 Antigravity 配置迁移（扫描/粘贴 `mcp_config.json` 选择性导入与无密钥模板导出，暂不支持 Claude Code）；新增无密钥 `.codex-mcp.json` 团队清单导出与校验；新增 `.github/workflows/recipe-watch.yml` 每周目录与配方巡检；`install.py`、`deploy.py`、`center.py` 完成 POSIX 跨平台抽象。

Reliability fixes (race-free delayed deploy commits, read-only `.git` cleanup on Windows, generic `.env` TOML serialization, UTF-8 BOM handling, paginated SDK discovery, custom local server audits), governance upgrades (Config Time-Machine with 20-snapshot rotation, Budget Guardrail & tool-level bloat metrics, read-only Hardware & Bridge Doctor, profile delete/overwrite, UI rollback button), Antigravity `mcp_config.json` migration/export, `.codex-mcp.json` team manifests, weekly `recipe-watch.yml` workflow, and cross-platform POSIX support. Claude Code migration is not included yet.

[安装与回退 / Installation and rollback](https://github.com/rui93989663-arch/Codex-MCP-Center/blob/v2.0.0/docs/INSTALL.md)

# v1.9.1 · Windows

内置目录 122 项，其中精选市场 116 项。全目录有 48 项支持快捷接入（12 项 npm、21 项 Python、6 项 GitHub 源码、9 项 HTTPS）。精选市场有 47 项快捷接入，其中 20 项 Python。PlatformIO 的 Python 配方仅计入全目录。

发布后从[同一版本的 Assets](https://github.com/rui93989663-arch/Codex-MCP-Center/releases/tag/v1.9.1) 获取 `Codex-MCP-Center-v1.9.1-Windows.zip` 和 `SHA256SUMS.txt`，核对文件名及 SHA256 后再解压。同源校验不能替代签名。

界面升级为「丝印工作台」：双主题语义色板、位号底盘卡片、分段场景控件、更清晰的按钮层级与状态反馈、响应式导航与搜索、对话框与报告排版、空状态引导，以及键盘焦点、aria、减少动画与触控命中区改进。功能、目录数据与 1.9.0 相同。

Silkscreen Workbench visual refresh: dual-theme semantic tokens, silkscreen card badges, segmented scene controls, clearer action hierarchy and state feedback, responsive navigation and search, dialog/report typography, empty-state guidance, and accessibility, reduced-motion and touch-target improvements. No functional or catalog changes from 1.9.0.

[安装与回退 / Installation and rollback](https://github.com/rui93989663-arch/Codex-MCP-Center/blob/v1.9.1/docs/INSTALL.md)

# v1.9.0 · Windows

内置目录 122 项，其中精选市场 116 项。全目录有 48 项支持快捷接入（12 项 npm、21 项 Python、6 项 GitHub 源码、9 项 HTTPS）。精选市场有 47 项快捷接入，其中 20 项 Python。PlatformIO 的 Python 配方仅计入全目录。

发布后从[同一版本的 Assets](https://github.com/rui93989663-arch/Codex-MCP-Center/releases/tag/v1.9.0) 获取 `Codex-MCP-Center-v1.9.0-Windows.zip` 和 `SHA256SUMS.txt`，核对文件名及 SHA256 后再解压。同源校验不能替代签名。

新增内置 stdio 握手、工具声明预算与切换预览、配置变更时间线和本地体检报告。场景与互斥组由 `scenes.json` 统一维护，冲突只提醒。撤销仍限最近一次更改。

Built-in stdio discovery, measured tool budgets, switch previews, a local change timeline and Markdown health reports. Shared scene metadata powers advisory conflict warnings.

[安装与回退 / Installation and rollback](https://github.com/rui93989663-arch/Codex-MCP-Center/blob/v1.9.0/docs/INSTALL.md)

# v1.8.0 · Windows

内置目录 122 项，其中精选市场 116 项。全目录有 48 项支持快捷接入（12 项 npm、21 项 Python、6 项 GitHub 源码、9 项 HTTPS）。精选市场有 47 项快捷接入，其中 20 项 Python。PlatformIO 的 Python 配方仅计入全目录。

从[同一版本的 Assets](https://github.com/rui93989663-arch/Codex-MCP-Center/releases/tag/v1.8.0) 获取 `Codex-MCP-Center-v1.8.0-Windows.zip` 和 `SHA256SUMS.txt`，核对文件名及 SHA256 后再解压。同源校验不能替代签名。

新增同类硬件/桥接互斥冲突提醒（探针、串口、嘉立创 EDA 桥接、SolidWorks COM），支持切换预览一键同组消歧。新增「全量体检」与本地配置指纹缓存，记录工具数、粗估 tokens 与启动耗时（ms），并对高开销/高耗时服务发出预警。新增仅按变量名检查 `env_vars` 缺失状态，以及工作台一键清理已卸载服务的孤立运行目录。

Conflict guards for probe/serial/EDA/SolidWorks tools, batch health audit with startup latency and locally cached config-fingerprinted stats, secret-free missing `env_vars` checks, and orphan runtime directory cleanup.

[安装与回退 / Installation and rollback](https://github.com/rui93989663-arch/Codex-MCP-Center/blob/v1.8.0/docs/INSTALL.md)

# v1.7.0 · Windows

工程工作台新增文件名识别、环境切换预览和 MCP 工具声明开销估算。识别只在本地处理所选文件名；混合工程可选择匹配场景。批量切换修改用户级配置，重启生效，可撤销最近一次更改。检测会启动所选服务，不自动扫描设备。

Project recognition, reversible environment switching and tool schema estimates. Choose project files or paste names. Changes affect all projects; review before confirming. Estimates are not actual conversation usage.

[安装与回退 / Installation and rollback](https://github.com/rui93989663-arch/Codex-MCP-Center/blob/v1.7.0/docs/INSTALL.md)

# v1.6.0 · Windows

新增「工程工作台」：按 STM32 调试、嘉立创 EDA、SolidWorks、机器人联调、编程与测试分组。显示本机安装工具预检结果和未完成的部署。切换场景不会更改服务配置或连接设备。预检不验证硬件、许可证、网络或版本兼容性。

已安装 v1.5.x：选择「版本更新 → 安装最新稳定版」，完全退出并重启 Codex。打开「更多 → MCP 管理中心 v1.6.0 → 工程工作台」。

Engineering Workbench adds five task-oriented views, local prerequisite checks and links to unfinished deployments. Switching views does not enable services. Restart Codex after upgrading.

[安装与回退 / Installation and rollback](https://github.com/rui93989663-arch/Codex-MCP-Center/blob/v1.6.0/docs/INSTALL.md)

# v1.5.1 · Windows

Python 和 GitHub 源码部署新增实时进度条，每秒刷新步骤和用时。pip 或 Git 提供进度时显示当前文件或操作的百分比，不代表整个任务。重新打开页面可继续查看仍在运行的任务。远程 HTTPS 注册和 npm 启动时下载不经过此进度条。

v1.5.0 用户打开「版本更新 → 安装最新稳定版」，完成后完全退出并重启 Codex。

Python and GitHub source deployments now show live steps, elapsed time and available pip/Git progress. Reopen the panel to resume tracking a running job. For v1.5.0, choose 版本更新 → 安装最新稳定版 and restart Codex.

[安装与回退 / Installation and rollback](https://github.com/rui93989663-arch/Codex-MCP-Center/blob/v1.5.1/docs/INSTALL.md)

# v1.5.0 · Windows

新增管理中心稳定版检查、手动安装、可选每日自动更新、SHA256 校验及版本回退。新增 Logo、市场操作动图与双语安装教程。v1.4.0 用户请先运行 `python -I install.py --upgrade --check`，通过后运行 `python -I install.py --upgrade`。重启 Codex 生效。

Adds opt-in stable updates, checksum validation, rollback and an animated walkthrough. See [installation and migration](https://github.com/rui93989663-arch/Codex-MCP-Center/blob/v1.5.0/docs/INSTALL.md). Updates do not manage third-party MCP versions. UI: Simplified Chinese.

# v1.4.0 · Windows

新增 Python 隔离环境、固定 Git 提交的源码安装、远程 HTTPS 注册，以及可选社区订阅和投稿。116 项市场服务，47 项支持快捷接入。界面语言为简体中文。

Adds Python environments, pinned Git source builds, remote HTTPS registration and opt-in community listings. The catalog contains 116 services with 47 setup shortcuts. UI language: Simplified Chinese.

测试包括隔离配置读写、模拟安装任务、安装包干净注册和侧栏显示。未逐项实测第三方服务、现场硬件或云端授权。

Validation covers isolated configuration changes, simulated installer jobs, clean registration and sidebar rendering. Third-party services, physical devices and cloud sign-in were not individually verified.
