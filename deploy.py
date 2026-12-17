"""Windows recipes are local and reviewed; the network feed cannot add commands."""
import hashlib,json,os,re,shutil,subprocess,sys,threading,time,venv
from pathlib import Path

ROOT=Path(__file__).resolve().parent
PLANS=json.loads((ROOT/"recipes.json").read_text("utf8"))
STATE_LOCK=threading.Lock()

def location(key):
    return ROOT/"runtimes"/(hashlib.sha256((key+str(PLANS[key])).encode()).hexdigest()[:14])

def config(key):
    mode,spec,*args=PLANS[key]
    if mode=="http":return {"url":spec}
    root=location(key)
    src=root/"src"
    scripts=root/"env"/"Scripts"
    if mode=="py":
        entry=scripts/(args[0]+".exe")
        argv=args[1:]
    elif mode=="gitpy":
        entry=scripts/"python.exe"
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

def install(k,repo,progress):
    mode,spec,*args=PLANS[k]
    root=location(k)
    root.mkdir(exist_ok=True,parents=True)
    src=root/"src"
    env={n:v for n,v in os.environ.items() if n.upper() in {
        "SYSTEMROOT","WINDIR","USERPROFILE","APPDATA","LOCALAPPDATA","PATH","PATHEXT","TEMP","TMP","COMSPEC","PROGRAMFILES","HOMEDRIVE","HOMEPATH"}}
    env.update(GIT_TERMINAL_PROMPT="0",PIP_NO_INPUT="1",PIP_DISABLE_PIP_VERSION_CHECK="1")
    def run(*args,cwd=root):
        subprocess.run(args,cwd=cwd,env=env,check=True,timeout=360,stdin=subprocess.DEVNULL,
                       stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=0x08000000)
    if mode.startswith("git"):
        progress("正在下载固定提交")
        if not re.fullmatch(r"[0-9a-f]{40}",spec):raise ValueError
        git=shutil.which("git.exe")
        if not git:raise FileNotFoundError
        if not src.exists():run(git,"init",str(src))
        if not (src/".git").is_dir():raise ValueError
        run(git,"-c","credential.helper=","fetch","--depth=1","--no-tags","https://github.com/"+repo+".git",spec,cwd=src)
        run(git,"checkout","--detach",spec,cwd=src)
    if mode=="gitjs":
        progress("正在安装 Node 依赖")
        work=src/args[0]
        npm=shutil.which("npm.cmd")
        if not npm or not shutil.which("node.exe"):raise FileNotFoundError
        run(npm,"ci" if (work/"package-lock.json").exists() else "install","--ignore-scripts","--no-audit","--no-fund",cwd=work)
        if len(args)>2:
            progress("正在编译 TypeScript")
            run(npm,"--ignore-scripts","run","build",cwd=work)
        if not (work/args[1]).is_file():raise FileNotFoundError
    else:
        progress("正在建立独立 Python 环境")
        venv.EnvBuilder(with_pip=True).create(root/"env")
        py=root/"env/Scripts/python.exe"
        progress("正在安装 Python 依赖")
        pip=[py,"-I","-m","pip","--isolated","install","--prefer-binary"]
        if mode=="py":run(*pip,spec)
        elif args[0]=="-m":run(*pip,".",cwd=src)
        else:
            if not (src/args[0]).is_file():raise FileNotFoundError
            run(*pip,*(x for req in args[1:] for x in ("-r",req)),cwd=src)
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
    return obj

def start(k,repo,commit):
    root=location(k)
    root.mkdir(exist_ok=True,parents=True)
    import msvcrt
    lock=(root/"lock").open("a+b")
    try:msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
    except Exception:
        lock.close()
        return status(k)
    def mark(label,pending=True):
        f=root/"status.tmp"
        f.write_text(json.dumps(dict(status=label,pending=pending)),"utf8")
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
            nonlocal phase
            phase=s
            mark(s)
        try:
            if not (root/"ready").exists():install(k,repo,progress)
            progress("正在检查配置版本并注册")
            commit()
            mark("已注册。重启 Codex 后再检测连接。",False)
        except Exception as e:
            mark(phase+"失败 · "+type(e).__name__+"。检查网络、依赖或配置冲突后重试。",False)
        finally:lock.close()
    mark("准备部署，请保持 Codex 打开")
    threading.Thread(target=worker,daemon=True).start()
    return status(k)
