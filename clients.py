"""Antigravity MCP config import/export and secret-free .codex-mcp.json manifest helpers."""
import json
import os
import re
from pathlib import Path

EXCLUDED_EXPORT_IDS = frozenset({"sidebar-probe", "mcp-center", "node_repl"})
VALID_ID_RE = re.compile(r"^[\w-]+$")
PLACEHOLDER_RE = re.compile(r"\$\{[^}]+\}")
MAX_ENTRIES = 200
MAX_MANIFEST_ITEMS = 200


def antigravity_paths(home=None):
    """Return deduplicated existing non-empty Antigravity mcp_config.json paths."""
    base = Path(home) if home is not None else Path.home()
    candidates = []
    if home is None and os.environ.get("ANTIGRAVITY_HOME"):
        candidates.append(Path(os.environ["ANTIGRAVITY_HOME"]) / "mcp_config.json")
    candidates.extend([
        base / ".gemini" / "antigravity" / "mcp_config.json",
        base / ".gemini" / "config" / "mcp_config.json",
    ])
    plugins_dir = base / ".gemini" / "config" / "plugins"
    if plugins_dir.is_dir():
        candidates.extend(sorted(plugins_dir.glob("*/mcp_config.json")))
    seen = set()
    found = []
    for path in candidates:
        try:
            resolved = path.resolve()
        except OSError:
            continue
        if resolved in seen:
            continue
        seen.add(resolved)
        try:
            if resolved.is_file() and resolved.stat().st_size > 0:
                found.append(resolved)
        except OSError:
            continue
    return found


def _has_placeholders(cfg):
    values = []
    for field in ("command", "url", "serverUrl", "cwd"):
        val = cfg.get(field)
        if isinstance(val, str):
            values.append(val)
    args = cfg.get("args")
    if isinstance(args, list):
        values.extend(x for x in args if isinstance(x, str))
    return any(PLACEHOLDER_RE.search(v) for v in values)


def parse_antigravity(raw_text, source="antigravity"):
    """Parse Antigravity mcp_config.json into (safe_summaries, full_configs)."""
    data = json.loads(raw_text)
    if not isinstance(data, dict):
        raise ValueError("Invalid Antigravity config")
    servers = data.get("mcpServers")
    if not isinstance(servers, dict) or len(servers) > MAX_ENTRIES:
        raise ValueError("Invalid mcpServers object")
    summaries = []
    configs = {}
    for ident, cfg in servers.items():
        if not isinstance(ident, str) or not isinstance(cfg, dict):
            continue
        valid_id = bool(VALID_ID_RE.fullmatch(ident)) and ident not in EXCLUDED_EXPORT_IDS
        url = cfg.get("url") or cfg.get("serverUrl")
        if isinstance(url, str) and url.strip():
            transport = "HTTP"
            cmd_name = ""
            normalized = {"url": url.strip()}
        elif isinstance(cfg.get("command"), str) and cfg["command"].strip():
            transport = "本地"
            cmd = cfg["command"].strip()
            cmd_name = Path(cmd).name
            normalized = {"command": cmd}
            if isinstance(cfg.get("args"), list) and all(isinstance(x, str) for x in cfg["args"]):
                normalized["args"] = list(cfg["args"])
            if isinstance(cfg.get("cwd"), str) and cfg["cwd"].strip():
                normalized["cwd"] = cfg["cwd"].strip()
        else:
            continue
        env_raw = cfg.get("env")
        env_keys = []
        if isinstance(env_raw, dict):
            env_keys = sorted(k for k in env_raw if isinstance(k, str))
            clean_env = {k: str(v) for k, v in env_raw.items() if isinstance(k, str) and isinstance(v, (str, int, float, bool))}
            if clean_env:
                normalized["env"] = clean_env
        if cfg.get("disabled") is True:
            normalized["enabled"] = False
        has_ph = _has_placeholders(cfg)
        summaries.append({
            "id": ident,
            "source": source,
            "transport": transport,
            "command_name": cmd_name,
            "env_keys": env_keys,
            "has_placeholders": has_ph,
            "valid_id": valid_id,
        })
        if valid_id:
            configs[ident] = normalized
    return summaries, configs


def scan_antigravity(existing_codex_ids, raw_json=None, home=None):
    """Scan local Antigravity configs (or pasted raw_json) and return safe summaries."""
    existing = set(existing_codex_ids)
    items = []
    sources = []
    if raw_json and raw_json.strip():
        summaries, _ = parse_antigravity(raw_json, source="粘贴配置")
        items.extend(summaries)
        sources.append("粘贴配置")
    else:
        for path in antigravity_paths(home=home):
            source = path.parent.name if path.parent.name != "config" else "antigravity"
            try:
                text = path.read_text("utf-8-sig")
                summaries, _ = parse_antigravity(text, source=source)
            except Exception:
                continue
            items.extend(summaries)
            sources.append(source)
    seen = set()
    unique = []
    for item in items:
        key = (item["source"], item["id"])
        if key in seen:
            continue
        seen.add(key)
        item["already_in_codex"] = item["id"] in existing
        unique.append(item)
    return {"sources": sources, "items": unique}


