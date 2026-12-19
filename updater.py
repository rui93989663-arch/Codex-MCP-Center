"""Only stable releases of the upstream project; never use a community URL."""
import hashlib, io, json, os, re, tempfile, threading, time, urllib.request, zipfile
from pathlib import Path
from urllib.parse import urlsplit

VERSION = "2.1.2"
CODE = Path(__file__).resolve().parent
ROOT = CODE.parent.parent if CODE.parent.name == "versions" else CODE
FILES = "server.py center.py updater.py library.py deploy.py community.py handshake.py doctor.py clients.py scenes.json recipes.json market.json catalog.json index.html".split()
URL = "https://github.com/rui93989663-arch/Codex-MCP-Center/releases/"
PREFIX = "Codex-MCP-Center/"
PROGRESS_LOCK = threading.Lock()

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

def fetch(path, limit, on_progress=None):
    with urllib.request.urlopen(URL + path, timeout=6) as response:
        u = urlsplit(response.url)
        if u.scheme != "https" or u.hostname not in ("github.com", "release-assets.githubusercontent.com", "objects.githubusercontent.com"):
            raise ValueError("Unexpected release host")
        cl = response.headers.get("Content-Length") if getattr(response, "headers", None) else None
        total = int(cl) if cl and str(cl).isdigit() and int(cl) > 0 else 0
        if on_progress is None:
            data = response.read(limit + 1)
            if len(data) > limit:
                raise ValueError("Too large")
            return data
        buf = bytearray()
        last = 0.0
        while True:
            chunk = response.read(32768)
            if not chunk:
                break
            buf.extend(chunk)
            if len(buf) > limit:
                raise ValueError("Too large")
            now = time.monotonic()
            if now - last >= 0.15:
                last = now
                on_progress(len(buf), total)
        on_progress(len(buf), total)
        return bytes(buf)

def latest():
    with urllib.request.urlopen(urllib.request.Request(URL+"latest", method="HEAD"), timeout=6) as response:
        if not response.url.startswith(URL+"tag/v"):
            raise ValueError("Not a stable release")
        version = response.url.removeprefix(URL+"tag/v")
        number(version)
        return version

def package(version, on_progress=None):
    number(version)
    path = "download/v" + version + "/"
    name = "Codex-MCP-Center-v" + version + "-Windows.zip"
    sums = fetch(path+"SHA256SUMS.txt", 4096).decode().split()
    raw = fetch(path+name, 8 << 20, on_progress) if on_progress is not None else fetch(path+name, 8 << 20)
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

def _write_progress(root, obj):
    target = root / "update-status.json"
    with PROGRESS_LOCK:
        with tempfile.NamedTemporaryFile(dir=root, delete=False) as f:
            f.write(json.dumps(obj, ensure_ascii=False).encode("utf8"))
        for attempt in range(12):
            try:
                os.replace(f.name, target)
                break
            except PermissionError:
                if attempt == 11:
                    Path(f.name).unlink(missing_ok=True)
                    raise
                time.sleep(0.02)

def read_progress(root=ROOT):
    target = root / "update-status.json"
    if not target.is_file():
        return None
    for attempt in range(12):
        try:
            with PROGRESS_LOCK:
                obj = json.loads(target.read_text("utf8"))
            break
        except (PermissionError, FileNotFoundError):
            if attempt == 11:
                return None
            time.sleep(0.02)
        except Exception:
            return None
    if obj.get("pending") and time.time() - target.stat().st_mtime > 180:
        return {**obj, "pending": False, "success": False, "status": "更新任务超时或中断，请重试。"}
    if obj.get("pending") and "started" in obj:
        obj["elapsed"] = max(0, int(time.time() - obj["started"]))
    return obj

def start_install(root=ROOT):
    cur = read_progress(root)
    if cur and cur.get("pending"):
        return cur
    started = time.time()
    def mark(status, pending=True, step=0, total=4, percent=0, detail="", success=False):
        _write_progress(root, {
            "status": status, "pending": pending, "step": step, "total": total,
            "percent": percent, "detail": detail, "success": success,
            "started": started, "elapsed": max(0, int(time.time() - started)),
        })
    mark("正在检查最新稳定版…", True, 1, 4, 10)
    def worker():
        path = root / "versions.json"
        try:
            with (root / "update.lock").open("a+b") as lock:
                lock_file(lock, wait=True)
                s = json.loads(path.read_text("utf8"))
                s["checked"] = time.time()
                v = latest()
                if number(v) <= number(VERSION):
                    s["message"] = "已是最新稳定版"
                    save(path, s)
                    mark("已是最新稳定版", False, 4, 4, 100, "", True)
                    return
                mark(f"正在下载 v{v} 发行包…", True, 2, 4, 15)
                def on_dl(done, total):
                    pct = 15 + int(60 * done / total) if total else min(75, 15 + done // 4096)
                    detail = f"{done // 1024} KB / {total // 1024} KB" if total else f"{done // 1024} KB"
                    mark(f"正在下载 v{v} 发行包…", True, 2, 4, pct, detail)
                files = package(v, on_progress=on_dl)
                mark(f"正在校验并解压 v{v}…", True, 3, 4, 85)
                stage(root, v, files)
                s.update(previous=VERSION, active=v, message="发现 v" + v)
                save(path, s)
                mark(f"已切换至 v{v}，请完全退出并重启 Codex。", False, 4, 4, 100, "", True)
        except Exception:
            try:
                s = json.loads(path.read_text("utf8"))
                s["message"] = "检查或校验失败，请检查网络和发行包，当前版本未变。"
                save(path, s)
            except Exception:
                pass
            mark("检查或校验失败，请检查网络和发行包，当前版本未变。", False, 0, 4, 0, "", False)
    threading.Thread(target=worker, daemon=True).start()
    return read_progress(root)

def control(command, root=ROOT):
    path = root / "versions.json"
    if not path.exists():
        return {"message":"请用发行包 install.py 安装后再更新。"}
    if command == "start":
        prog = start_install(root)
        s = json.loads(path.read_text("utf8"))
        msg = s.get("message", "尚未检查")
        if s["active"] != VERSION:
            msg = "已切换至 v"+s["active"]+"，请完全退出并重启 Codex。"
        return {"message": msg, "auto": s.get("auto", False), "previous": s.get("previous", ""), "progress": prog}
    if command == "progress":
        s = json.loads(path.read_text("utf8"))
        msg = s.get("message", "尚未检查")
        if s["active"] != VERSION:
            msg = "已切换至 v"+s["active"]+"，请完全退出并重启 Codex。"
        return {"message": msg, "auto": s.get("auto", False), "previous": s.get("previous", ""), "progress": read_progress(root)}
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
        res = {"message":msg, "auto":s.get("auto",False), "previous":s.get("previous","")}
        if command == "state":
            prog = read_progress(root)
            if prog:
                res["progress"] = prog
        return res
