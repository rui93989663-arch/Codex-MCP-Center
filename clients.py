"""Antigravity MCP config import/export, .codex-mcp.json manifest, and multi-agent ecosystem helpers."""
import hashlib
import json
import os
import re
import stat
import tempfile
import time
import tomllib
from pathlib import Path

HOME = None
EXCLUDED_EXPORT_IDS = frozenset({"sidebar-probe", "mcp-center", "node_repl"})
VALID_ID_RE = re.compile(r"^[\w-]+$")
PLACEHOLDER_RE = re.compile(r"\$\{[^}]+\}")
ENV_KEY_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]{0,127}$")
SKILL_NAME_RE = re.compile(r"^[\w .-]{1,64}$")
WINDOWS_RESERVED_RE = re.compile(r"^(?:CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\.|$)", re.I)
SECRET_ARG_RE = re.compile(r"(?:api[_-]?key|token|secret|password|authorization|bearer|credential)", re.I)
YAML_SKIP_KEY_RE = re.compile(r"^(?:env|headers|.*token.*|.*key.*|.*secret.*|password|authorization|credential|cookie)$", re.I)
MAX_ENTRIES = 200
MAX_MANIFEST_ITEMS = 200
MAX_CFG_BYTES = 2 * 1024 * 1024
MAX_TEXT_BYTES = 256 * 1024
MAX_SKILLS_PER_SOURCE = 200
MAX_PLUGINS_PER_SOURCE = 50
MAX_RULES_PER_SOURCE = 100
MAX_IMPORT_IDS = 50
AGENT_ORDER = ("codex", "antigravity", "claude", "dsh", "agents")
AGENT_LABELS = {
    "codex": "Codex",
    "antigravity": "Antigravity",
    "claude": "Claude Code",
    "dsh": "DeepSeek Harness",
    "agents": "共享 ~/.agents",
}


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
        if resolved in seen or resolved.parent.name == "codex-mcp-center":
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
        if valid_id and not has_ph:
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


def scan_codex(existing_ag_ids, cfg_path):
    """Safely scan Codex config.toml and return secret-free summaries for syncing into Antigravity."""
    import tomllib
    existing = set(existing_ag_ids)
    items = []
    if not cfg_path or not Path(cfg_path).is_file():
        return {"sources": [], "items": []}
    data = tomllib.loads(Path(cfg_path).read_text("utf-8-sig"))
    servers = data.get("mcp_servers") or {}
    for ident, cfg in servers.items():
        if not isinstance(ident, str) or not isinstance(cfg, dict) or ident in EXCLUDED_EXPORT_IDS:
            continue
        args = cfg.get("args") or []
        if ident == "center" and isinstance(args, list) and any("ag_server.py" in str(a) for a in args):
            continue
        valid_id = bool(VALID_ID_RE.fullmatch(ident))
        url = cfg.get("url")
        if isinstance(url, str) and url.strip():
            transport = "HTTP"
            cmd_name = ""
        elif isinstance(cfg.get("command"), str) and cfg["command"].strip():
            transport = "本地"
            cmd_name = Path(cfg["command"].strip()).name
        else:
            continue
        env_keys = sorted(
            set(cfg["env"].keys() if isinstance(cfg.get("env"), dict) else ())
            | set(n for n in (cfg.get("env_vars") or []) if isinstance(n, str))
        )
        items.append({
            "id": ident,
            "source": "codex",
            "transport": transport,
            "command_name": cmd_name,
            "env_keys": env_keys,
            "has_placeholders": _has_placeholders(cfg),
            "disabled": cfg.get("enabled", True) is False,
            "valid_id": valid_id,
            "already_in_codex": ident in existing,
        })
    return {"sources": ["codex"], "items": items}


def collect_codex_configs(cfg_path):
    """Return normalized {id: ag_server_cfg} dict read from Codex config.toml."""
    import tomllib
    merged = {}
    if not cfg_path or not Path(cfg_path).is_file():
        return merged
    data = tomllib.loads(Path(cfg_path).read_text("utf-8-sig"))
    servers = data.get("mcp_servers") or {}
    for ident, cfg in servers.items():
        if not isinstance(ident, str) or not isinstance(cfg, dict) or ident in EXCLUDED_EXPORT_IDS:
            continue
        args = cfg.get("args") or []
        if ident == "center" and isinstance(args, list) and any("ag_server.py" in str(a) for a in args):
            continue
        if _has_placeholders(cfg):
            continue
        if not VALID_ID_RE.fullmatch(ident):
            continue
        url = cfg.get("url")
        if isinstance(url, str) and url.strip():
            norm = {"serverUrl": url.strip()}
        elif isinstance(cfg.get("command"), str) and cfg["command"].strip():
            norm = {"command": cfg["command"].strip()}
            if isinstance(cfg.get("args"), list) and all(isinstance(x, str) for x in cfg["args"]):
                norm["args"] = list(cfg["args"])
            if isinstance(cfg.get("cwd"), str) and cfg["cwd"].strip():
                norm["cwd"] = cfg["cwd"].strip()
        else:
            continue
        if isinstance(cfg.get("env"), dict) and cfg["env"]:
            norm["env"] = {str(k): str(v) for k, v in cfg["env"].items() if isinstance(k, str)}
        if cfg.get("enabled", True) is False:
            norm["disabled"] = True
        merged[ident] = norm
    return merged


# ---------------------------------------------------------------------------
# Multi-Agent Ecosystem Hub (v2.3.0): strict whitelist, zero-secret, offline
# ---------------------------------------------------------------------------

def _base_home(home=None):
    if home is not None:
        return Path(home)
    if HOME is not None:
        return Path(HOME)
    return Path.home()


def _resolve_roots(home=None, codex_home=None, ag_cfg=None, ag_plugins=None):
    base = _base_home(home)
    use_env = home is None and HOME is None
    if codex_home is not None:
        codex_root = Path(codex_home)
    elif use_env and os.environ.get("CODEX_HOME"):
        codex_root = Path(os.environ["CODEX_HOME"])
    else:
        codex_root = base / ".codex"
    ag_config = Path(ag_cfg).parent if ag_cfg is not None else (base / ".gemini" / "config")
    ag_plugins_dir = Path(ag_plugins) if ag_plugins is not None else (ag_config / "plugins")
    return {
        "base": base,
        "codex": codex_root,
        "antigravity": ag_config,
        "antigravity_alt": base / ".gemini" / "antigravity",
        "antigravity_cfg": Path(ag_cfg) if ag_cfg is not None else (ag_config / "mcp_config.json"),
        "antigravity_plugins": ag_plugins_dir,
        "claude": base / ".claude",
        "claude_json": base / ".claude.json",
        "dsh": base / ".dsh",
        "agents": base / ".agents",
    }


def _logical_path(path, roots):
    p = Path(path)
    base = roots["base"]
    for prefix, root in (
        ("~", base),
        ("$CODEX_HOME", roots["codex"]),
        ("~/.gemini/config", roots["antigravity"]),
    ):
        try:
            rel = p.relative_to(root)
            rel_s = rel.as_posix()
            return prefix if rel_s == "." else f"{prefix}/{rel_s}"
        except ValueError:
            pass
        try:
            rel = p.resolve().relative_to(root.resolve())
            rel_s = rel.as_posix()
            return prefix if rel_s == "." else f"{prefix}/{rel_s}"
        except (ValueError, OSError):
            pass
    return f"~/{p.name}"


def _is_link_or_junction(path):
    try:
        if path.is_symlink():
            return True
        isj = getattr(os.path, "isjunction", None)
        if os.name == "nt" and not isj and os.path.lexists(path):
            return bool(os.lstat(path).st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT)
        if isj and isj(path):
            return True
    except OSError:
        return True
    return False


