"""DSH stdio JSON-RPC bridge for Codex MCP Center / Multi-Agent Ecosystem Hub.

Configures persistent state storage under `~/.dsh/mcp-ecosystem-hub-data` (or
`MCP_CENTER_HOME` when overridden) and safely tolerates machines where Codex's
`~/.codex/config.toml` does not yet exist.
"""
import argparse
import json
import os
import sys
from pathlib import Path

parser = argparse.ArgumentParser(add_help=False)
parser.add_argument("--core", required=True)
parser.add_argument("--data-dir", default="")
args, _ = parser.parse_known_args()

CORE = Path(args.core).resolve()
sys.path.insert(0, str(CORE))

if args.data_dir:
    data_dir = Path(args.data_dir).resolve()
elif os.environ.get("MCP_CENTER_HOME"):
    data_dir = Path(os.environ["MCP_CENTER_HOME"]).resolve()
else:
    dsh_home = Path(os.environ["DSH_HOME"]).resolve() if os.environ.get("DSH_HOME") else (Path.home() / ".dsh")
    data_dir = dsh_home / "mcp-ecosystem-hub-data"
data_dir.mkdir(parents=True, exist_ok=True)

import center  # noqa: E402
import deploy  # noqa: E402

center.BASE = data_dir
center.BACK = data_dir / "backups"
deploy.ROOT = data_dir
center.CFG = (Path(os.environ["CODEX_HOME"]).resolve() if os.environ.get("CODEX_HOME") else (Path.home() / ".codex")) / "config.toml"

# Prefer an existing host config if Codex config is absent, and never crash on
# read-only snapshot when a DSH-only user has neither Codex nor Antigravity yet.
if not center.CFG.exists() and center.AG_CFG.exists():
    center.HARNESS = "antigravity"

_orig_read_cfg_bytes = center.read_cfg_bytes


def _safe_read_cfg_bytes():
    path = center.active_cfg()
    if not path.exists():
        return b'{"mcpServers":{}}\n' if center.HARNESS == "antigravity" else b""
    return _orig_read_cfg_bytes()


center.read_cfg_bytes = _safe_read_cfg_bytes

OPS = [
    "open", "list", "harness", "test", "on", "off", "add", "undo", "favorite", "profile",
    "unprofile", "apply", "switch", "lookup", "import", "latest", "update",
    "remove", "deploy", "status", "channel", "sync", "upgrade", "clean",
    "budget", "restore", "doctor", "manifest", "migrate", "env", "report",
]
TOOL_NAMES = {f"center_{op}" for op in OPS}
RESOURCE = {"uri": center.URI, "name": center.TITLE, "mimeType": "text/html;profile=mcp-app"}


def reply(method, params):
    if method == "initialize":
        return {
            "protocolVersion": params.get("protocolVersion", "2025-06-18"),
            "capabilities": {"tools": {}, "resources": {}},
            "serverInfo": {"name": "dsh-mcp-ecosystem-hub", "title": center.TITLE, "version": center.VERSION},
        }
    if method == "ping":
        return {}
    if method == "resources/list":
        return {"resources": [RESOURCE]}
    if method == "resources/read" and params.get("uri") == center.URI:
        html = (CORE / "index.html").read_text("utf8")
        html = (
            html.replace("__VERSION__", center.VERSION)
            .replace("__SCENES__", json.dumps(center.SCENES).replace("<", r"\u003c"))
            .replace("__STATE__", json.dumps(center.snapshot()).replace("<", r"\u003c"))
        )
        return {"contents": [{**RESOURCE, "text": html}]}
    if method == "tools/call" and params.get("name") in TOOL_NAMES:
        op = params["name"][7:]
        try:
            result = center.action({**(params.get("arguments") or {}), "op": "list" if op == "open" else op})
            return {
                "structuredContent": result,
                "content": [{"type": "text", "text": json.dumps(result, ensure_ascii=False)}],
            }
        except Exception:
            return {"isError": True, "content": [{"type": "text", "text": "操作失败，请刷新后检查配置、权限或依赖。"}]}
    raise ValueError(f"Unsupported method: {method}")


for raw_line in sys.stdin.buffer:
    line = raw_line.strip()
    if not line:
        continue
    req = json.loads(line)
    if "id" not in req:
        continue
    res = {"jsonrpc": "2.0", "id": req["id"]}
    try:
        res["result"] = reply(req["method"], req.get("params") or {})
    except Exception:
        res["error"] = {"code": -32603, "message": "MCP center request failed"}
    print(json.dumps(res), flush=True)
