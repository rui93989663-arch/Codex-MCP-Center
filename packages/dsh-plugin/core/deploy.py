"""Windows recipes are local and reviewed; the network feed cannot add commands."""
import hashlib,json,os,re,shutil,subprocess,sys,threading,time,venv
from pathlib import Path

from updater import ROOT, CODE, lock_file
PLANS=json.loads((CODE/"recipes.json").read_text("utf8"))
STATE_LOCK=threading.Lock()
IS_WIN=os.name=="nt"

def venv_bin(root):
    return root/"env"/("Scripts" if IS_WIN else "bin")

def py_exe(root):
    return venv_bin(root)/("python.exe" if IS_WIN else "python")

def which_tool(name):
    candidates=(name+".exe",name+".cmd",name) if IS_WIN else (name,)
    for cand in candidates:
        found=shutil.which(cand)
        if found:return found
    return None

def location(key):
    return ROOT/"runtimes"/(hashlib.sha256((key+str(PLANS[key])).encode()).hexdigest()[:14])

def config(key):
    mode,spec,*args=PLANS[key]
    if mode=="http":return {"url":spec}
    root=location(key)
    src=root/"src"
    scripts=venv_bin(root)
    if mode=="py":
        entry=scripts/(args[0]+(".exe" if IS_WIN else ""))
        argv=args[1:]
    elif mode=="gitpy":
        entry=py_exe(root)
        argv=args if args[0]=="-m" else [str(src/args[0])]
    else:
        entry="node"
        argv=[str(src/args[0]/args[1])]
    cfg={"command":str(entry),"args":argv,"startup_timeout_sec":60}
    if mode.startswith("git"):cfg["cwd"]=str(src/args[0] if mode=="gitjs" else src)
    if key=="platformio":cfg["env"]={"PLATFORMIO_MCP_POLICY":"build_only"}
    return cfg

def owned(k,v):
    return k in PLANS and {i:x for i,x in v.items() if i!="enabled"}==config(k)