def _has_symlink_segment(path, root):
    """Return True if path or any segment strictly inside root (up to root itself) is a symlink or NTFS junction."""
    if _is_link_or_junction(root):
        return True
    cur = Path(path)
    checked = []
    for _ in range(32):
        checked.append(cur)
        if cur == root:
            break
        parent = cur.parent
        if parent == cur:
            break
        cur = parent
    for node in checked:
        if _is_link_or_junction(node):
            return True
    return False


def _safe_read_bytes(path, root, max_bytes):
    """Read file bytes only if non-symlink, strictly inside root, regular file, and <= max_bytes."""
    p = Path(path)
    r = Path(root)
    if not os.path.lexists(p):
        return None, "missing"
    if _has_symlink_segment(p, r):
        return None, "symlink_refused"
    try:
        resolved = p.resolve(strict=True)
        root_resolved = r.resolve(strict=True)
        if not resolved.is_relative_to(root_resolved):
            return None, "outside_root"
        st = os.lstat(p)
        if not stat.S_ISREG(st.st_mode):
            return None, "not_file"
        if st.st_size > max_bytes:
            return None, "too_large"
        flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)
        fd = os.open(p, flags)
        try:
            chunks = []
            total = 0
            while True:
                chunk = os.read(fd, 32768)
                if not chunk:
                    break
                total += len(chunk)
                if total > max_bytes:
                    return None, "too_large"
                chunks.append(chunk)
            return b"".join(chunks), "ok"
        finally:
            os.close(fd)
    except OSError:
        return None, "read_error"


def _estimate_tokens(byte_len):
    return (byte_len + 3) // 4 if byte_len > 0 else 0


def _is_safe_skill_name(name):
    if not isinstance(name, str) or not name or name != name.strip():
        return False
    if name in (".", "..") or name.startswith(".") or name.endswith("."):
        return False
    if any(ch in name for ch in ("/", "\\", ":", "\x00", "\r", "\n")):
        return False
    if not SKILL_NAME_RE.fullmatch(name):
        return False
    if WINDOWS_RESERVED_RE.match(name):
        return False
    return True


def _secret_like_args(args):
    if not isinstance(args, list):
        return False
    return any(isinstance(a, str) and SECRET_ARG_RE.search(a) for a in args)


def _clean_env_keys(cfg):
    keys = set()
    env = cfg.get("env")
    if isinstance(env, dict):
        for k in env:
            if isinstance(k, str) and ENV_KEY_RE.fullmatch(k):
                keys.add(k)
    ev = cfg.get("env_vars")
    if isinstance(ev, list):
        for k in ev:
            if isinstance(k, str) and ENV_KEY_RE.fullmatch(k):
                keys.add(k)
    return sorted(keys)


def _unquote_yaml(val):
    s = val.strip()
    if len(s) >= 2 and ((s[0] == '"' and s[-1] == '"') or (s[0] == "'" and s[-1] == "'")):
        inner = s[1:-1]
        if s[0] == '"':
            return inner.replace('\\"', '"').replace("\\\\", "\\")
        return inner.replace("''", "'")
    # Strip trailing unquoted comment
    if " #" in s:
        s = s.split(" #", 1)[0].strip()
    return s


def _parse_yaml_flow_list(val):
    s = val.strip()
    if s.startswith("["):
        end_idx = s.rfind("]")
        if end_idx != -1:
            tail = s[end_idx + 1:].strip()
            if not tail or tail.startswith("#"):
                s = s[:end_idx + 1]
    if not (s.startswith("[") and s.endswith("]")):
        return None
    try:
        parsed = json.loads(s)
        if isinstance(parsed, list) and all(isinstance(x, str) for x in parsed):
            return parsed
    except Exception:
        pass
    inner = s[1:-1].strip()
    if not inner:
        return []
    parts = [p.strip() for p in inner.split(",")]
    return [_unquote_yaml(p) for p in parts if p]


def _parse_dsh_yaml_mcp(text):
    """Restricted stdlib-only parser for ~/.dsh/settings.yaml mcp_servers/mcpServers block.

    Never stores env values, headers, tokens, keys, secrets, passwords, authorization, or cookies.
    Returns (servers_dict, warning_or_none).
    """
    servers = {}
    warning = None
    lines = text.splitlines()
    in_mcp = False
    srv_indent = None
    cur_id = None
    cur_cfg = None
    cur_field_indent = None
    list_field = None
    list_indent = None
    env_indent = None
    skip_indent = None

    for raw_line in lines:
        if "\x00" in raw_line:
            warning = "~/.dsh/settings.yaml 含不可解析字节，已跳过部分内容"
            break
        if "\t" in raw_line[:len(raw_line) - len(raw_line.lstrip(" \t"))]:
            warning = "~/.dsh/settings.yaml 含非法缩进制表符，已跳过异常行"
            continue
        stripped = raw_line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        indent = len(raw_line) - len(raw_line.lstrip(" "))

        if not in_mcp:
            if indent == 0 and stripped.split(":", 1)[0].strip() in ("mcp_servers", "mcpServers") and ":" in stripped:
                rest = stripped.split(":", 1)[1].strip()
                if rest and not rest.startswith("#") and rest != "{}":
                    warning = "~/.dsh/settings.yaml mcp_servers 格式受限，仅支持块级映射"
                    continue
                in_mcp = True
            continue

        # Leaving top-level mcp_servers block
        if indent == 0:
            break

        # Skip sub-block under sensitive keys (headers/token/secret/password/etc.)
        if skip_indent is not None:
            if indent > skip_indent:
                continue
            skip_indent = None

        # Inside env block: capture ONLY key names, NEVER values
        if env_indent is not None:
            if indent > env_indent:
                if ":" in stripped and not stripped.startswith("-"):
                    ek = _unquote_yaml(stripped.split(":", 1)[0].strip())
                    if ENV_KEY_RE.fullmatch(ek) and cur_cfg is not None:
                        cur_cfg.setdefault("env_vars", [])
                        if ek not in cur_cfg["env_vars"]:
                            cur_cfg["env_vars"].append(ek)
                continue
            env_indent = None

        # Inside list field (args / env_vars)
        if list_field is not None:
            if indent > list_indent and stripped.startswith("-"):
                item = _unquote_yaml(stripped[1:].strip())
                if cur_cfg is not None and item:
                    if list_field == "args":
                        cur_cfg.setdefault("args", []).append(item)
                    elif list_field == "env_vars" and ENV_KEY_RE.fullmatch(item):
                        cur_cfg.setdefault("env_vars", [])
                        if item not in cur_cfg["env_vars"]:
                            cur_cfg["env_vars"].append(item)
                continue
            elif indent == list_indent and stripped.startswith("-"):
                item = _unquote_yaml(stripped[1:].strip())
                if cur_cfg is not None and item:
                    if list_field == "args":
                        cur_cfg.setdefault("args", []).append(item)
                    elif list_field == "env_vars" and ENV_KEY_RE.fullmatch(item):
                        cur_cfg.setdefault("env_vars", [])
                        if item not in cur_cfg["env_vars"]:
                            cur_cfg["env_vars"].append(item)
                continue
            list_field = None
            list_indent = None

        if srv_indent is None:
            srv_indent = indent

        if indent == srv_indent:
            if ":" not in stripped or stripped.startswith("-"):
                warning = "~/.dsh/settings.yaml mcp_servers 条目格式异常，已跳过部分项"
                cur_id = None
                cur_cfg = None
                continue
            ident = _unquote_yaml(stripped.split(":", 1)[0].strip())
            if len(servers) >= MAX_ENTRIES:
                warning = f"~/.dsh/settings.yaml 条目超过 {MAX_ENTRIES} 上限，已截断"
                break
            cur_id = ident
            cur_cfg = {}
            cur_field_indent = None
            servers[cur_id] = cur_cfg
            continue

        if cur_cfg is None or indent < srv_indent:
            continue

        if cur_field_indent is None:
            cur_field_indent = indent
        if indent != cur_field_indent:
            continue
        if ":" not in stripped or stripped.startswith("-"):
            continue
        fk_raw, fv_raw = stripped.split(":", 1)
        fk = _unquote_yaml(fk_raw.strip())
        fv = fv_raw.strip()
        fk_low = fk.lower()

        if fk_low == "env":
            # Flow dict {KEY: val} -> keys only; block dict -> enter env_indent
            if fv.startswith("{") and fv.endswith("}"):
                for pair in fv[1:-1].split(","):
                    if ":" in pair:
                        ek = _unquote_yaml(pair.split(":", 1)[0].strip())
                        if ENV_KEY_RE.fullmatch(ek):
                            cur_cfg.setdefault("env_vars", [])
                            if ek not in cur_cfg["env_vars"]:
                                cur_cfg["env_vars"].append(ek)
            elif not fv or fv.startswith("#"):
                env_indent = indent
            continue

        if YAML_SKIP_KEY_RE.match(fk):
            if not fv or fv.startswith("#"):
                skip_indent = indent
            continue

        if fk in ("command", "url", "serverUrl", "cwd"):
            val = _unquote_yaml(fv)
            if val:
                cur_cfg[fk] = val
        elif fk == "enabled":
            val = _unquote_yaml(fv).lower()
            if val in ("true", "false"):
                cur_cfg["enabled"] = (val == "true")
        elif fk == "disabled":
            val = _unquote_yaml(fv).lower()
            if val in ("true", "false"):
                cur_cfg["disabled"] = (val == "true")
        elif fk in ("args", "env_vars"):
            if not fv or fv.startswith("#"):
                list_field = fk
                list_indent = indent
                cur_cfg.setdefault(fk, [])
            else:
                parsed = _parse_yaml_flow_list(fv)
                if parsed is not None:
                    if fk == "args":
                        cur_cfg["args"] = parsed
                    else:
                        cur_cfg["env_vars"] = [x for x in parsed if ENV_KEY_RE.fullmatch(x)]
                else:
                    warning = "~/.dsh/settings.yaml 列表字段格式异常，已跳过部分项"

    return servers, warning


