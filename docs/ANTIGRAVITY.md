# Antigravity 原生插件安装指南

MCP 管理中心从 `v2.1.0` 起支持通过 `install.py` 一键部署为 **Antigravity 原生 MCP App 插件**，并在启动后自动以 `Antigravity` 模式读取与管理该宿主的全部 MCP。

## 1. 一键安装

在解压后的发行包目录运行：

```powershell
# 仅预检
python -I install.py --target antigravity --check

# 安装到 ~/.gemini/config/plugins/codex-mcp-center
python -I install.py --target antigravity

# 同时安装 Codex 与 Antigravity
python -I install.py --target all
```

安装完成后，刷新 MCP 服务器列表或重启一次 Antigravity，即可在 **侧边面板「+」菜单** 或 **左侧全局导航栏** 中打开 **MCP 管理中心**。

## 2. 双宿主切换与同步

- **在 Antigravity 中打开时**：默认管理 `~/.gemini/config/mcp_config.json` 与 `~/.gemini/config/plugins/*/mcp_config.json`（插件内置 MCP 只读展示，自动排除插件自身）。
- **顶部切换器**：右上角 `Antigravity` / `Codex` 按钮可随时切换视图。
- **从 Codex 同步**：支持勾选「导入时自动启用（不继承原宿主的停用状态）」，且自动拦截含 `${PLUGIN_ROOT}` / `${PLUGIN_DATA}` 占位符的条目。

## 3. 重要说明：`tools disabled` 状态

Antigravity 出于安全边界，将每个 MCP 服务的最终启用开关保存在受保护的内部状态中。如果在管理中心启用服务后，Antigravity 原生列表仍显示 `tools disabled`，请在原生列表对应条目右侧点击 **`⋮` → 启用** 确认一次即可立即生效。
