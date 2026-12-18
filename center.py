import asyncio, copy, hashlib, json, os, re, shutil, subprocess, tempfile, time, tomllib
import library as lib
import deploy,community
from pathlib import Path

from updater import CODE, ROOT as BASE, VERSION, control
CFG = BASE.parents[1] / "config.toml"
BACK = BASE / "backups"
TITLE = "MCP 管理中心"
# A new resource identity prevents old sidebar documents surviving an upgrade.
BUILD = hashlib.sha256(b"".join((CODE/f).read_bytes() for f in
    ("index.html","catalog.json","market.json","library.py","center.py","server.py","recipes.json","deploy.py","community.py"))).hexdigest()[:12]
URI = f"ui://sidebar-probe/center-{VERSION}-{BUILD}.html"
DATA = {
 "easyeda-pro": ("嘉立创 EDA", "电子设计", "原理图、元件和 PCB 设计辅助"),
 "solidworks": ("SolidWorks", "机械设计", "零件与装配建模 · 需本机 SOLIDWORKS"),
 "copper": ("Copper · KiCad", "电子设计", "检查电路板与制造文件 · 需 KiCad"),
 "embedded-debugger": ("嵌入式调试", "嵌入式", "J-Link 调试与目标状态检查"),
 "platformio": ("PlatformIO", "嵌入式", "固件工程和编译 · 保留原有权限策略"),
 "stm32cubemx": ("STM32CubeMX", "嵌入式", "STM32 外设配置与工程生成"),
 "chrome-devtools": ("Chrome DevTools", "开发工具", "浏览器页面检查及性能分析"),
 "node_repl": ("Node REPL", "开发工具", "交互式 JavaScript 运行环境"),
 "cua_repl": ("电脑操作", "系统", "桌面和浏览器交互"),
 "codex_app": ("Codex App", "系统", "客户端集成工具"),
 "context7": ("Context7", "开发工具", "查询编程库文档 · 查询会发送至外部服务"),
 "playwright": ("Playwright", "开发工具", "浏览器自动化 · 可操作网页和读取页面数据"),
 "sequential-thinking": ("Sequential Thinking", "开发工具", "分步组织、修订和检查推理过程"),
 "memory": ("Memory", "开发工具", "以知识图谱在本机持久保存信息"),
}
PACK = {"context7":"@upstash/context7-mcp@4.9.14", "playwright":"@playwright/mcp@0.0.87",
        "sequential-thinking":"@modelcontextprotocol/server-sequential-thinking@2.2.1",
        "memory":"@modelcontextprotocol/server-memory@2.2.3"}
CATALOG=json.loads((CODE/"catalog.json").read_text("utf8"))
CATALOG.update(json.loads((CODE/"market.json").read_text("utf8")))
for key, item in CATALOG.items():
    if "title" in item:
        DATA[key]=(item["title"],item["cat"],item["desc"])
    if "pkg" in item:
        PACK[key]=item["pkg"]

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def fingerprint(v):
    return digest(json.dumps(v,sort_keys=True,ensure_ascii=False,separators=(",",":")).encode("utf8"))[:16]

def read(raw):
    return tomllib.loads(raw.decode("utf-8-sig"))

def cli_path():
    # WindowsApps permits opening a known package path but not listing the root.
    node = read(CFG.read_bytes()).get("mcp_servers",{}).get("node_repl",{}).get("command","")
    root = Path("C:/Program Files/WindowsApps")
    for parent in Path(node).parents:
        if parent.parent == root and parent.match("OpenAI.Codex_*__2p2nqsd0c76g0"):
            exe = parent / "app/resources/codex.exe"
            if exe.is_file():
                return exe
    exe = shutil.which("codex.exe")
    if not exe:
        raise FileNotFoundError
    return Path(exe)

def extras():
    result = subprocess.run([cli_path(),"mcp","list","--json"], cwd=BASE, capture_output=True,
                            stdin=subprocess.DEVNULL, timeout=12, check=True, creationflags=0x08000000)
    return {x["name"]:x["enabled"] for x in json.loads(result.stdout)}

def preflight():
    # Inspect the same command names as deploy.install; never run a candidate.
    from importlib.util import find_spec
    return {"Python": True, "venv":find_spec("venv") is not None,
            "ensurepip":find_spec("ensurepip") is not None,
            **{label:bool(shutil.which(name)) for label,name in
               [("Git","git.exe"),("Node.js","node.exe"),("npm","npm.cmd"),("npx","npx.cmd")]}}