# Declaration order breaks ties. Each field contributes once per domain.
SKILL_DOMAINS = {
    "hardware": ("硬件与嵌入式", "embedded stm32 pcb kicad easyeda mcu firmware arduino esp32 platformio solidworks cad robotics 嵌入式 硬件 电路 机器人 单片机"),
    "frontend": ("前端与设计", "design ui ux css html react vue figma webgl 前端 设计 界面"),
    "development": ("开发与调试", "dev debug debugging testing test python javascript typescript code coding git cpp api backend 开发 代码 编程 调试 测试"),
    "browser": ("浏览器与自动化", "automation playwright selenium chrome puppeteer devtools 浏览器 自动化"),
    "data": ("数据与分析", "analysis analytics database sql bigquery pandas excel xlsx ml 数据 分析 统计 建模"),
    "research": ("科研与文献", "science scientific literature paper arxiv pubmed citation 科研 文献 论文 研究"),
    "documents": ("文档与内容", "document docs docx pdf pptx latex markdown writing content slides 文档 写作 内容 排版"),
    "orchestration": ("编排与协作", "agent agents multiagent workflow collaboration handoff planning 编排 协作 调度 智能体"),
    "ops": ("系统与运维", "system devops deployment deploy docker linux cloud kubernetes monitoring security 系统 运维 部署 监控 安全"),
    "other": ("其他", ""),
}
SKILL_CATEGORIES = {k: v[0] for k, v in SKILL_DOMAINS.items()}
META_SCHEMA = "mcp-center-skill-meta/v1"
BAD_LABEL = re.compile(r"[/\\:<>\x00-\x1f\x7f-\x9f\ud800-\udfff]")


def _valid_label(value, limit):
    return (isinstance(value, str) and 0 < len(value) <= limit
            and value == value.strip() and not BAD_LABEL.search(value))


def _keyword(word, text):
    if word not in text:
        return False
    if word.isascii():
        return re.search(r"(?<![a-z0-9])" + re.escape(word) + r"(?![a-z0-9])", text)
    return word in text


def classify_skill(name, display_name, description, plugin_names=(), fm_category="", fm_tags=()):
    tags = [t for t in fm_tags if _valid_label(t, 20)][:12]
    fields = [("category", fm_category.lower(), 50), ("tags", " ".join(tags).lower(), 16),
              ("name", (name + " " + display_name).lower(), 8),
              ("desc", description.lower(), 2), ("plugin", " ".join(plugin_names).lower(), 1)]
    winner, best, basis = "other", 0, []
    for key, (label, words) in SKILL_DOMAINS.items():
        score, hits = 0, []
        for field, text, weight in fields:
            if not text:
                continue
            if field == "category" and text in (*SKILL_CATEGORIES, *SKILL_CATEGORIES.values()):
                hit = text if text in (key, label) else None
            else:
                hit = next((w for w in [key, label, *words.split()] if _keyword(w, text)), None)
            if hit:
                score += weight
                hits.append(f"{field} +{weight} · {hit}")
        if score > best:
            winner, best, basis = key, score, hits
    derived = [b.split(" · ")[1] for b in basis]
    return {"category": winner, "label": SKILL_CATEGORIES[winner],
            "tags": list(dict.fromkeys(tags + derived))[:12], "basis": basis or ["未命中关键词"]}


def _clean_skill_patch(patch):
    if not isinstance(patch, dict) or patch.keys() - {"category", "custom_category", "tags", "favorite", "note"}:
        raise ValueError("Invalid metadata fields")
    cat, custom = patch.get("category", ""), patch.get("custom_category", "")
    tags, note = patch.get("tags", []), patch.get("note", "")
    if not isinstance(cat, str) or (cat and (cat not in SKILL_CATEGORIES or custom)):
        raise ValueError("Invalid category")
    if custom != "" and not _valid_label(custom, 16):
        raise ValueError("Invalid custom category")
    if not isinstance(tags, list) or len(tags) > 8 or not all(_valid_label(t, 20) for t in tags):
        raise ValueError("Invalid tags")
    if (not isinstance(note, str) or len(note) > 200 or re.search(r"[\ud800-\udfff]", note)
            or type(patch.get("favorite", False)) is not bool):
        raise ValueError("Invalid note or favorite")
    return {k: v for k, v in patch.items() if v}


def _validate_meta(meta):
    if not isinstance(meta, dict) or len(meta) > 1000 or not all(map(_is_safe_skill_name, meta)):
        raise ValueError("Invalid skill metadata index")
    return {name: clean for name, entry in meta.items() if (clean := _clean_skill_patch(entry))}


def _unique_fields(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("Duplicate field")
    return obj


def _read_meta(base):
    raw, status = _safe_read_bytes(Path(base) / "skill_meta.json", Path(base), MAX_TEXT_BYTES)
    if status == "missing":
        return {}
    if status != "ok":
        raise ValueError("Unsafe metadata file")
    obj = json.loads(raw.decode("utf8"), object_pairs_hook=_unique_fields)
    if not isinstance(obj, dict) or set(obj) != {"schema", "skills"} or obj["schema"] != META_SCHEMA:
        raise ValueError("Invalid metadata schema")
    return _validate_meta(obj["skills"])


def load_skill_meta(base, warnings=None):
    try:
        return _read_meta(base)
    except (OSError, ValueError, RecursionError):
        if warnings is not None:
            warnings.append("skill_meta.json 损坏或不安全，已按自动分类显示。")
        return {}


def _atomic_file(path, raw, root, overwrite):
    if _has_symlink_segment(path, root):
        raise ValueError("Unsafe path")
    tmp = tempfile.NamedTemporaryFile(dir=path.parent, delete=False)
    try:
        with tmp:
            tmp.write(raw)
        if _has_symlink_segment(path, root) or not path.parent.resolve().is_relative_to(root.resolve()):
            raise ValueError("Unsafe path")
        if overwrite:
            os.replace(tmp.name, path)
        else:
            # Atomic create-if-absent: prefer hard link, fall back to O_CREAT|O_EXCL
            # only when the filesystem reports hard links unsupported.
            try:
                os.link(tmp.name, path)
            except FileExistsError:
                raise
            except OSError as exc:
                import errno as _errno
                unsupported = {
                    getattr(_errno, n, None)
                    for n in ("EPERM", "EXDEV", "ENOTSUP", "EOPNOTSUPP", "EINVAL")
                } - {None}
                if exc.errno not in unsupported and getattr(exc, "winerror", None) not in (1, 50):
                    raise
                flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0)
                fd = os.open(path, flags, 0o600)
                try:
                    os.write(fd, raw)
                finally:
                    os.close(fd)
    finally:
        Path(tmp.name).unlink(missing_ok=True)


