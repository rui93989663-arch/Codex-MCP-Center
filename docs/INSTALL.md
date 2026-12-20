# Windows 安装与升级 · Installation

[下载稳定版 / Latest stable](https://github.com/rui93989663-arch/Codex-MCP-Center/releases/latest) · [English instructions](#english)

## 1 · 准备和校验

安装 Python 3.11 以上版本（推荐 3.13），启动一次支持全局 MCP App 入口的 Codex Desktop。普通用户打开 PowerShell，确认 `python -V` 和 `codex --version` 可用。安装器也会尝试定位 Microsoft Store 版 Codex。

从同一个 Release 的 Assets 下载 `Codex-MCP-Center-v2.4.0-Windows.zip` 和 `SHA256SUMS.txt`，放在同一文件夹。以下以 v2.4.0 为例，在该文件夹中运行：

```powershell
$zip = 'Codex-MCP-Center-v2.4.0-Windows.zip'
$sum = (Get-Content -LiteralPath .\SHA256SUMS.txt -Raw -ErrorAction Stop).Trim() -split '\s+'
if ($sum.Count -ne 2 -or $sum[1] -cne $zip -or $sum[0] -notmatch '^[0-9a-f]{64}$' -or
    (Get-FileHash -LiteralPath $zip -Algorithm SHA256 -ErrorAction Stop).Hash -ne $sum[0]) { throw 'SHA256 or filename mismatch' }
Expand-Archive -LiteralPath $zip -DestinationPath .\center-240
cd .\center-240\Codex-MCP-Center
```

校验失败就停止。同源校验只能检测不一致，不是独立签名。请审阅解压后的脚本。

## 2 · 选择安装方式

稳定版发布后，已安装 v1.5.x–v2.3.x：直接在管理中心选择「版本更新 → 安装最新稳定版」，然后重启 Codex。无需运行安装脚本。

首次安装注册为 `mcp-center`。迁移未修改的 v1.4.0 时保留原目录和注册名（`sidebar-probe` 或 `mcp-center`）。同时存在两种注册名时迁移会停止。

首次安装：

```powershell
python -I install.py --check
python -I install.py
codex mcp get mcp-center
```

已安装标准 v1.4.0 或早期 sidebar-probe 版：先退出 Codex，保留原目录，不要重复注册。

```powershell
python -I install.py --upgrade --check
python -I install.py --upgrade
```

仅支持原版 v1.4.0 入口和标准注册路径。预检失败请勿强行覆盖。迁移保留旧入口、收藏、备份和运行目录。

## 3 · 打开和验证

完全退出并重新启动 Codex → 左侧「更多」→「MCP 管理中心 v2.4.0」。点击「工程工作台」，确认可切换五个场景；点击顶部「Skills 技能」与「多 Agent 生态」（或按 `Ctrl+K` 快速跳转），查看多维技能分类、多 Agent 概览、规则与上下文总账（详见 [多 Agent 生态指南](MULTI_AGENT.md)）。再打开「全部服务」，搜索 PlatformIO，点星标并在「我的收藏」核对。若注册成功却没有入口，检查自定义边栏、客户端版本和 MCP 启用状态。客户端不支持入口时，重复安装无效。

## 4 · 更新和回退

「版本更新」→「检查更新」只查询；「安装最新稳定版」立即尝试下载并切换。可选「开启自动更新」：下次打开管理中心时检查，以后每 24 小时最多一次。默认关闭。仅信任本项目 GitHub Releases，不升级第三方 MCP 或稳定启动器。校验通过后新进程使用新版，请完全重启 Codex。网络失败可手动重试。

已有上一版本时，退出 Codex 后在 PowerShell 运行以下命令。新安装目录为 mcp-center；迁移安装要把最后的目录名换成 mcp-center-1.4.0 或 sidebar-probe。回退会关闭自动更新。不要删除 versions 目录。

```powershell
$base = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $env:USERPROFILE '.codex' }
python -I (Join-Path $base 'mcp\mcp-center\server.py') --rollback
```

取消注册：`codex mcp remove mcp-center`（早期版本使用实际注册名 sidebar-probe）。配置备份可能含密钥，请勿上传安装目录。

## English

1. Start Codex Desktop once. Check Python 3.11+ and Codex CLI. Download both Windows ZIP and SHA256SUMS.txt from the same release. Run the first block above in the download folder; stop on mismatch. Review the code before running it.
2. Use the first block in section 2 for a new installation, or the second for an unmodified 1.4.0 installation after quitting Codex. New installs register as `mcp-center`. Migration preserves the original name, including `sidebar-probe`. Never run both. Restart and open **More → MCP 管理中心**. In **全部服务**, search for PlatformIO and try the star. Registration alone does not guarantee sidebar support.
3. **版本更新** → **检查更新** checks only; **安装最新稳定版** installs now. **开启自动更新** opts in to stable updates on page open at most once every 24 hours. This trusts code from the upstream releases; SHA256 from the same release is not a signature. Restart to load the new version. Community listings, external tools and the launcher are separate.
4. If a previous version exists, quit Codex and use the rollback block in section 4. Substitute the original installation folder for migrated installs. Rollback disables automatic updates. To unregister only, use `codex mcp remove mcp-center` or the original registration name.

## 体检与审计

检测会启动服务，优先使用已安装的 Python `mcp` SDK。仅在导入失败时使用标准库内置 stdio 握手（`initialize`、初始化通知、`tools/list`），不调用工具。远程 HTTPS 服务请在 Codex 中验证，不支持本地 stdio 握手。

「工程工作台 → 变更与报告」展示用户配置变更与最近十次成功体检的预算趋势，每项体检单独记一次。预算仅汇总已启用且可检测的本地服务，未测项不计入。按工具声明 UTF-8 字节数 ÷ 4 向上取整粗估 tokens，非实际对话用量。SDK 分页只计首批，内置握手最多取 20 页或 2000 个工具。

安装根的 `journal.jsonl` 最多保留 500 条或 256 KiB。报告默认预览，可保存至安装根 `reports/`。账本和报告不写入全局配置，不保存密钥、命令参数、URL、环境变量值或工具名。审计独立于备份，撤销仍限最近一次更改。