def snapshot():
    prefs=lib.prefs(BASE)
    catalog={**CATALOG,**prefs["imports"]}
    feed=prefs.get("feed",{})
    known={item["repo"].lower() for item in catalog.values()}
    for item in feed.get("items",[]):
        if item["repo"].lower() not in known:
            catalog["community-"+digest(item["repo"].encode())[:16]]={**item,"community":True,"guide":"仅为社区推荐。请检查上游源码与安装说明；订阅不会自动执行代码。"}
    raw = CFG.read_bytes()
    servers = read(raw).get("mcp_servers",{})
    try:
        other = extras()
        warn = ""
    except Exception as exc:
        reason = {FileNotFoundError:"找不到 Codex CLI", PermissionError:"无执行权限",
                  subprocess.TimeoutExpired:"查询超时", json.JSONDecodeError:"返回格式异常"}.get(type(exc),type(exc).__name__)
        other, warn = {}, f"插件列表加载失败（{reason}），当前仅显示用户配置和精选目录。请刷新重试。"
    rows = []
    for k in dict.fromkeys([*DATA,*servers,*other,*catalog]):
        if k in ("sidebar-probe","mcp-center") or not (k in servers or k in other or k in catalog):
            continue
        v = servers.get(k,{})
        installed = k in servers or k in other
        local = k in servers and k != "node_repl" and bool(re.fullmatch(r"[\w-]+",k))
        title,cat,desc = DATA.get(k,(k,"其他","自定义 MCP 服务"))
        item=catalog.get(k,{})
        if k in prefs["imports"] or item.get("community"):
            title,cat,desc=item["title"],item["cat"],item["desc"]
        pkg=PACK.get(k,item.get("pkg",""))
        managed=local and lib.managed(v,pkg) and not set(v)-{"command","args","enabled"}
        if item.get("community") and installed:continue
        missing_env=[name for name in v.get("env_vars",[]) if isinstance(name,str) and not os.environ.get(name) and name not in (v.get("env") or {})] if k in servers and isinstance(v.get("env_vars"),list) else []
        rows.append(dict(id=k,title=title,cat=cat,desc=desc,installed=installed,
             plan=deploy.PLANS.get(k),owned=local and deploy.owned(k,v),community=bool(item.get("community")),
             favorite=k in prefs["stars"],managed=managed,current=v["args"][1] if managed else "",
             repo=item.get("repo",""), stars=item.get("stars",0), guide=item.get("guide",""),
             icon=item.get("icon","code"),market=bool(item and ("title" in item or k in PACK)),
             origin="用户配置" if k in servers else "客户端 / 插件" if installed else "精选目录",
             active=v.get("enabled",True) if k in servers else other.get(k,False),
             editable=local, test=local and k in catalog and bool(v.get("command")),
             missing_env=missing_env,
             package=pkg, transport="HTTP" if "url" in v else "本地" if k in servers else ""))
    rev=digest(raw)
    saved_checks=prefs.get("checks",{})
    checks={k:{key:val for key,val in item.items() if key in ("tools","tokens","ms","partial","ts")}
            for k,item in saved_checks.items()
            if k in servers and isinstance(item,dict) and item.get("fp")==fingerprint(servers[k])}
    orphan_list=deploy.orphan_runtimes(set(servers)|set(other),BASE)
    orphans={"count":len(orphan_list),"bytes":sum(sz for _,sz in orphan_list)}
    running=""
    interrupted=[]
    for key in deploy.PLANS:
        try:
            if not (deploy.location(key)/"status.json").is_file():continue
            state=deploy.status(key)
            if state.get("pending"):
                running=running or key
            elif key not in servers and key not in other and not state.get("success") and any(
                    word in state.get("status","") for word in ("失败","中断")):
                interrupted.append(key)
        except (ValueError,OSError,KeyError,TypeError,AttributeError):
            continue
    return dict(rows=rows,rev=rev,warn=warn,undo=(BACK/rev).exists(),profiles=prefs["profiles"],
                channel=feed.get("source",""),running=running,environment=preflight(),interrupted=interrupted,
                checks=checks,orphans=orphans)