def save_skill_meta(base, meta):
    base = Path(base)
    path = base / "skill_meta.json"
    obj = {"schema": META_SCHEMA, "skills": _validate_meta(meta)}
    raw = json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode("utf8")
    if len(raw) > MAX_TEXT_BYTES:
        raise ValueError("Metadata too large")
    if os.path.lexists(path):
        _read_meta(base)  # Never overwrite an unreadable or malformed file.
    base.mkdir(parents=True, exist_ok=True)
    _atomic_file(path, raw, base, True)


def update_skill_meta(base, name, patch):
    if not _is_safe_skill_name(name):
        raise ValueError("Invalid skill name")
    _clean_skill_patch(patch)
    meta = _read_meta(base)
    entry = _clean_skill_patch({**meta.get(name, {}), **patch})
    if entry:
        meta[name] = entry
    else:
        meta.pop(name, None)
    save_skill_meta(base, meta)
    return {"ok": True, "name": name, "meta": entry, "removed": not entry}


def _parse_skill_frontmatter(text, fallback_name):
    return _skill_fields(text, fallback_name)[:2]


def _skill_fields(text, fallback_name):
    category, tags = "", []
    name = fallback_name
    desc = ""
    lines = text.splitlines()
    if lines and lines[0].strip() == "---":
        fm_lines = []
        for line in lines[1:81]:
            if line.strip() == "---":
                break
            fm_lines.append(line)
        i = 0
        while i < len(fm_lines):
            line = fm_lines[i]
            if ":" in line and not line.startswith(" "):
                k, v = line.split(":", 1)
                key = k.strip().lower()
                val = v.strip()
                if val in ("|", ">", "|-", ">-"):
                    parts = []
                    j = i + 1
                    while j < len(fm_lines) and (fm_lines[j].startswith(" ") or not fm_lines[j].strip()):
                        if fm_lines[j].strip():
                            parts.append(fm_lines[j].strip())
                        j += 1
                    val = " ".join(parts)
                    i = j - 1
                else:
                    val = _unquote_yaml(val)
                if key == "category" and _valid_label(val, 32):
                    category = val
                elif key == "tags":
                    values = _parse_yaml_flow_list(val)
                    if values is None:
                        values = val.split(",") if val else []
                        while i + 1 < len(fm_lines) and fm_lines[i + 1].strip().startswith("- "):
                            i += 1
                            values.append(_unquote_yaml(fm_lines[i].strip()[2:]))
                    tags = [t.strip() for t in values if _valid_label(t.strip(), 20)][:12]
                if key == "name" and val:
                    name = val[:80]
                elif key == "description" and val:
                    desc = val
            i += 1
    if not desc:
        for line in lines:
            s = line.strip()
            if s and s != "---" and not s.startswith("#"):
                desc = s
                break
    desc = re.sub(r"[\x00-\x1f]+", " ", desc).strip()[:200]
    name = re.sub(r"[\x00-\x1f]+", " ", name).strip()[:80] or fallback_name
    return name, desc, category, tags


def _scan_skills_in_dir(skills_dir, root, roots, agent_id, origin_kind="user", plugin_name="", cap=MAX_SKILLS_PER_SOURCE):
    found = []
    warnings = []
    if not os.path.lexists(skills_dir) or _has_symlink_segment(skills_dir, root):
        if os.path.lexists(skills_dir) and _has_symlink_segment(skills_dir, root):
            warnings.append(f"已拒绝符号链接目录：{_logical_path(skills_dir, roots)}")
        return found, warnings
    if not skills_dir.is_dir():
        return found, warnings
    try:
        entries = sorted(skills_dir.iterdir(), key=lambda p: p.name.lower())
    except OSError:
        return found, warnings
    for child in entries:
        if len(found) >= cap:
            warnings.append(f"{agent_id} 技能数量超过 {cap} 上限，已截断")
            break
        if not _is_safe_skill_name(child.name):
            continue
        if _has_symlink_segment(child, root) or not child.is_dir():
            continue
        skill_file = child / "SKILL.md"
        raw, status = _safe_read_bytes(skill_file, root, MAX_TEXT_BYTES)
        if status == "missing":
            continue
        if status != "ok":
            warnings.append(f"跳过技能 {_logical_path(skill_file, roots)}（{status}）")
            continue
        text = raw.decode("utf-8-sig", errors="replace")
        display_name, desc, category, tags = _skill_fields(text, child.name)
        sha8 = hashlib.sha256(raw).hexdigest()[:8]
        index_bytes = len((display_name + " " + desc).encode("utf8"))
        found.append({
            "dir": child.name, "category": category, "tags": tags,
            "display_name": display_name,
            "description": desc,
            "agent": agent_id,
            "origin": f"plugin:{plugin_name}" if plugin_name else origin_kind,
            "logical_path": _logical_path(skill_file, roots),
            "sha256": sha8,
            "bytes": len(raw),
            "tokens": _estimate_tokens(len(raw)),
            "index_tokens": _estimate_tokens(index_bytes),
        })
    return found, warnings


def _scan_hooks_file(path, root, roots, agent_id):
    """Read a whitelisted hooks JSON file and return ONLY event names & counts (zero commands/secrets)."""
    logical = _logical_path(path, roots)
    raw, status = _safe_read_bytes(path, root, MAX_TEXT_BYTES)
    if status == "missing":
        return None, None
    if status != "ok":
        return {"agent": agent_id, "path": logical, "status": status, "events": {}, "total": 0}, f"跳过 Hooks {logical}（{status}）"
    try:
        doc = json.loads(raw.decode("utf-8-sig"))
    except Exception:
        return {"agent": agent_id, "path": logical, "status": "parse_error", "events": {}, "total": 0}, f"Hooks 文件格式错误：{logical}"
    events = {}
    if isinstance(doc, dict):
        src = doc.get("hooks") if isinstance(doc.get("hooks"), dict) else doc
        if isinstance(src, dict):
            for ev_name, val in src.items():
                if not isinstance(ev_name, str) or len(ev_name) > 80:
                    continue
                if isinstance(val, list):
                    events[ev_name] = len(val)
                elif isinstance(val, dict):
                    events[ev_name] = max(1, len(val))
                else:
                    events[ev_name] = 1
        elif isinstance(doc.get("hooks"), list):
            for item in doc["hooks"]:
                ev = item.get("event", "hook") if isinstance(item, dict) and isinstance(item.get("event"), str) else "hook"
                events[ev[:80]] = events.get(ev[:80], 0) + 1
    elif isinstance(doc, list):
        for item in doc:
            ev = item.get("event", "hook") if isinstance(item, dict) and isinstance(item.get("event"), str) else "hook"
            events[ev[:80]] = events.get(ev[:80], 0) + 1
    return {"agent": agent_id, "path": logical, "status": "ok", "events": events, "total": sum(events.values())}, None


