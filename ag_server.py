"""Antigravity MCP App entrypoint for Codex MCP Center v2.0.0."""
import argparse
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

parser = argparse.ArgumentParser(add_help=False)
parser.add_argument("--data-dir", default="")
args, _ = parser.parse_known_args()

data_dir = Path(args.data_dir).resolve() if args.data_dir else (HERE / "data")
data_dir.mkdir(parents=True, exist_ok=True)

import center  # noqa: E402
import deploy  # noqa: E402

# Route plugin state/backups/runtimes into Antigravity's persistent PLUGIN_DATA dir
# while managing Codex's user-level config.toml.
center.BASE = data_dir
center.BACK = data_dir / "backups"
center.HARNESS = "antigravity"
center.CFG = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex").resolve() / "config.toml"
deploy.ROOT = data_dir

SCENES = center.SCENES
CODE = center.CODE
TITLE = center.TITLE
URI = center.URI
VERSION = center.VERSION
snapshot = center.snapshot
action = center.action

RESOURCE = {
    "uri": URI,
    "name": TITLE,
    "mimeType": "text/html;profile=mcp-app",
    "_meta": {"ui": {"prefersBorder": False}},
}

OPS = [
    "open", "list", "harness", "test", "on", "off", "add", "undo", "favorite", "profile",
    "unprofile", "apply", "switch", "lookup", "import", "latest", "update",
    "remove", "deploy", "status", "channel", "sync", "upgrade", "clean",
    "budget", "restore", "doctor", "manifest", "migrate", "env", "report",
]

DESCRIPTIONS = {
    "open": "打开 MCP 管理中心（支持 Antigravity / Codex 双宿主管理与同步）",
    "harness": "切换当前管理的宿主环境（antigravity 或 codex）",
    "env": "写入单个服务的环境变量（不记录密钥值至日志或报告）",
    "add": "注册精选 npm 服务，启动时会下载并执行软件",
    "test": "启动已配置服务检查 MCP 握手",
    "on": "启用服务",
    "off": "停用服务",
    "undo": "还原最近一次配置",
    "profile": "保存或覆盖当前组合",
    "unprofile": "删除已保存组合",
    "apply": "切换全局组合",
    "switch": "批量切换已安装服务的用户级启停状态",
    "favorite": "切换收藏",
    "lookup": "查询 GitHub 和 npm",
    "import": "导入目录",
    "remove": "移除服务配置",
    "deploy": "下载、构建并注册固定来源的第三方服务或注册远程 URL",
    "channel": "订阅或取消公共目录",
    "sync": "同步公共目录元数据",
    "latest": "检查 npm 版本",
    "update": "更新 npm 固定版本",
    "upgrade": "检查、安装或回退管理中心稳定版，设置自动更新",
    "budget": "设置本地上下文 token 预算上限",
    "restore": "从本地历史快照恢复配置",
    "doctor": "只读检测硬件工具链、串口、SolidWorks 版本及可选本地桥接端口",
    "manifest": "导出或校验无密钥 .codex-mcp.json 团队清单",
    "migrate": "扫描 Antigravity 配置、导出模板或迁移选中服务至 Codex",
    "report": "生成本地体检与变更报告（不含密钥）",
    "clean": "清理已卸载服务的孤立运行目录",
}

tools = []
for op in OPS:
    if op == "open":
        meta = {
            "ui": {"visibility": ["model", "app"], "resourceUri": URI},
            "com.google.antigravity/ui": {
                "entrypoints": [
                    {"type": "aux_pane", "title": TITLE},
                    {"type": "global", "title": TITLE},
                ]
            },
        }
    else:
        meta = {"ui": {"visibility": ["app"], "resourceUri": URI}}

    write = op not in ("open", "list", "harness", "test", "latest", "lookup", "status", "report", "doctor", "manifest")
    schema = {"type": "object", "properties": {}, "additionalProperties": False}
    if op == "report":
        schema["properties"]["save"] = {"type": "string"}
    elif op in ("doctor", "manifest", "harness"):
        schema.update(
            properties={"key": {"type": "string"}, "target": {"type": "string"}},
            required=["key"],
        )
    elif op not in ("open", "list", "clean"):
        keys = ["rev"] if op == "undo" else ["key", "rev"]
        if op in ("import", "update", "profile", "migrate"):
            schema["properties"]["target"] = {"type": "string"}
        if op in ("import", "update"):
            keys.append("target")
        schema.update(
            properties={**schema["properties"], **{k: {"type": "string"} for k in keys}},
            required=keys,
        )
    elif op == "clean":
        schema.update(properties={"rev": {"type": "string"}}, required=["rev"])

    tools.append({
        "name": "center_" + op,
        "title": TITLE + " v" + VERSION if op == "open" else TITLE + " · " + op,
        "description": DESCRIPTIONS.get(op, "查看本地 MCP 服务"),
        "inputSchema": schema,
        "annotations": {
            "readOnlyHint": not write and op != "test",
            "destructiveHint": write,
            "openWorldHint": op in ("upgrade", "test", "add", "on", "lookup", "import", "latest", "update", "deploy", "sync", "channel"),
        },
        "_meta": meta,
    })

TOOL_NAMES = {t["name"] for t in tools}


def reply(method, params):
    if method == "initialize":
        return {
            "protocolVersion": params.get("protocolVersion", "2025-06-18"),
            "capabilities": {"tools": {}, "resources": {}},
            "serverInfo": {"name": "codex-mcp-center", "title": TITLE, "version": VERSION},
        }
    if method == "ping":
        return {}
    if method == "tools/list":
        return {"tools": tools}
    if method == "resources/list":
        return {"resources": [RESOURCE]}
    if method == "resources/templates/list":
        return {"resourceTemplates": []}
    if method == "resources/read" and params.get("uri") == URI:
        html = (CODE / "index.html").read_text("utf8")
        html = (
            html.replace("__VERSION__", VERSION)
            .replace("__SCENES__", json.dumps(SCENES).replace("<", r"\u003c"))
            .replace("__STATE__", json.dumps(snapshot()).replace("<", r"\u003c"))
        )
        return {"contents": [{**RESOURCE, "text": html}]}
    if method == "tools/call" and params.get("name") in TOOL_NAMES:
        op = params["name"][7:]
        try:
            result = action({**(params.get("arguments") or {}), "op": "list" if op == "open" else op})
            return {
                "structuredContent": result,
                "content": [{"type": "text", "text": json.dumps(result, ensure_ascii=False)}],
            }
        except Exception:
            return {
                "isError": True,
                "content": [{"type": "text", "text": "操作失败，请刷新后检查配置、权限或依赖。"}],
            }
    raise ValueError(f"Unsupported method: {method}")


if __name__ == "__main__":
    for line in sys.stdin.buffer:
        if not line.strip():
            continue
        req = json.loads(line)
        if "id" not in req:
            continue
        res = {"jsonrpc": "2.0", "id": req["id"]}
        try:
            res["result"] = reply(req["method"], req.get("params") or {})
        except Exception:
            res["error"] = {"code": -32603, "message": "MCP center request failed"}
        sys.stdout.buffer.write((json.dumps(res, ensure_ascii=False) + "\n").encode("utf8"))
        sys.stdout.buffer.flush()
