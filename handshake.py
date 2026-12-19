"""Bounded stdio MCP discovery. Never persist server output."""
import json
import os
import signal
import subprocess
import threading
import time

MAX_LINE = 4 << 20
MAX_PAGES = 20
MAX_TOOLS = 2000


def environment(v):
    names = ("SYSTEMROOT WINDIR PATH PATHEXT TEMP TMP COMSPEC USERPROFILE APPDATA "
             "LOCALAPPDATA HOMEDRIVE HOMEPATH PROGRAMFILES SYSTEMDRIVE"
             if os.name == "nt" else "PATH HOME TMPDIR LANG LC_ALL USER")
    env = {k: os.environ[k] for k in [*names.split(), *v.get("env_vars", [])] if k in os.environ}
    env.update(v.get("env", {}))
    return env


def discover(proc):
    def request(method, ident, params):
        msg = {"jsonrpc": "2.0", "method": method, "params": params}
        if ident is not None:
            msg["id"] = ident
        proc.stdin.write(json.dumps(msg).encode() + b"\n")
        proc.stdin.flush()
        while ident is not None:
            line = proc.stdout.readline(MAX_LINE + 1)
            if not line or len(line) > MAX_LINE:
                raise ValueError("Invalid stdio frame")
            try:
                reply = json.loads(line)
            except ValueError:
                continue
            if not isinstance(reply, dict) or reply.get("id") != ident or "method" in reply:
                continue
            if "error" in reply or not isinstance(reply.get("result"), dict):
                raise ValueError("Invalid MCP response")
            return reply["result"]

    request("initialize", 1, {"protocolVersion": "2025-06-18", "capabilities": {},
                              "clientInfo": {"name": "mcp-center", "version": "1"}})
    request("notifications/initialized", None, {})
    params = {}
    count = size = 0
    sizes = []
    for page in range(MAX_PAGES):
        result = request("tools/list", page + 2, params)
        batch = result.get("tools")
        if not isinstance(batch, list):
            raise ValueError("Missing tools")
        taken = batch[:MAX_TOOLS-count]
        for tool in taken:
            if not isinstance(tool, dict) or not isinstance(tool.get("name"), str):
                raise ValueError("Invalid tool")
            tool_len = len(json.dumps(tool, ensure_ascii=False, separators=(",", ":")).encode())
            sizes.append(tool_len)
            size += tool_len + 1
        count += len(taken)
        cursor = result.get("nextCursor")
        if cursor is not None and not isinstance(cursor, str):
            raise ValueError("Invalid cursor")
        partial = len(taken) < len(batch) or bool(cursor)
        if not cursor or count == MAX_TOOLS:
            break
        params = {"cursor": cursor}
    total_raw = sum(sizes)
    max_tool_tokens = (max(sizes) + 3) // 4 if sizes else 0
    top3_pct = min(100, round(sum(sorted(sizes, reverse=True)[:3]) * 100 / total_raw)) if total_raw else 0
    # Each tool includes one separator, leaving one bracket byte to add.
    return dict(tools=count, tokens=(size+4)//4 if count else 0,
                max_tool_tokens=max_tool_tokens, top3_pct=top3_pct,
                partial=partial, via="builtin")


def stop(proc):
    # Keep the parent alive until taskkill has enumerated its children.
    try:
        if os.name == "nt":
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)],
                           creationflags=subprocess.CREATE_NO_WINDOW, timeout=3,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        else:
            os.killpg(proc.pid, signal.SIGTERM)
            try:
                proc.wait(.2)
            except subprocess.TimeoutExpired:
                pass
            os.killpg(proc.pid, signal.SIGKILL)
    except (OSError, subprocess.TimeoutExpired):
        pass
    if proc.poll() is None:
        proc.kill()
    proc.wait()


def probe(v, timeout=18):
    started = time.monotonic()
    if not v.get("command"):
        raise ValueError("Missing command")
    options = (dict(creationflags=subprocess.CREATE_NO_WINDOW) if os.name == "nt"
               else dict(start_new_session=True))
    with subprocess.Popen([v["command"], *v.get("args", [])], cwd=v.get("cwd"),
                          env=environment(v), stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL, **options) as proc:
        stats = {}
        errors = []

        def exchange():
            try:
                stats.update(discover(proc))
            except Exception as exc:
                errors.append(exc)

        worker = threading.Thread(target=exchange, daemon=True)
        try:
            worker.start()
            worker.join(max(0, timeout - (time.monotonic()-started)))
            if worker.is_alive():
                raise TimeoutError
            if errors:
                raise errors[0]
            stats["ms"] = max(1, int((time.monotonic()-started)*1000))
            return stats
        finally:
            stop(proc)
            proc.stdin.close()