def _summarize_mcp_entry(ident, cfg, agent_id, source_label, current_ids):
    """Return (safe_summary, normalized_secret_free_cfg_or_none, skip_reason_or_none).

    Summary NEVER includes url, serverUrl, args, env values, headers, or cwd.
    Normalized config NEVER includes env values (only valid key names in env_vars).
    """
    if not isinstance(ident, str) or not isinstance(cfg, dict):
        return None, None, "invalid_entry"
    if ident in EXCLUDED_EXPORT_IDS:
        return None, None, "excluded"
    args_raw = cfg.get("args")
    args = [str(x) for x in args_raw] if isinstance(args_raw, list) and all(isinstance(x, (str, int, float)) for x in args_raw) else []
    if ident == "center" and any("ag_server.py" in a for a in args):
        return None, None, "self_plugin"
    url = cfg.get("url") or cfg.get("serverUrl")
    if isinstance(url, str) and url.strip():
        transport = "HTTP"
        cmd_name = ""
        base_cfg = {"url": url.strip()}
    elif isinstance(cfg.get("command"), str) and cfg["command"].strip():
        transport = "本地"
        cmd = cfg["command"].strip()
        cmd_name = Path(cmd).name
        base_cfg = {"command": cmd}
        if args:
            base_cfg["args"] = args
        if isinstance(cfg.get("cwd"), str) and cfg["cwd"].strip():
            base_cfg["cwd"] = cfg["cwd"].strip()
    else:
        return None, None, "missing_entrypoint"

    valid_id = bool(VALID_ID_RE.fullmatch(ident))
    has_ph = _has_placeholders(cfg)
    sec_args = _secret_like_args(args)
    env_keys = _clean_env_keys(cfg)
    enabled = (cfg.get("enabled", True) is not False) and (cfg.get("disabled") is not True)
    importable = valid_id and not has_ph and not sec_args

    summary = {
        "id": ident,
        "agent": agent_id,
        "source": source_label,
        "transport": transport,
        "command_name": cmd_name,
        "env_keys": env_keys,
        "enabled": enabled,
        "has_placeholders": has_ph,
        "secret_like_args": sec_args,
        "valid_id": valid_id,
        "importable": importable,
        "already_in_target": ident in current_ids,
    }
    if not importable:
        reason = "invalid_id" if not valid_id else "has_placeholders" if has_ph else "secret_like_args"
        return summary, None, reason

    # Secret-free normalized config: NEVER copy env values, only write valid key names to env_vars
    norm = dict(base_cfg)
    if env_keys:
        norm["env_vars"] = env_keys
    if not enabled:
        norm["enabled"] = False
    return summary, norm, None


def _scan_agent_mcp(agent_id, roots, current_ids):
    """Read-only MCP scan for one agent. Returns (summaries, normalized_configs, skip_reasons, warnings, cfg_present)."""
    summaries = []
    configs = {}
    skip_reasons = {}
    warnings = []
    cfg_present = False
    seen_ids = set()

    def add_server(ident, cfg, source_label):
        if ident in seen_ids:
            return
        summary, norm, reason = _summarize_mcp_entry(ident, cfg, agent_id, source_label, current_ids)
        if summary is None:
            return
        seen_ids.add(ident)
        summaries.append(summary)
        if norm is not None:
            configs[ident] = norm
        elif reason:
            skip_reasons[ident] = reason

    if agent_id == "codex":
        cfg_file = roots["codex"] / "config.toml"
        raw, status = _safe_read_bytes(cfg_file, roots["codex"], MAX_CFG_BYTES)
        if status == "ok":
            cfg_present = True
            try:
                doc = tomllib.loads(raw.decode("utf-8-sig"))
                srvs = doc.get("mcp_servers")
                if isinstance(srvs, dict):
                    for ident, cfg in list(srvs.items())[:MAX_ENTRIES]:
                        add_server(ident, cfg, _logical_path(cfg_file, roots))
            except Exception:
                warnings.append(f"解析失败：{_logical_path(cfg_file, roots)}")
        elif status != "missing":
            warnings.append(f"跳过配置：{_logical_path(cfg_file, roots)}（{status}）")

    elif agent_id == "antigravity":
        candidates = []
        seen_paths = set()
        for p, r in (
            (roots["antigravity_cfg"], roots["antigravity"]),
            (roots["antigravity_alt"] / "mcp_config.json", roots["antigravity_alt"]),
        ):
            if os.path.lexists(p):
                candidates.append((p, r, _logical_path(p, roots)))
        plug_dir = roots["antigravity_plugins"]
        if os.path.lexists(plug_dir) and not _has_symlink_segment(plug_dir, roots["antigravity"]) and plug_dir.is_dir():
            try:
                plug_children = sorted(plug_dir.iterdir(), key=lambda x: x.name.lower())[:MAX_PLUGINS_PER_SOURCE]
            except OSError:
                plug_children = []
            for pd in plug_children:
                if pd.name == "codex-mcp-center" or _has_symlink_segment(pd, roots["antigravity"]) or not pd.is_dir():
                    continue
                mc = pd / "mcp_config.json"
                if os.path.lexists(mc):
                    candidates.append((mc, roots["antigravity"], _logical_path(mc, roots)))
        for p, r, label in candidates:
            try:
                key = p.resolve() if not p.is_symlink() else p
            except OSError:
                continue
            if key in seen_paths:
                continue
            seen_paths.add(key)
            raw, status = _safe_read_bytes(p, r, MAX_CFG_BYTES)
            if status == "ok":
                cfg_present = True
                try:
                    doc = json.loads(raw.decode("utf-8-sig"))
                    srvs = doc.get("mcpServers") if isinstance(doc, dict) else None
                    if isinstance(srvs, dict):
                        for ident, cfg in list(srvs.items())[:MAX_ENTRIES]:
                            add_server(ident, cfg, label)
                except Exception:
                    warnings.append(f"解析失败：{label}")
            elif status != "missing":
                warnings.append(f"跳过配置：{label}（{status}）")

    elif agent_id == "claude":
        # Strictly read ONLY top-level mcpServers in ~/.claude.json; NEVER read projects or ~/.claude/settings.json.
        cj = roots["claude_json"]
        raw, status = _safe_read_bytes(cj, roots["base"], MAX_CFG_BYTES)
        if status == "ok":
            cfg_present = True
            try:
                doc = json.loads(raw.decode("utf-8-sig"))
                srvs = doc.get("mcpServers") if isinstance(doc, dict) else None
                if isinstance(srvs, dict):
                    for ident, cfg in list(srvs.items())[:MAX_ENTRIES]:
                        add_server(ident, cfg, "~/.claude.json")
            except Exception:
                warnings.append("解析失败：~/.claude.json")
        elif status != "missing":
            warnings.append(f"跳过配置：~/.claude.json（{status}）")

    elif agent_id == "dsh":
        dsh_root = roots["dsh"]
        conn = dsh_root / "mcp_connector.json"
        raw, status = _safe_read_bytes(conn, dsh_root, MAX_CFG_BYTES)
        if status == "ok":
            cfg_present = True
            try:
                doc = json.loads(raw.decode("utf-8-sig"))
                if isinstance(doc, dict):
                    srvs = doc.get("mcpServers") if isinstance(doc.get("mcpServers"), dict) else doc.get("mcp_servers")
                    if isinstance(srvs, dict):
                        for ident, cfg in list(srvs.items())[:MAX_ENTRIES]:
                            add_server(ident, cfg, "~/.dsh/mcp_connector.json")
            except Exception:
                warnings.append("解析失败：~/.dsh/mcp_connector.json")
        elif status != "missing":
            warnings.append(f"跳过配置：~/.dsh/mcp_connector.json（{status}）")

        yml = dsh_root / "settings.yaml"
        raw_y, status_y = _safe_read_bytes(yml, dsh_root, MAX_CFG_BYTES)
        if status_y == "ok":
            cfg_present = True
            srvs_y, warn_y = _parse_dsh_yaml_mcp(raw_y.decode("utf-8-sig", errors="replace"))
            if warn_y:
                warnings.append(warn_y)
            for ident, cfg in list(srvs_y.items())[:MAX_ENTRIES]:
                add_server(ident, cfg, "~/.dsh/settings.yaml")
        elif status_y != "missing":
            warnings.append(f"跳过配置：~/.dsh/settings.yaml（{status_y}）")

    return summaries, configs, skip_reasons, warnings, cfg_present


