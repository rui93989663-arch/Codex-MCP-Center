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
