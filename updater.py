"""Only stable releases of the upstream project; never use a community URL."""
import hashlib, io, json, os, re, tempfile, time, urllib.request, zipfile
from pathlib import Path
from urllib.parse import urlsplit

VERSION = "2.1.0"
CODE = Path(__file__).resolve().parent
ROOT = CODE.parent.parent if CODE.parent.name == "versions" else CODE
FILES = "server.py ag_server.py center.py updater.py library.py deploy.py community.py handshake.py doctor.py clients.py scenes.json recipes.json market.json catalog.json index.html".split()
URL = "https://github.com/rui93989663-arch/Codex-MCP-Center/releases/"
PREFIX = "Codex-MCP-Center/"

def number(v):
    if not re.fullmatch(r"[0-9]{1,6}\.[0-9]{1,6}\.[0-9]{1,6}", v):
        raise ValueError("Invalid stable version")
    return tuple(map(int, v.split(".")))

def release_notes(text, version):
    number(version)
    headings = re.finditer(r"(?m)^# v([^\s]+)(?:[ \t]+[^\n]*)?$", text)
    first = next(headings, None)
    if not first or first.start()!=0 or first[1]!=version:
        raise ValueError("Invalid first release heading")
    following = next(headings, None)
    return text[:following.start() if following else None].rstrip()

def lock_file(f, wait=False):
    f.seek(0)
    if os.name=="nt":
        import msvcrt
        msvcrt.locking(f.fileno(), msvcrt.LK_LOCK if wait else msvcrt.LK_NBLCK, 1)
    else:
        import fcntl
        fcntl.flock(f, fcntl.LOCK_EX | (0 if wait else fcntl.LOCK_NB))

def save(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        f.write(json.dumps(data).encode())
    os.replace(f.name, path)

def stage(root, version, files):
    number(version)
    for name in FILES:
        body = files[name].decode("utf8")
        if name.endswith(".py"):
            compile(body, name, "exec")
        if name.endswith(".json"):
            json.loads(body)
    if f'VERSION = "{version}"' not in files["updater.py"].decode().splitlines():
        raise ValueError("Version mismatch")
    folder = root / "versions"
    folder.mkdir(exist_ok=True)
    dest = folder / version
    if dest.exists():
        if not all((dest / n).read_bytes() == files[n] for n in FILES):
            raise ValueError("Version already exists with different contents")
        return
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        work = Path(tmp) / "payload"
        work.mkdir()
        for name in FILES:
            (work / name).write_bytes(files[name])
        work.rename(dest)

def fetch(path, limit):
    with urllib.request.urlopen(URL + path, timeout=6) as response:
        u = urlsplit(response.url)
        if u.scheme != "https" or u.hostname not in ("github.com", "release-assets.githubusercontent.com", "objects.githubusercontent.com"):
            raise ValueError("Unexpected release host")
        data = response.read(limit + 1)
        if len(data) > limit:
            raise ValueError("Too large")
        return data

def latest():
    with urllib.request.urlopen(urllib.request.Request(URL+"latest", method="HEAD"), timeout=6) as response:
        if not response.url.startswith(URL+"tag/v"):
            raise ValueError("Not a stable release")
        version = response.url.removeprefix(URL+"tag/v")
        number(version)
        return version

def package(version):
    number(version)
    path = "download/v" + version + "/"
    name = "Codex-MCP-Center-v" + version + "-Windows.zip"
    sums = fetch(path+"SHA256SUMS.txt", 4096).decode().split()
    raw = fetch(path+name, 8 << 20)
    if sums != [hashlib.sha256(raw).hexdigest(), name]:
        raise ValueError("Checksum mismatch")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        if len(set(z.namelist())) != len(z.namelist()):
            raise ValueError("Duplicate files")
        result = {}
        for n in FILES:
            item = z.getinfo(PREFIX+n)
            if item.file_size > 2 << 20:
                raise ValueError("Oversized file")
            result[n] = z.read(item)
        return result

def control(command, root=ROOT):
    path = root / "versions.json"
    if not path.exists():
        return {"message":"请用发行包 install.py 安装后再更新。"}
    # Serialize the short settings writes and downloads across Codex processes.
    with (root / "update.lock").open("a+b") as lock:
        lock_file(lock)
        s = json.loads(path.read_text("utf8"))
        if command == "disable":
            s.update(auto=False)
        elif command == "enable":
            s.update(auto=True, checked=0)
        elif command == "rollback":
            prev = s.get("previous", "")
            try:
                number(prev)
                script = root / "server-legacy.py" if prev == "1.4.0" else root / "versions" / prev / "server.py"
                if not script.is_file():
                    raise FileNotFoundError
            except Exception:
                s["message"] = "未找到可回退的上一版本。"
            else:
                s.update(active=prev, previous=s.get("active", VERSION), auto=False)
                s["message"] = "已回退至 v"+prev+"，请完全退出并重启 Codex。"
        elif command in ("check","install","tick") and s["active"] == VERSION:
            if command != "tick" or (s.get("auto") and time.time()-s.get("checked",0)>86400):
                s["checked"] = time.time()
                try:
                    v = latest()
                    s["message"] = "已是最新稳定版"
                    if number(v) > number(VERSION):
                        s["message"] = "发现 v"+v
                        if command != "check":
                            stage(root, v, package(v))
                            s.update(previous=VERSION, active=v)
                except Exception:
                    s["message"] = "检查或校验失败，请检查网络和发行包，当前版本未变。"
        if command != "state":
            save(path, s)
        msg = s.get("message","尚未检查")
        if s["active"] != VERSION:
            msg = "已切换至 v"+s["active"]+"，请完全退出并重启 Codex。"
        return {"message":msg, "auto":s.get("auto",False), "previous":s.get("previous","")}