def ecosystem_scan(home=None, codex_home=None, ag_cfg=None, ag_plugins=None, active_harness="codex", current_budget=None, current_server_ids=None, skill_meta=None):
    """Read-only multi-agent ecosystem scan across Codex, Antigravity, Claude Code, DSH & ~/.agents."""
    roots = _resolve_roots(home=home, codex_home=codex_home, ag_cfg=ag_cfg, ag_plugins=ag_plugins)
    current_ids = set(current_server_ids or ())
    warnings = []
    agents_out = []
    all_skills = []
    all_rules = []
    all_hooks = []
    all_mcp = []
    ledger_out = []

    def read_rule(path, root, agent_id, kind):
        if len([r for r in all_rules if r["agent"] == agent_id]) >= MAX_RULES_PER_SOURCE:
            return
        raw, status = _safe_read_bytes(path, root, MAX_TEXT_BYTES)
        if status == "missing":
            return
        logical = _logical_path(path, roots)
        if status != "ok":
            warnings.append(f"跳过规则 {logical}（{status}）")
            return
        all_rules.append({
            "agent": agent_id,
            "kind": kind,
            "path": logical,
            "bytes": len(raw),
            "tokens": _estimate_tokens(len(raw)),
        })

    for aid in AGENT_ORDER:
        root = roots[aid]
        root_exists = os.path.lexists(root) and not root.is_symlink() and root.is_dir()

        # 1. MCP scan
        mcp_items, _, _, mcp_warns, cfg_present = _scan_agent_mcp(aid, roots, current_ids)
        warnings.extend(mcp_warns)
        all_mcp.extend(mcp_items)

        # 2. Skills scan
        agent_skills = []
        if root_exists:
            u_skills, u_warns = _scan_skills_in_dir(root / "skills", root, roots, aid, origin_kind="user")
            agent_skills.extend(u_skills)
            warnings.extend(u_warns)
            if aid in ("codex", "antigravity"):
                p_dir = roots["antigravity_plugins"] if aid == "antigravity" else (root / "plugins")
                p_root = p_dir if aid == "antigravity" else root
                if os.path.lexists(p_dir) and not _has_symlink_segment(p_dir, p_root) and p_dir.is_dir():
                    try:
                        plugs = sorted(p_dir.iterdir(), key=lambda x: x.name.lower())[:MAX_PLUGINS_PER_SOURCE]
                    except OSError:
                        plugs = []
                    for pd in plugs:
                        if _has_symlink_segment(pd, p_root) or not pd.is_dir():
                            continue
                        rem = MAX_SKILLS_PER_SOURCE - len(agent_skills)
                        if rem <= 0:
                            break
                        ps, pw = _scan_skills_in_dir(pd / "skills", p_root, roots, aid, origin_kind="plugin", plugin_name=pd.name, cap=rem)
                        agent_skills.extend(ps)
                        warnings.extend(pw)
        all_skills.extend(agent_skills)

        # 3. Rules scan (strict whitelist)
        rules_before = len(all_rules)
        if aid == "codex" and root_exists:
            read_rule(root / "AGENTS.md", root, aid, "AGENTS.md")
        elif aid == "antigravity" and root_exists:
            read_rule(root / "AGENTS.md", root, aid, "AGENTS.md")
            p_dir = roots["antigravity_plugins"]
            if os.path.lexists(p_dir) and not _has_symlink_segment(p_dir, p_dir) and p_dir.is_dir():
                try:
                    plugs = sorted(p_dir.iterdir(), key=lambda x: x.name.lower())[:MAX_PLUGINS_PER_SOURCE]
                except OSError:
                    plugs = []
                for pd in plugs:
                    if _has_symlink_segment(pd, p_dir) or not pd.is_dir():
                        continue
                    read_rule(pd / "rules" / "AGENTS.md", p_dir, aid, f"plugin:{pd.name}")
        elif aid == "claude" and root_exists:
            read_rule(root / "CLAUDE.md", root, aid, "CLAUDE.md")
        elif aid == "dsh" and root_exists:
            read_rule(root / "prompt-inject.md", root, aid, "prompt-inject.md")
        agent_rules = all_rules[rules_before:]

        # 4. Hooks scan (strict whitelist; NEVER open ~/.claude/settings.json)
        hooks_before = len(all_hooks)
        privacy_skipped = False
        if aid == "antigravity" and root_exists:
            hk, hw = _scan_hooks_file(root / "hooks.json", root, roots, aid)
            if hk:
                all_hooks.append(hk)
            if hw:
                warnings.append(hw)
        elif aid == "claude" and root_exists:
            # Privacy guard: detect existence via lexists ONLY — NEVER open settings.json!
            if os.path.lexists(root / "settings.json"):
                privacy_skipped = True
                all_hooks.append({
                    "agent": aid,
                    "path": "~/.claude/settings.json",
                    "status": "skipped_privacy",
                    "events": {},
                    "total": 0,
                    "reason": "隐私红线：不读取 ~/.claude/settings.json",
                })
            hk, hw = _scan_hooks_file(root / "hooks.json", root, roots, aid)
            if hk:
                all_hooks.append(hk)
            if hw:
                warnings.append(hw)
            h_dir = root / "hooks"
            if os.path.lexists(h_dir) and not _has_symlink_segment(h_dir, root) and h_dir.is_dir():
                try:
                    h_files = sorted(h_dir.glob("*.json"), key=lambda x: x.name.lower())[:MAX_RULES_PER_SOURCE]
                except OSError:
                    h_files = []
                for hf in h_files:
                    hk2, hw2 = _scan_hooks_file(hf, root, roots, aid)
                    if hk2:
                        all_hooks.append(hk2)
                    if hw2:
                        warnings.append(hw2)
        elif aid == "dsh" and root_exists:
            hk, hw = _scan_hooks_file(root / "hooks.json", root, roots, aid)
            if hk:
                all_hooks.append(hk)
            if hw:
                warnings.append(hw)
        agent_hooks = all_hooks[hooks_before:]

        # DSH profiles count only (NEVER read contents)
        profile_count = 0
        if aid == "dsh" and root_exists:
            prof_dir = root / "profiles"
            if os.path.lexists(prof_dir) and not _has_symlink_segment(prof_dir, root) and prof_dir.is_dir():
                try:
                    profile_count = sum(1 for p in prof_dir.iterdir() if not p.is_symlink() and p.is_dir())
                except OSError:
                    profile_count = 0

        detected = root_exists or cfg_present
        rules_bytes = sum(r["bytes"] for r in agent_rules)
        rules_tokens = sum(r["tokens"] for r in agent_rules)
        skills_index_tokens = sum(s["index_tokens"] for s in agent_skills)
        skills_full_tokens = sum(s["tokens"] for s in agent_skills)
        hooks_total = sum(h["total"] for h in agent_hooks if h["status"] == "ok")
        enabled_mcp = sum(1 for m in mcp_items if m["enabled"])

        is_active = aid == active_harness
        mcp_tokens = None
        mcp_status = "not_active_harness"
        if aid == "agents":
            mcp_status = "none"
        elif is_active and isinstance(current_budget, dict):
            mcp_tokens = int(current_budget.get("tokens", 0))
            measured_n = int(current_budget.get("measured", 0))
            unmeasured_n = int(current_budget.get("unmeasured", 0))
            if enabled_mcp == 0 and measured_n == 0 and unmeasured_n == 0:
                mcp_status = "none"
            else:
                mcp_status = "measured" if measured_n > 0 else "unmeasured"

        is_partial = (aid != "agents") and (
            mcp_tokens is None
            or (isinstance(current_budget, dict) and current_budget.get("unmeasured", 0) > 0)
        )

        agents_out.append({
            "id": aid,
            "label": AGENT_LABELS[aid],
            "detected": detected,
            "root_exists": root_exists,
            "logical_root": _logical_path(root, roots),
            "active_harness": is_active,
            "mcp_count": len(mcp_items),
            "mcp_enabled": enabled_mcp,
            "skills_count": len(agent_skills),
            "rules_count": len(agent_rules),
            "rules_tokens": rules_tokens,
            "hooks_events": hooks_total,
            "privacy_skipped": privacy_skipped,
            **({"profile_count": profile_count} if aid == "dsh" else {}),
        })
        ledger_out.append({
            "agent": aid,
            "label": AGENT_LABELS[aid],
            "detected": detected,
            "rules_bytes": rules_bytes,
            "rules_tokens": rules_tokens,
            "skills_count": len(agent_skills),
            "skills_index_tokens": skills_index_tokens,
            "skills_full_tokens": skills_full_tokens,
            "mcp_count": len(mcp_items),
            "mcp_enabled": enabled_mcp,
            "mcp_tokens": mcp_tokens,
            "mcp_status": mcp_status,
            "partial_total_tokens": rules_tokens + skills_index_tokens + (mcp_tokens or 0),
            "is_partial": is_partial,
        })

    # Group skills across agents & detect drift
    grouped = {}
    for s in all_skills:
        key = s["dir"]
        entry = grouped.get(key)
        if entry is None:
            entry = {
                "name": key,
                "display_name": s["display_name"],
                "description": s["description"],
                "category": "", "tags": [],
                "sources": {},
                "hashes": {},
            }
            grouped[key] = entry
        entry["category"] = entry["category"] or s["category"]
        entry["tags"].extend(s["tags"])
        # Prefer user-level skill over plugin duplicate within same agent
        prev_src = entry["sources"].get(s["agent"])
        if prev_src is None or (prev_src["origin"].startswith("plugin:") and s["origin"] == "user"):
            entry["sources"][s["agent"]] = {
                "origin": s["origin"],
                "logical_path": s["logical_path"],
                "sha256": s["sha256"],
                "bytes": s["bytes"],
                "tokens": s["tokens"],
            }
            entry["hashes"][s["agent"]] = s["sha256"]
            if not entry["description"] and s["description"]:
                entry["description"] = s["description"]

    skills_matrix = []
    counts = {}
    for key in sorted(grouped, key=lambda x: x.lower()):
        g = grouped[key]
        agent_list = [a for a in AGENT_ORDER if a in g["sources"]]
        distinct_hashes = set(g["hashes"].values())
        plugins = sorted({v["origin"][7:] for v in g["sources"].values() if v["origin"].startswith("plugin:")})
        auto = classify_skill(key, g["display_name"], g["description"], plugins, g["category"], g["tags"])
        meta = (skill_meta or {}).get(key, {})
        custom = meta.get("custom_category")
        category = "custom:" + custom if custom else meta.get("category") or auto["category"]
        counts[category] = counts.get(category, 0) + 1
        skills_matrix.append({
            "auto_category": auto["category"], "auto_category_label": auto["label"],
            "auto_tags": auto["tags"], "category_basis": auto["basis"], "meta": meta,
            "effective_category": category, "effective_category_label": custom or SKILL_CATEGORIES[category],
            "effective_category_source": "custom" if custom else "manual" if meta.get("category") else "auto",
            "effective_tags": list(dict.fromkeys(meta.get("tags", []) + auto["tags"])),
            "favorite": meta.get("favorite", False), "plugin_names": plugins,
            "heavy": max(v["bytes"] for v in g["sources"].values()) >= 16384,
            "single_source": len(agent_list) == 1,
            "name": g["name"],
            "display_name": g["display_name"],
            "description": g["description"],
            "agents": agent_list,
            "count": len(agent_list),
            "drift": len(distinct_hashes) > 1,
            "hashes": g["hashes"],
            "sources": g["sources"],
        })

    summary = {
        "detected_agents": sum(1 for a in agents_out if a["detected"]),
        "total_agents": len(agents_out),
        "total_mcp": len(all_mcp),
        "total_skills": len(all_skills),
        "skills_favorites": sum(s["favorite"] for s in skills_matrix),
        "skills_heavy": sum(s["heavy"] for s in skills_matrix),
        "skills_single_source": sum(s["single_source"] for s in skills_matrix),
        "skills_multi_source": sum(not s["single_source"] for s in skills_matrix),
        "skills_customized": sum(bool(s["meta"]) for s in skills_matrix),
        "skill_category_counts": counts,
        "unique_skills": len(skills_matrix),
        "drift_skills": sum(1 for s in skills_matrix if s["drift"]),
        "total_rules": len(all_rules),
        "total_rules_tokens": sum(r["tokens"] for r in all_rules),
        "total_hooks_events": sum(h["total"] for h in all_hooks if h["status"] == "ok"),
        "privacy_skipped": sum(1 for h in all_hooks if h["status"] == "skipped_privacy"),
    }

    return {
        "schema": "mcp-center-ecosystem/v1",
        "generated_at": int(time.time()),
        "active_harness": active_harness,
        "agents": agents_out,
        "skill_categories": SKILL_CATEGORIES,
        "skills": skills_matrix,
        "rules": all_rules,
        "hooks": all_hooks,
        "mcp": all_mcp,
        "ledger": ledger_out,
        "summary": summary,
        "warnings": warnings,
    }