def change(raw,k,op,target=None):
    data=read(raw)
    servers=data["mcp_servers"]
    text=raw.decode("utf8")
    nl="\r\n" if "\r\n" in text else "\n"
    pkg=PACK.get(k) or lib.prefs(BASE)["imports"].get(k,{}).get("pkg")
    if op=="deploy":
        if k in servers or k not in deploy.PLANS:raise ValueError
        cfg=deploy.config(k)
        servers[k]=cfg
        text+=nl+f'[mcp_servers.{k}]'+nl
        for field,val in cfg.items():
            if field=="env":text+='[mcp_servers.platformio.env]'+nl+'PLATFORMIO_MCP_POLICY = "build_only"'+nl
            else:text+=field+' = '+json.dumps(val,ensure_ascii=False)+nl
    elif op=="remove" and deploy.owned(k,servers[k]):
        start=text.index("[mcp_servers."+k+"]")
        end=re.search(r"(?m)^\[(?!mcp_servers\."+re.escape(k)+r"\.env\])",text[start+1:])
        block=text[start:start+1+end.start() if end else None]
        if any(line.lstrip().startswith("#") for line in block.splitlines()):raise ValueError
        text=text.replace(block,"",1)
        del servers[k]
    elif op in ("remove","update"):
        if not lib.managed(servers[k],pkg) or (op=="update" and not target):
            raise ValueError
        out=lib.edit(raw,k,servers,target)
        if read(out)!=data: raise ValueError
        return out
    elif op=="add":
        if not pkg or k in servers or not shutil.which("npx"):
            raise ValueError
        servers[k]={"command":"npx","args":["-y",pkg]}
        text+=nl+f'[mcp_servers.{k}]'+nl+'command = "npx"'+nl+'args = '+json.dumps(servers[k]["args"])+nl
    else:
        if k in ("sidebar-probe","mcp-center","node_repl") or not re.fullmatch(r"[\w-]+",k) or op not in ("on","off"):
            raise ValueError
        flag=op=="on"
        servers[k]["enabled"]=flag
        m=re.search(r'(?m)^\[mcp_servers\.'+re.escape(k)+r'\][^\n]*\n',text)
        if not m:
            raise ValueError
        tail=text[m.end():]
        stop=re.search(r'(?m)^[ \t]*\[',tail)
        n=stop.start() if stop else len(tail)
        line='enabled = '+str(flag).lower()
        section,count=re.subn(r'(?m)^[ \t]*enabled[ \t]*=[ \t]*(?:true|false)',line,tail[:n])
        text=text[:m.end()]+(section if count else line+nl+section)+tail[n:]
    out=text.encode()
    if read(out)!=data:
        raise ValueError
    return out

def save(raw,out):
    import msvcrt
    BACK.mkdir(exist_ok=True)
    with (BACK/"lock").open("a+b") as lock:
        msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        if CFG.is_symlink() or CFG.read_bytes()!=raw:
            raise ValueError
        read(out)
        with tempfile.NamedTemporaryFile(dir=CFG.parent,delete=False) as f:
            f.write(out)
        try:
            (BACK/digest(out)).write_bytes(raw)
            if CFG.read_bytes()!=raw:
                raise ValueError
            os.replace(f.name,CFG)
        finally:
            Path(f.name).unlink(missing_ok=True)

