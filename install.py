"""Run from an extracted release: python -I install.py"""
import os,sys,subprocess,shutil,json
from pathlib import Path

import hashlib, tomllib, tempfile
sys.path.insert(0,str(Path(__file__).resolve().parent))
from updater import VERSION, FILES, save, stage
def main():
    src=Path(__file__).resolve().parent
    if sys.version_info < (3,11):
        sys.exit("Requires Python 3.11 or later (3.13 recommended)")
    home=Path(os.environ.get("CODEX_HOME") or Path.home()/".codex").resolve()
    target=home/"mcp"/"mcp-center"
    if set(sys.argv[1:])-{"--check","--upgrade"}:sys.exit("Unknown option")
    upgrading="--upgrade" in sys.argv
    codex=shutil.which("codex.exe" if sys.platform=="win32" else "codex")
    if not codex and sys.platform=="win32":
        result=subprocess.check_output(["powershell.exe","-NoProfile","-Command","(Get-AppxPackage OpenAI.Codex).InstallLocation"],text=True).strip()
        if result and Path(result).is_absolute():
            codex=str(Path(result)/"app/resources/codex.exe")
    if not codex or not Path(codex).is_file():sys.exit("Codex CLI not found")
    entries=json.loads(subprocess.check_output([codex,"mcp","list","--json"],cwd=home))
    names=[x["name"] for x in entries if x["name"] in ("sidebar-probe","mcp-center")]
    if upgrading:
        if len(names)!=1:sys.exit("Expected one v1.4.0 registration")
        name=names[0]
        target=home/"mcp"/("sidebar-probe" if name=="sidebar-probe" else "mcp-center-1.4.0")
        args=tomllib.loads((home/"config.toml").read_text("utf8"))["mcp_servers"][name]["args"]
        if len(args)!=2 or args[0]!="-I" or Path(args[1])!=target/"server.py" or target.resolve()!=target:
            sys.exit("Unexpected registration")
        digest=hashlib.sha256((target/"server.py").read_text("utf8").encode()).hexdigest()
        if digest!="d93e69a17df619933e57ec869a37c43b8bc34bd4039f47f727d0009ab8286993" or any((target/n).exists() for n in ("server-legacy.py","versions.json","versions")):
            sys.exit("Expected unmodified v1.4.0 entry point")
    elif names:
        sys.exit("A center is already registered. No changes made.")
    elif target.exists():sys.exit("Destination already exists. No overwrite.")
    if "--check" in sys.argv:
        print("Preflight OK");return
    target.mkdir(parents=True,exist_ok=upgrading)
    stage(target,VERSION,{n:(src/n).read_bytes() for n in FILES})
    if upgrading:
        shutil.copyfile(target/"server.py",target/"server-legacy.py")
    save(target/"versions.json",dict(active=VERSION,previous="1.4.0" if upgrading else "",auto=False))
    with tempfile.NamedTemporaryFile(dir=target,delete=False) as f:
        f.write((src/"launcher.py").read_bytes())
    os.replace(f.name,target/"server.py")
    if upgrading:
        print("Migrated. Restart Codex.");return
    subprocess.run([codex,"mcp","add","mcp-center","--",sys.executable,"-I",str(target/"server.py")],cwd=home,check=True)
    print("Registered mcp-center. Restart Codex and open More.")
if __name__=="__main__":main()