def _find_skill_source_file(name, src_agent, roots):
    """Locate a non-symlink SKILL.md for `name` inside `src_agent` (user skills first, then plugin skills)."""
    src_root = roots[src_agent]
    if not os.path.lexists(src_root) or _is_link_or_junction(src_root) or not src_root.is_dir():
        return None, None
    direct = src_root / "skills" / name / "SKILL.md"
    if os.path.lexists(direct):
        return direct, src_root
    if src_agent in ("codex", "antigravity"):
        p_dir = roots["antigravity_plugins"] if src_agent == "antigravity" else (src_root / "plugins")
        p_root = p_dir if src_agent == "antigravity" else src_root
        if os.path.lexists(p_dir) and not _has_symlink_segment(p_dir, p_root) and p_dir.is_dir():
            for pd in sorted(p_dir.iterdir(), key=lambda x: x.name.lower())[:MAX_PLUGINS_PER_SOURCE]:
                if _has_symlink_segment(pd, p_root) or not pd.is_dir():
                    continue
                cand = pd / "skills" / name / "SKILL.md"
                if os.path.lexists(cand):
                    return cand, p_root
    return None, None


def sync_skill(name, src_agent, dst_agent, overwrite=False, home=None, codex_home=None, ag_cfg=None, ag_plugins=None):
    """Atomically copy ONLY SKILL.md (<=256 KiB) from src_agent to dst_agent with strict path guards."""
    if src_agent not in AGENT_ORDER or dst_agent not in AGENT_ORDER or src_agent == dst_agent:
        raise ValueError("Invalid source or target agent")
    if not _is_safe_skill_name(name):
        raise ValueError("Invalid skill name")
    if type(overwrite) is not bool:
        raise ValueError("Invalid overwrite flag")

    roots = _resolve_roots(home=home, codex_home=codex_home, ag_cfg=ag_cfg, ag_plugins=ag_plugins)
    raw = _skill_bytes(name, src_agent, roots)
    return _write_skill(name, src_agent, dst_agent, roots, raw, overwrite)


def _skill_bytes(name, src_agent, roots):
    src_file, src_root = _find_skill_source_file(name, src_agent, roots)
    if src_file is None:
        raise ValueError("Source skill not found")
    raw, status = _safe_read_bytes(src_file, src_root, MAX_TEXT_BYTES)
    if status != "ok":
        raise ValueError(f"Source skill refused: {status}")

    return raw


