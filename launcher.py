"""Stable entry point installed as server.py. Never downloaded by auto-update."""
import json, os, re, runpy, sys, tempfile
from pathlib import Path

root = Path(__file__).resolve().parent
state = root / "versions.json"
info = json.loads(state.read_text("utf8"))

def entry(version):
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        raise ValueError("Invalid version")
    script = root / "server-legacy.py" if version == "1.4.0" else root / "versions" / version / "server.py"
    if not script.is_file():
        raise FileNotFoundError(script)
    return script

if sys.argv[1:] == ["--rollback"]:
    entry(info["previous"])
    info.update(active=info["previous"], previous=info["active"], auto=False)
    with tempfile.NamedTemporaryFile(dir=root, delete=False) as f:
        f.write(json.dumps(info).encode())
    os.replace(f.name, state)
    print("Restored", info["active"])
else:
    runpy.run_path(str(entry(info["active"])), run_name="__main__")
