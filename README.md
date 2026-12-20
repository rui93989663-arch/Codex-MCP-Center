<img src="docs/logo.svg" width="84" alt="Codex MCP Center">

# Codex MCP Center · 多 Agent 生态中枢与 MCP 管理中心

[English](README.en.md) · [多 Agent 生态指南](docs/MULTI_AGENT.md) · [Antigravity 安装指南](docs/ANTIGRAVITY.md) · [DSH 插件](packages/dsh-plugin/README.md) · [社区投稿 / Contributing](CONTRIBUTING.md) · [版本说明](RELEASES.md)

在 Codex / Antigravity 侧栏一站式看清并管理本机主流 Coding Agent（**Codex / Antigravity / Claude Code / DeepSeek Harness / 共享 `~/.agents`**）的 MCP、Skills、规则/Hooks 与上下文开销。内置目录共 122 项（catalog.json 29 项，market.json 93 项），其中 116 项进入精选市场，覆盖嵌入式、嘉立创 EDA、SolidWorks、开发工具等方向。全目录有 48 项支持快捷接入，包含 12 项 npm（内置 4 项，目录补充 8 项）和 recipes.json 的 36 条配方（21 项 Python、6 项 GitHub 源码、9 项远程 HTTPS）。精选市场有 47 项快捷接入，其中 20 项 Python。PlatformIO 的 Python 配方仅计入全目录。数量指接入配方，不是全部实机验证通过的数量。

**v2.4.0 · 跨平台（Windows 优先）**　界面为简体中文。v2.4.0 正式升级为 **MCP & Skills 双核集成管理中枢**，采用「**MCP 服务 / Skills 技能 / 多 Agent 生态**」三大平行主工作区与精简去冗余的探针台界面：在 **Skills 技能** 工作区支持 10 大功能域自动分类、自定义分类/标签/收藏/备注（本地 `skill_meta.json`，不改 `SKILL.md`）、按来源宿主/用户与插件性质/功能分类/漂移状态/标签多维筛选、分组折叠与批量安全补齐（仅原子复制缺失 `SKILL.md`、绝不覆盖）；延续 **多 Agent 生态** 5 大来源全景雷达、规则与 Hooks 透视、三维上下文总账（规则 + 技能索引 + 实测 MCP）、Claude Code / DeepSeek Harness 无密钥导出与 `env_vars` 安全导入，以及支持 DSH 0.2.3+ 宿主路由准入的零依赖 **DeepSeek Harness (`dsh`) 原生插件子包**（`packages/dsh-plugin`，包名 `dsh-mcp-ecosystem-hub@2.4.0`；详见 [多 Agent 生态指南](docs/MULTI_AGENT.md)、[DSH 插件说明](packages/dsh-plugin/README.md) 与 [Antigravity 安装指南](docs/ANTIGRAVITY.md)）。全过程纯离线、白名单只读，严禁打开 `~/.claude/settings.json`。项目组合切换用户级启停状态，不是项目隔离。订阅社区目录时填入发布仓库的 `owner/repo`，默认不订阅。

**工程工作台** · 在「我的收藏」旁进入，按 STM32 调试、嘉立创 EDA、SolidWorks、机器人联调、编程与测试筛选工具。可查看安装前置工具、互斥冲突提醒和中断任务；支持清理已卸载服务的闲置运行目录。切换场景只筛选，不修改启停配置。

选择「识别工程」提供文件、目录或逐行粘贴文件名。不读取文件内容。识别用于推荐，不会自动接管当前工程。用「一键切换环境」核对勾选、互斥组和差异；全局更改在重启后生效，支持撤销上次更改。自动保留未列出的服务。

「全量体检」与单项「检测」会启动所选服务并获取工具声明与启动耗时（ms），按返回的工具 JSON 字节数 ÷ 4 粗估 tokens（截断时仅计已取首批），结果按配置指纹缓存在本地。支持仅按变量名检查 `env_vars` 缺失项，不读取或回显密钥值。

Python 和 GitHub 源码部署时，进度条每秒刷新步骤和用时。百分比对应当前文件或 Git 操作。重新打开页面可继续查看运行中的任务。

非官方、本地 stdio MCP App，需要支持 global 侧栏入口的 Codex 桌面版。不是独立桌面程序。
![操作示意：搜索并收藏](docs/demo.svg)

## 安装