def _write_skill(name, src_agent, dst_agent, roots, raw, overwrite):
    dst_root = roots[dst_agent]
    dst_skills = dst_root / "skills"
    dst_dir = dst_skills / name
    dst_file = dst_dir / "SKILL.md"
    logical_dst = _logical_path(dst_file, roots)

    if not os.path.lexists(dst_root):
        return {
            "ok": False,
            "status": "target_root_missing",
            "name": name,
            "from": src_agent,
            "to": dst_agent,
            "target": logical_dst,
            "message": f"目标根目录 {_logical_path(dst_root, roots)} 不存在，未自动创建。",
        }
    if _is_link_or_junction(dst_root) or not dst_root.is_dir():
        raise ValueError("Target agent root invalid or symlink")

    # Refuse any symlink along dst_skills / dst_dir / dst_file
    for node in (dst_skills, dst_dir, dst_file):
        if os.path.lexists(node) and _is_link_or_junction(node):
            raise ValueError("Symlink destination refused")

    if os.path.lexists(dst_file) and not overwrite:
        return {
            "ok": False,
            "status": "exists",
            "name": name,
            "from": src_agent,
            "to": dst_agent,
            "target": logical_dst,
            "message": f"目标已存在同名技能 {logical_dst}（默认不覆盖）。",
        }

    dst_skills.mkdir(exist_ok=True)
    if _is_link_or_junction(dst_skills) or not dst_skills.resolve().is_relative_to(dst_root.resolve()):
        raise ValueError("Target skills dir escaped root")
    dst_dir.mkdir(exist_ok=True)
    if _is_link_or_junction(dst_dir) or not dst_dir.resolve().is_relative_to(dst_root.resolve()):
        raise ValueError("Target skill dir escaped root")
    if os.path.lexists(dst_file) and _is_link_or_junction(dst_file):
        raise ValueError("Symlink destination refused")

    try:
        _atomic_file(dst_file, raw, dst_root, overwrite)
    except FileExistsError:
        return {
            "ok": False,
            "status": "exists",
            "name": name,
            "from": src_agent,
            "to": dst_agent,
            "target": logical_dst,
            "message": f"目标已存在同名技能 {logical_dst}（默认不覆盖）。",
        }
    return {
        "ok": True,
        "status": "synced",
        "name": name,
        "from": src_agent,
        "to": dst_agent,
        "target": logical_dst,
        "bytes": len(raw),
        "sha256": hashlib.sha256(raw).hexdigest()[:8],
    }


def sync_skill_batch(to_agent, items, overwrite=False, home=None, codex_home=None, ag_cfg=None, ag_plugins=None):
    if overwrite is not False or to_agent not in AGENT_ORDER:
        raise ValueError("Invalid target or overwrite")
    if not isinstance(items, list) or not 1 <= len(items) <= 50:
        raise ValueError("Expected 1–50 skills")
    roots = _resolve_roots(home, codex_home, ag_cfg, ag_plugins)
    root = roots[to_agent]
    if _is_link_or_junction(root) or not root.is_dir():
        raise ValueError("Invalid target root")
    pending, synced, skipped, failed = [], [], [], []
    seen, size = set(), 0
    # Stage bounded source bytes before making any directories.
    for item in items:
        if not isinstance(item, dict) or set(item) != {"name", "from"}:
            raise ValueError("Invalid batch item")
        name, src = item["name"], item["from"]
        if not _is_safe_skill_name(name) or src not in AGENT_ORDER or src == to_agent:
            raise ValueError("Invalid skill or source")
        path = root / "skills" / name / "SKILL.md"
        if path in seen:
            skipped.append({"name": name, "status": "duplicate"})
            continue
        seen.add(path)
        try:
            if _has_symlink_segment(path, root):
                raise ValueError("Unsafe destination")
            existing, _ = _find_skill_source_file(name, to_agent, roots)
            if existing is not None:
                skipped.append({"name": name, "status": "exists"})
                continue
            raw = _skill_bytes(name, src, roots)
        except (ValueError, OSError, RuntimeError):
            failed.append({"name": name, "status": "unavailable"})
            continue
        size += len(raw)
        if size > 8 * 1024 * 1024:
            raise ValueError("Batch exceeds 8 MiB")
        pending.append((name, src, raw))
    for name, src, raw in pending:
        try:
            result = _write_skill(name, src, to_agent, roots, raw, False)
            if result["ok"]:
                synced.append(result)
            elif result["status"] == "exists":
                skipped.append(result)
            else:
                failed.append(result)
        except (ValueError, OSError, RuntimeError):
            failed.append({"name": name, "status": "write_failed"})
    return {"ok": not failed, "status": "partial" if failed else "ok", "to": to_agent,
            "total": len(items), "synced": synced, "skipped": skipped, "failed": failed, "limit": 50}


def collect_external_configs(source, target_harness="codex", home=None, codex_home=None, ag_cfg=None, ag_plugins=None):
    """Collect secret-free normalized configs from an external agent for safe import into target_harness.

    NEVER copies env values: only writes valid key names into env_vars.
    Returns (configs_dict, skip_reasons_dict).
    """
    if source not in ("claude", "dsh", "antigravity", "codex"):
        raise ValueError("Unsupported external source")
    roots = _resolve_roots(home=home, codex_home=codex_home, ag_cfg=ag_cfg, ag_plugins=ag_plugins)
    _, raw_configs, skip_reasons, _, _ = _scan_agent_mcp(source, roots, set())
    formatted = {}
    for ident, cfg in raw_configs.items():
        norm = {}
        if "url" in cfg:
            norm["serverUrl" if target_harness == "antigravity" else "url"] = cfg["url"]
        else:
            norm["command"] = cfg["command"]
            if "args" in cfg:
                norm["args"] = list(cfg["args"])
            if "cwd" in cfg:
                norm["cwd"] = cfg["cwd"]
        if cfg.get("env_vars"):
            norm["env_vars"] = list(cfg["env_vars"])
        if cfg.get("enabled") is False:
            if target_harness == "antigravity":
                norm["disabled"] = True
            else:
                norm["enabled"] = False
        formatted[ident] = norm
    return formatted, skip_reasons


def export_external_template(source, servers):
    """Export currently enabled servers as a secret-free template for Claude Code or DSH."""
    if source not in ("claude", "dsh"):
        raise ValueError("Unsupported export target")
    out = {}
    all_env_keys = set()
    for ident, cfg in (servers or {}).items():
        if ident in EXCLUDED_EXPORT_IDS or not isinstance(cfg, dict):
            continue
        if cfg.get("enabled", True) is False:
            continue
        args = cfg.get("args") or []
        if ident == "center" and isinstance(args, list) and any("ag_server.py" in str(a) for a in args):
            continue
        if _has_placeholders(cfg) or _secret_like_args(args):
            continue
        entry = {}
        url = cfg.get("url") or cfg.get("serverUrl")
        if isinstance(url, str) and url.strip():
            entry["url"] = url.strip()
        elif isinstance(cfg.get("command"), str) and cfg["command"].strip():
            entry["command"] = cfg["command"].strip()
            if isinstance(args, list) and args:
                entry["args"] = [str(x) for x in args]
            if isinstance(cfg.get("cwd"), str) and cfg["cwd"].strip():
                entry["cwd"] = cfg["cwd"].strip()
        else:
            continue
        env_keys = _clean_env_keys(cfg)
        if env_keys:
            entry["env"] = {k: "<SET_VALUE>" for k in env_keys}
            all_env_keys.update(env_keys)
        out[ident] = entry
    target_path = "~/.claude.json" if source == "claude" else "~/.dsh/mcp_connector.json"
    return {
        "template": json.dumps({"mcpServers": out}, ensure_ascii=False, indent=2),
        "env_keys": sorted(all_env_keys),
        "target": target_path,
    }
