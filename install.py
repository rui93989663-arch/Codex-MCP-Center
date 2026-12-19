"""Run from an extracted release: python -I install.py [--target codex|antigravity|all] [--check] [--upgrade]"""
import os, sys, subprocess, shutil, json, hashlib, tomllib, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from updater import VERSION, FILES, save, stage


def _parse_args(argv):
    target = "codex"
    flags = set()
    i = 0
    while i < len(argv):
        tok = argv[i]
        if tok == "--target":
            if i + 1 >= len(argv) or argv[i + 1] not in ("codex", "antigravity", "all"):
                sys.exit("Invalid --target (expected codex, antigravity or all)")
            target = argv[i + 1]
            i += 2
        elif tok in ("--check", "--upgrade"):
            flags.add(tok)
            i += 1
        else:
            sys.exit("Unknown option")
    return target, flags


def install_antigravity(src, check_only=False):
    plugins_root = Path(os.environ.get("ANTIGRAVITY_PLUGINS") or (Path.home() / ".gemini" / "config" / "plugins")).resolve()
    dest = plugins_root / "codex-mcp-center"
    if check_only:
        print("Antigravity preflight OK")
        return
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "assets").mkdir(exist_ok=True)
    for name in [*FILES, "ag_server.py"]:
        shutil.copyfile(src / name, dest / name)
    if (src / "README.md").is_file():
        shutil.copyfile(src / "README.md", dest / "README.md")
    logo = src / "docs" / "logo.svg"
    if logo.is_file():
        shutil.copyfile(logo, dest / "assets" / "logo.svg")
    plugin_manifest = {
        "name": "codex-mcp-center",
        "displayName": "MCP 管理中心",
        "version": VERSION,
        "description": f"本地多 Agent 生态中枢与 MCP 管理中心 v{VERSION}：覆盖 Codex / Antigravity / Claude Code / DeepSeek Harness / ~/.agents，提供 MCP 双宿主管理、Skills Hub 漂移检测与安全同步、规则/Hooks 透视、三维上下文总账、工程工作台、配置时光机与只读硬件诊断。",
        "logo": "assets/logo.svg",
        "repository": "https://github.com/rui93989663-arch/Codex-MCP-Center",
        "suggestedPrompts": [
            "打开 MCP 管理中心",
            "打开 Agent 生态中枢，查看 Codex / Antigravity / Claude Code / DSH 的 Skills、规则与 MCP 总账",
            "检查我的 MCP 服务状态和上下文 token 预算",
            "使用只读硬件诊断检查本机 SolidWorks 和串口环境",
        ],
    }
    save(dest / "plugin.json", plugin_manifest)
    mcp_cfg = {
        "mcpServers": {
            "center": {
                "command": sys.executable,
                "args": ["-I", "${PLUGIN_ROOT}/ag_server.py", "--data-dir", "${PLUGIN_DATA}"],
            }
        }
    }
    save(dest / "mcp_config.json", mcp_cfg)
    print(f"Installed Antigravity plugin at {dest}. Refresh MCP servers or reopen Antigravity.")


def install_codex(src, flags):
    home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex").resolve()
    target = home / "mcp" / "mcp-center"
    upgrading = "--upgrade" in flags
    codex = shutil.which("codex.exe" if sys.platform == "win32" else "codex")
    if not codex and sys.platform == "win32":
        result = subprocess.check_output(
            ["powershell.exe", "-NoProfile", "-Command", "(Get-AppxPackage OpenAI.Codex).InstallLocation"],
            text=True,
        ).strip()
        if result and Path(result).is_absolute():
            codex = str(Path(result) / "app/resources/codex.exe")
    if not codex or not Path(codex).is_file():
        sys.exit("Codex CLI not found")
    entries = json.loads(subprocess.check_output([codex, "mcp", "list", "--json"], cwd=home))
    names = [x["name"] for x in entries if x["name"] in ("sidebar-probe", "mcp-center")]
    if upgrading:
        if len(names) != 1:
            sys.exit("Expected one v1.4.0 registration")
        name = names[0]
        target = home / "mcp" / ("sidebar-probe" if name == "sidebar-probe" else "mcp-center-1.4.0")
        args = tomllib.loads((home / "config.toml").read_text("utf8"))["mcp_servers"][name]["args"]
        if len(args) != 2 or args[0] != "-I" or Path(args[1]) != target / "server.py" or target.resolve() != target:
            sys.exit("Unexpected registration")
        digest = hashlib.sha256((target / "server.py").read_text("utf8").encode()).hexdigest()
        if digest != "d93e69a17df619933e57ec869a37c43b8bc34bd4039f47f727d0009ab8286993" or any(
            (target / n).exists() for n in ("server-legacy.py", "versions.json", "versions")
        ):
            sys.exit("Expected unmodified v1.4.0 entry point")
    elif names:
        sys.exit("A center is already registered. No changes made.")
    elif target.exists():
        sys.exit("Destination already exists. No overwrite.")
    if "--check" in flags:
        print("Preflight OK")
        return
    target.mkdir(parents=True, exist_ok=upgrading)
    stage(target, VERSION, {n: (src / n).read_bytes() for n in FILES})
    if upgrading:
        shutil.copyfile(target / "server.py", target / "server-legacy.py")
    save(target / "versions.json", dict(active=VERSION, previous="1.4.0" if upgrading else "", auto=False))
    with tempfile.NamedTemporaryFile(dir=target, delete=False) as f:
        f.write((src / "launcher.py").read_bytes())
    os.replace(f.name, target / "server.py")
    if upgrading:
        print("Migrated. Restart Codex.")
        return
    subprocess.run([codex, "mcp", "add", "mcp-center", "--", sys.executable, "-I", str(target / "server.py")], cwd=home, check=True)
    print("Registered mcp-center. Restart Codex and open More.")


def main():
    src = Path(__file__).resolve().parent
    if sys.version_info < (3, 11):
        sys.exit("Requires Python 3.11 or later (3.13 recommended)")
    mode, flags = _parse_args(sys.argv[1:])
    if mode in ("codex", "all"):
        install_codex(src, flags)
    if mode in ("antigravity", "all"):
        install_antigravity(src, check_only="--check" in flags)


if __name__ == "__main__":
    main()