def tool_stats(tools):
    # Only transport counts to the UI, never the schemas or descriptions.
    payload=json.dumps(tools,ensure_ascii=False,separators=(",",":")).encode("utf8")
    return {"tools":len(tools),"tokens":(len(payload)+3)//4 if tools else 0}

async def check(v):
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client
    env={k:os.environ[k] for k in v.get("env_vars",[]) if k in os.environ}
    env.update(v.get("env",{}))
    params=StdioServerParameters(command=v["command"],args=v.get("args",[]),env=env,cwd=v.get("cwd"))
    started=time.monotonic()
    with open(os.devnull,"w") as sink:
        async with asyncio.timeout(18), stdio_client(params,errlog=sink) as (r,w):
            async with ClientSession(r,w) as session:
                await session.initialize()
                page=await session.list_tools()
                tools=[t.model_dump(mode="json",by_alias=True,exclude_none=True) for t in page.tools]
                stats=tool_stats(tools)
                stats["partial"]=bool(getattr(page,"nextCursor",None) or getattr(page,"next_cursor",None))
                stats["ms"]=max(1,int((time.monotonic()-started)*1000))
                return stats

def action(a):
    op=a.get("op","list")
    if op=="list":
        return snapshot()
    k=a.get("key","")
    if op=="upgrade" and k in ("state","check","enable","disable","install","tick"):
        return control(k)
    if op=="status" and k in deploy.PLANS:return deploy.status(k)
    raw=CFG.read_bytes()
    if digest(raw)!=a.get("rev"):
        raise ValueError
    p=lib.prefs(BASE)
    entries={**CATALOG,**p["imports"]}
    servers=read(raw)["mcp_servers"]
    if op=="switch":
        if not isinstance(k,str) or len(k)>16384:raise ValueError
        changes=json.loads(k)
        if not isinstance(changes,dict) or not changes:raise ValueError
        out=raw
        for ident,flag in changes.items():
            if (ident not in servers or ident not in DATA or type(flag) is not bool
                or ident in ("node_repl","codex_app","cua_repl","sidebar-probe","mcp-center")
                or servers[ident].get("enabled",True)==flag):
                raise ValueError
            out=change(out,ident,"on" if flag else "off")
        save(raw,out)
        return snapshot()
    if op in ("channel","sync"):
        src=p.get("feed",{}).get("source","") if op=="sync" else k
        old=p.get("feed",{})
        feed=community.sync(BASE,src) if src else {}
        p=lib.prefs(BASE)
        if p.get("feed",{})!=old:raise ValueError
        if old!=feed:
            p["feed"]=feed
            lib.store(BASE,p)
        return snapshot()
    if op=="deploy":
        if k not in deploy.PLANS or k in servers or k in extras():raise ValueError
        out=change(raw,k,op)
        if deploy.PLANS[k][0]=="http":
            save(raw,out)
            return snapshot()
        return deploy.start(k,CATALOG[k]["repo"],lambda:save(raw,out))
    if op=="favorite":
        if k not in entries and k not in servers and not re.fullmatch("community-[a-f0-9]{16}",k) and k not in extras(): raise ValueError
        fav=set(p["stars"])
        p["stars"]=sorted(fav^{k})
        lib.store(BASE,p)
        return snapshot()
    if op in ("profile","apply"):
        if not re.fullmatch(r'[\w .-]{1,48}',k): raise ValueError
        flags={i:v.get("enabled",True) for i,v in servers.items()
               if i not in ("node_repl","sidebar-probe","mcp-center") and re.fullmatch(r"[\w-]+",i)}
        if op=="profile":
            if k in p["profiles"]: raise ValueError
            p["profiles"][k]=flags
            lib.store(BASE,p)
            return snapshot()
        out=raw
        for i,flag in p["profiles"][k].items():
            if i in flags and flags[i]!=flag:
                out=change(out,i,"on" if flag else "off")
        if out!=raw: save(raw,out)
        return snapshot()
    if op in ("lookup","import"):
        item=lib.lookup(k)
        if op=="lookup": return {"preview":item}
        if item["pkg"]!=a.get("target"): raise ValueError
        ident="gh-"+digest(item["repo"].lower().encode())[:12]
        if ident in servers or ident in entries: raise ValueError
        p["imports"][ident]=item
        lib.store(BASE,p)
        return snapshot()
    if op in ("latest","update"):
        pkg=PACK.get(k) or entries[k]["pkg"]
        if not lib.managed(servers[k],pkg): raise ValueError
        target=lib.release(pkg.rsplit("@",1)[0],entries[k]["repo"])
        if op=="latest":return {"latest":target}
        if target!=a.get("target"):raise ValueError
        out=change(raw,k,"update",target)
        if out!=raw:save(raw,out)
        return snapshot()
    if op=="clean":
        deploy.clean_orphans(set(servers)|set(extras()),BASE)
        return snapshot()
    if op=="test":
        v=read(raw)["mcp_servers"][k]
        if k not in entries or k=="node_repl" or not v.get("enabled",True):
            raise ValueError
        if not shutil.which(v["command"]):
            return {"result":"找不到启动程序，请检查安装路径和 PATH"}
        try:
            stats=asyncio.run(check(v))
            checks=dict(p.get("checks",{}))
            checks[k]={**stats,"fp":fingerprint(v),"ts":int(time.time())}
            p["checks"]=checks
            lib.store(BASE,p)
            prefix="首批" if stats["partial"] else ""
            return {"result":f"握手成功 · {prefix}{stats['tools']} 个工具 · 声明约 {stats['tokens']} tokens · {stats['ms']} ms","stats":stats}
        except TimeoutError:
            return {"result":"18 秒握手超时，请检查依赖下载及启动状态"}
        except Exception as exc:
            return {"result":f"握手失败（{type(exc).__name__}），请检查依赖及启动参数"}
    if op=="undo":
        out=(BACK/digest(raw)).read_bytes()
    else:
        out=change(raw,k,op)
    save(raw,out)
    return snapshot()