[下载 Windows 版与校验文件](https://github.com/rui93989663-arch/Codex-MCP-Center/releases/latest) · [详细安装、旧版迁移与回退教程](docs/INSTALL.md)

v1.5.x–v2.3.x 用户可在稳定版发布后直接更新。手动安装请校验 `Codex-MCP-Center-v2.4.0-Windows.zip` 并解压到 `center-240`；DSH 用户可直接安装 Release 附带的 `dsh-mcp-ecosystem-hub-2.4.0.tgz`。

**已有 v1.4.0？** 请按教程运行一次 `python -I install.py --upgrade`。新版可在「版本更新」开启自动更新，默认关闭。以下为首次安装步骤。

1. 安装并至少启动一次 Codex Desktop，确认能使用 Codex CLI，准备 Python 3.13（最低 3.11，单个服务要求可能更高）。按教程核对同一版本的 ZIP 文件名与 SHA256 后解压至普通目录，不要直接在压缩包内运行。
2. 在解压目录打开 PowerShell，审查脚本后运行 `python -I install.py --check`，再运行 `python -I install.py`。无需管理员权限。遇到重复注册会停止，不要覆盖已有目录。
3. 完全退出并重开 Codex，点击「更多 → MCP 管理中心 v2.4.0」。侧栏入口由客户端提供，不保证所有客户端/账户都支持。全新安装注册为 `mcp-center`。迁移保留原注册名和目录，旧名 `sidebar-probe` 继续有效。
4. 按需安装 Git、Node.js LTS（含 npm/npx）。

检测会启动服务，优先使用已安装的 Python `mcp` SDK。仅在导入失败时使用标准库内置 stdio 握手（`initialize`、初始化通知、`tools/list`），不调用工具。远程 HTTPS 服务请在 Codex 中验证，不支持本地 stdio 握手。

「工程工作台 → 变更与报告」展示用户配置变更与最近十次成功体检的预算趋势，每项体检单独记一次。预算仅汇总已启用且可检测的本地服务，未测项不计入。按工具声明 UTF-8 字节数 ÷ 4 向上取整粗估 tokens，非实际对话用量。SDK 分页只计首批，内置握手最多取 20 页或 2000 个工具。

安装根的 `journal.jsonl` 最多保留 500 条或 256 KiB。报告默认预览，可保存至安装根 `reports/`。账本和报告不写入全局配置，不保存密钥、命令参数、URL、环境变量值或工具名。审计独立于备份，撤销仍限最近一次更改。
5. 取消注册：`codex mcp remove mcp-center`（旧名请用 `codex mcp remove sidebar-probe`），然后重启。不会移除用本工具添加的服务、缓存或用户数据。
## 权限与限制
本工具可更改用户级 config.toml，影响所有项目。操作前会存完整配置备份，可能含密钥。不要分享整个安装目录。手动注册的自定义服务不会自动接管。启用、握手和外部应用可用是三种状态。
* npm 在服务启动时下载并运行。Python 与源码在确认后下载并安装到独立目录，检查启动文件成功后写入配置，保持 Codex 打开并等候完成。只固定主包版本或 Git 提交，不锁定全部传递依赖。源码、依赖安装及运行均可执行第三方代码，虚拟环境不是沙箱。请自行审查项目与许可证。
* 远程类型写入固定 HTTPS 地址，不代登录；重启后在设置 → MCP 服务器中授权，或使用 codex mcp login 服务ID。按需配置额外 OAuth、令牌或数据库地址。对外调用可能发送工具参数。
* Windows 的代理、路径长度、运行库、Git、SDK 和外部许可证可能影响部署。嘉立创需 EDA 端扩展、Bridge 或 easyeda CLI；SW 需本机 COM 与匹配版本；ROS 需 rosbridge，STM32 调试需探针和驱动。勿同时启动互斥的 COM 或串口服务。安装不等于硬件验收。
* 第三方 MCP 仅 npm 提供版本检查。移除注册保留运行目录和缓存。自定义 GitHub 导入仅支持匹配既有目录或可核验的 npm 根包；源码安装只接受随版本发布的固定配方，不接受社区上传命令。
## 共享与社区目录
将本发布包的内容放入你自己的公开 GitHub 仓库根目录（默认分支 main），确认有权发布后创建 Release 并附 ZIP 与 SHA256。配置 main 分支保护，要求 PR、维护者批准和校验通过。不要授予投稿人直接写入 main 的权限。
用户在「社区目录与投稿」填写 owner/repo 订阅。点击投稿跳转到 GitHub，Fork、编辑 community.json 数组并发起 PR。示例：
```json
[{"title":"示例工具","repo":"owner/project","desc":"中文用途及依赖","cat":"嵌入式"}]
```
只接受这四个字段，不上传代码、二进制、密钥、安装命令或私有项目资料。维护者核对真实仓库、维护状态、许可、权限、网络行为与安全风险。运行 python community.py 校验；建议仅允许改 community.json 的投稿，并审查 Actions 工作流。校验格式不代表可信。
合并后，订阅者在页面可见且空闲时每 5 分钟检查一次，也可手动刷新；GitHub CDN 可能延迟。同步失败保留上次结果，重复仓库以本地目录为准。社区条目仅展示；转成可执行配方需要维护者审核并另发版本。订阅不会升级插件代码。