def collect_antigravity_configs(raw_json=None, home=None):
    """Return merged valid {id: normalized_config} dict for import."""
    merged = {}
    if raw_json and raw_json.strip():
        _, configs = parse_antigravity(raw_json, source="粘贴配置")
        merged.update(configs)
        return merged
    for path in antigravity_paths(home=home):
        try:
            _, configs = parse_antigravity(path.read_text("utf-8-sig"), source=path.parent.name)
        except Exception:
            continue
        for k, v in configs.items():
            merged.setdefault(k, v)
    return merged


def export_antigravity_template(servers):
    """Export enabled Codex servers as a secret-free Antigravity mcp_config.json string."""
    out = {}
    for ident, cfg in servers.items():
        if ident in EXCLUDED_EXPORT_IDS or not isinstance(cfg, dict):
            continue
        if cfg.get("enabled", True) is False:
            continue
        entry = {}
        if isinstance(cfg.get("url"), str) and cfg["url"].strip():
            entry["serverUrl"] = cfg["url"].strip()
        elif isinstance(cfg.get("command"), str) and cfg["command"].strip():
            entry["command"] = cfg["command"].strip()
            if isinstance(cfg.get("args"), list):
                entry["args"] = [str(x) for x in cfg["args"]]
            if isinstance(cfg.get("cwd"), str) and cfg["cwd"].strip():
                entry["cwd"] = cfg["cwd"].strip()
        else:
            continue
        env_template = {}
        if isinstance(cfg.get("env"), dict):
            for name in cfg["env"]:
                if isinstance(name, str):
                    env_template[name] = "<SET_VALUE>"
        if isinstance(cfg.get("env_vars"), list):
            for name in cfg["env_vars"]:
                if isinstance(name, str):
                    env_template[name] = "<SET_VALUE>"
        if env_template:
            entry["env"] = env_template
        out[ident] = entry
    return json.dumps({"mcpServers": out}, ensure_ascii=False, indent=2)


def build_manifest(scene, rows, servers):
    """Build a secret-free .codex-mcp.json manifest from enabled servers."""
    required = []
    recommended = []
    env_vars = set()
    for r in rows:
        ident = r["id"]
        if ident in EXCLUDED_EXPORT_IDS:
            continue
        if r.get("installed") and r.get("active") and r.get("editable"):
            required.append(ident)
            cfg = servers.get(ident, {})
            if isinstance(cfg.get("env_vars"), list):
                env_vars.update(n for n in cfg["env_vars"] if isinstance(n, str))
            if isinstance(cfg.get("env"), dict):
                env_vars.update(n for n in cfg["env"] if isinstance(n, str))
    return {
        "schema": "codex-mcp-manifest/v1",
        "scene": scene or "custom",
        "required": sorted(set(required)),
        "recommended": sorted(set(recommended)),
        "env_vars": sorted(env_vars),
    }


def diff_manifest(raw_text, rows, servers):
    """Diff a .codex-mcp.json manifest against local installed/enabled services and env names."""
    data = json.loads(raw_text)
    if not isinstance(data, dict) or data.get("schema") != "codex-mcp-manifest/v1":
        raise ValueError("Invalid manifest schema")
    req = data.get("required") or []
    rec = data.get("recommended") or []
    evs = data.get("env_vars") or []
    if not all(isinstance(lst, list) and len(lst) <= MAX_MANIFEST_ITEMS and all(isinstance(x, str) for x in lst) for lst in (req, rec, evs)):
        raise ValueError("Invalid manifest lists")

    by_id = {r["id"]: r for r in rows}
    target_ids = list(dict.fromkeys([*req, *rec]))
    missing_install = []
    inactive = []
    active = []
    unknown = []
    for ident in target_ids:
        row = by_id.get(ident)
        if not row:
            unknown.append(ident)
        elif not row.get("installed"):
            missing_install.append(ident)
        elif not row.get("active"):
            inactive.append(ident)
        else:
            active.append(ident)

    present_env = set()
    for ident in target_ids:
        cfg = servers.get(ident, {})
        if isinstance(cfg.get("env"), dict):
            present_env.update(cfg["env"].keys())
    missing_env = sorted({name for name in evs if not os.environ.get(name) and name not in present_env})

    return {
        "scene": str(data.get("scene") or "custom"),
        "required": req,
        "recommended": rec,
        "missing_install": missing_install,
        "inactive": inactive,
        "active": active,
        "missing_env": missing_env,
        "unknown": unknown,
    }