def activity(line):
    # Never persist raw command output (URLs and credentials may be present).
    m=re.fullmatch(r"Progress (\d{1,18}) of (\d{1,18})",line)
    if m and int(m[2]):
        return "当前文件下载",min(100,int(m[1])*100//int(m[2]))
    m=re.search(r"(Receiving objects|Resolving deltas):\s+(\d{1,3})%",line)
    if m:
        return ("接收源码" if m[1].startswith("Receiving") else "解析源码"),min(100,int(m[2]))
    for prefix,label in [("Collecting ","解析依赖"),("Downloading ","下载"),("Using cached ","读取缓存")]:
        if line.startswith(prefix):
            name=re.match(r"[a-zA-Z0-9_][a-zA-Z0-9_.-]{0,60}",line[len(prefix):])
            return label+(" · "+name[0] if name and name[0] not in ("http","https") else ""),None
    if line.startswith("Installing collected packages"):return "正在写入依赖包",None
    if "Retrying" in line or "Attempting to resume" in line:return "网络中断，正在重试",None
    if "npm http fetch" in line:return "正在获取 npm 依赖",None

def monitored(args,cwd,env,notify,timeout=360):
    with subprocess.Popen(args,cwd=cwd,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT,creationflags=0x08000000 if os.name=="nt" else 0,text=True,
                          encoding="utf8",errors="replace") as proc:
        def read():
            last=0
            while line:=proc.stdout.readline(8192):
                event=activity(line.strip())
                if event and time.monotonic()-last>=.2:
                    last=time.monotonic()
                    try:notify(*event)
                    except OSError:pass
        thread=threading.Thread(target=read,daemon=True)
        thread.start()
        try:
            code=proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()
            raise
        finally:
            thread.join()
        if code:raise subprocess.CalledProcessError(code,args)

def install(k,repo,progress,notify=lambda *_:None):
    mode,spec,*args=PLANS[k]
    root=location(k)
    root.mkdir(exist_ok=True,parents=True)
    src=root/"src"
    if IS_WIN:
        allow={"SYSTEMROOT","WINDIR","USERPROFILE","APPDATA","LOCALAPPDATA","PATH","PATHEXT","TEMP","TMP","COMSPEC","PROGRAMFILES","HOMEDRIVE","HOMEPATH"}
        env={n:v for n,v in os.environ.items() if n.upper() in allow}
    else:
        allow={"HOME","PATH","TMPDIR","LANG","LC_ALL","USER"}
        env={n:v for n,v in os.environ.items() if n in allow}
    env.update(GIT_TERMINAL_PROMPT="0",PIP_NO_INPUT="1",PIP_DISABLE_PIP_VERSION_CHECK="1")
    def run(*args,cwd=root):
        monitored(args,cwd,env,notify)
    if mode.startswith("git"):
        progress("正在下载固定提交")
        if not re.fullmatch(r"[0-9a-f]{40}",spec):raise ValueError
        git=which_tool("git")
        if not git:raise FileNotFoundError
        if not src.exists():run(git,"init",str(src))
        if not (src/".git").is_dir():raise ValueError
        run(git,"-c","credential.helper=","fetch","--progress","--depth=1","--no-tags","https://github.com/"+repo+".git",spec,cwd=src)
        run(git,"checkout","--detach",spec,cwd=src)
    if mode=="gitjs":
        progress("正在安装 Node 依赖")
        work=src/args[0]
        npm=which_tool("npm")
        if not npm or not which_tool("node"):raise FileNotFoundError
        run(npm,"ci" if (work/"package-lock.json").exists() else "install","--loglevel=http","--ignore-scripts","--no-audit","--no-fund",cwd=work)
        if len(args)>2:
            progress("正在编译 TypeScript")
            run(npm,"--ignore-scripts","run","build",cwd=work)
        if not (work/args[1]).is_file():raise FileNotFoundError
    else:
        progress("正在建立独立 Python 环境")
        venv.EnvBuilder(with_pip=True).create(root/"env")
        py=py_exe(root)
        progress("正在安装 Python 依赖")
        pip=[py,"-I","-u","-m","pip","--isolated","install","--prefer-binary"]
        renderer=root/"env/Lib/site-packages/pip/_internal/cli/progress_bars.py"
        if renderer.is_file() and b"_raw_progress_bar" in renderer.read_bytes():
            pip.extend(["--progress-bar","raw"])
        if mode=="py":run(*pip,spec)
        elif args[0]=="-m":run(*pip,".",cwd=src)
        else:
            if not (src/args[0]).is_file():raise FileNotFoundError
            run(*pip,*(x for req in args[1:] for x in ("-r",req)),cwd=src)
        progress("正在验证 Python 依赖")
        run(py,"-I","-m","pip","check")
        if not Path(config(k)["command"]).is_file():raise FileNotFoundError
    (root/"ready").touch()

def status(k):
    f=location(k)/"status.json"
    if not f.exists():return {"pending":False,"status":"未找到任务，请刷新"}
    for attempt in range(12):
        try:
            with STATE_LOCK:
                obj=json.loads(f.read_text("utf8"))
            break
        except (PermissionError,FileNotFoundError):
            if attempt==11:raise
            time.sleep(.02)
    if obj["pending"] and time.time()-f.stat().st_mtime>480:
        return {"pending":False,"status":"任务可能中断，请刷新核对配置后重试"}
    if obj.get("pending") and "started" in obj:
        obj["elapsed"]=max(0,int(time.time()-obj["started"]))
    return obj

def orphan_runtimes(active_keys,root=ROOT):
    """Return unreferenced 14-hex runtime directories (never symlinks or active jobs)."""
    base=root/"runtimes"
    if not base.is_dir() or base.is_symlink():
        return []
    keep={location(k).name for k in active_keys if k in PLANS}
    for k in PLANS:
        try:
            if (location(k)/"status.json").is_file() and status(k).get("pending"):
                keep.add(location(k).name)
        except Exception:
            keep.add(location(k).name)
    found=[]
    for entry in base.iterdir():
        if entry.is_symlink() or not entry.is_dir() or not re.fullmatch(r"[a-f0-9]{14}",entry.name):
            continue
        if entry.name in keep:
            continue
        total=0
        for p in entry.rglob("*"):
            if not p.is_symlink() and p.is_file():
                try:total+=p.stat().st_size
                except OSError:pass
        found.append((entry,total))
    return found

def _rmtree(entry):
    def on_err(func,path,exc):
        err=exc[1] if isinstance(exc,tuple) else exc
        if isinstance(err,PermissionError):
            os.chmod(path,0o700)
            func(path)
        else:
            raise err
    if sys.version_info>=(3,12):
        shutil.rmtree(entry,onexc=on_err)
    else:
        shutil.rmtree(entry,onerror=on_err)

def clean_orphans(active_keys,root=ROOT):
    removed=0
    for entry,_ in orphan_runtimes(active_keys,root):
        _rmtree(entry)
        removed+=1
    return removed

def start(k,repo,commit):
    root=location(k)
    root.mkdir(exist_ok=True,parents=True)
    lock=(root/"lock").open("a+b")
    try:lock_file(lock)
    except Exception:
        lock.close()
        return status(k)
    started=time.time()
    mode=PLANS[k][0]
    cached=(root/"ready").exists()
    total=1 if cached else {"py":4,"gitpy":5,"gitjs":3+int(len(PLANS[k])>4)}[mode]
    step=0
    def mark(label,pending=True,detail="",percent=None,success=False):
        f=root/"status.tmp"
        f.write_text(json.dumps(dict(status=label,pending=pending,step=step,total=total,
            started=started,elapsed=max(0,int(time.time()-started)),detail=detail,
            percent=percent,success=success)),"utf8")
        for attempt in range(12):
            try:
                with STATE_LOCK:
                    os.replace(f,root/"status.json")
                break
            except PermissionError:
                if attempt==11:raise
                time.sleep(.02)
    def worker():
        phase="初始化"
        def progress(s):
            nonlocal phase,step
            step+=1
            phase=s
            mark(s)
        try:
            if not cached:install(k,repo,progress,lambda d,p:mark(phase,True,d,p))
            progress("正在检查配置版本并注册")
            commit()
            mark("已注册。重启 Codex 后再检测连接。",False,success=True)
        except Exception as e:
            mark(phase+"失败 · "+type(e).__name__+"。检查网络、依赖或配置冲突后重试。",False)
        finally:lock.close()
    mark("准备部署，请保持 Codex 打开")
    threading.Thread(target=worker,daemon=True).start()
    return status(k)
