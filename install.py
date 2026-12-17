"""Run from an extracted release on Windows: python -I install.py"""
import os,sys,subprocess,shutil,json
from pathlib import Path

FILES="server.py center.py library.py deploy.py community.py recipes.json market.json catalog.json index.html".split()
def main():
    src=Path(__file__).resolve().parent
    if sys.platform!="win32" or sys.version_info < (3,11):
        sys.exit("Requires Windows and Python 3.11 or later (3.13 recommended)")
    home=Path(os.environ.get("CODEX_HOME") or Path.home()/".codex").resolve()
    target=home/"mcp"/"mcp-center-1.4.0"
    codex=shutil.which("codex.exe")
    if not codex:
        result=subprocess.check_output(["powershell.exe","-NoProfile","-Command","(Get-AppxPackage OpenAI.Codex).InstallLocation"],text=True).strip()
        if result and Path(result).is_absolute():
            codex=str(Path(result)/"app/resources/codex.exe")
    if not codex or not Path(codex).is_file():sys.exit("Codex CLI not found")
    entries=json.loads(subprocess.check_output([codex,"mcp","list","--json"],cwd=home))
    if any(x["name"] in ("sidebar-probe","mcp-center") for x in entries):
        sys.exit("A center is already registered. No changes made.")
    if target.exists():sys.exit("Destination already exists. No overwrite.")
    if "--check" in sys.argv:
        print("Preflight OK");return
    target.mkdir(parents=True)
    for f in FILES:shutil.copyfile(src/f,target/f)
    subprocess.run([codex,"mcp","add","mcp-center","--",sys.executable,"-I",str(target/"server.py")],cwd=home,check=True)
    print("Registered mcp-center. Restart Codex and open More.")
if __name__=="__main__":main()
