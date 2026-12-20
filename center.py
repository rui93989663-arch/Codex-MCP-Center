import threading
import asyncio, copy, hashlib, json, os, re, shutil, subprocess, tempfile, time, tomllib
import library as lib
import deploy,community,handshake,updater,doctor,clients
from contextlib import contextmanager
from pathlib import Path

from updater import CODE, ROOT as BASE, VERSION, control
HARNESS = "codex"
CFG = BASE.parents[1] / "config.toml"
AG_CFG = Path(os.environ.get("ANTIGRAVITY_CONFIG") or (Path.home() / ".gemini" / "config" / "mcp_config.json")).resolve()
AG_PLUGINS = Path(os.environ.get("ANTIGRAVITY_PLUGINS") or (Path.home() / ".gemini" / "config" / "plugins")).resolve()
BACK = BASE / "backups"
EXCLUDED_IDS = ("sidebar-probe", "mcp-center", "codex-mcp-center_center")
TITLE = "MCP 管理中心"
# A new resource identity prevents old sidebar documents surviving an upgrade.
SCENES=json.loads((CODE/"scenes.json").read_text("utf8"))
BUILD = hashlib.sha256(b"".join((CODE/f).read_bytes() if (CODE/f).is_file() else b"" for f in
    ("handshake.py","doctor.py","clients.py","scenes.json","index.html","catalog.json","market.json","library.py","center.py","server.py","recipes.json","deploy.py","community.py"))).hexdigest()[:12]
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

def active_cfg():
    return AG_CFG if HARNESS == "antigravity" else CFG

def snap_ext():
    return "json" if HARNESS == "antigravity" else "toml"

def read_cfg_bytes():
    path = active_cfg()
    if HARNESS == "antigravity" and (not path.is_file() or path.stat().st_size == 0):
        return b'{"mcpServers":{}}\n'
    return path.read_bytes()

def read(raw):
    if HARNESS == "antigravity":
        text = raw.decode("utf-8-sig").strip()
        doc = json.loads(text) if text else {}
        src = doc.get("mcpServers", {}) if isinstance(doc, dict) else {}
        out = {}
        if isinstance(src, dict):
            for k, v in src.items():
                if not isinstance(k, str) or not isinstance(v, dict):
                    continue
                norm = {}
                url = v.get("url") or v.get("serverUrl")
                if isinstance(url, str) and url.strip():
                    norm["url"] = url.strip()
                if isinstance(v.get("command"), str) and v["command"].strip():
                    norm["command"] = v["command"].strip()
                if isinstance(v.get("args"), list):
                    norm["args"] = [str(x) for x in v["args"]]
                if isinstance(v.get("cwd"), str) and v["cwd"].strip():
                    norm["cwd"] = v["cwd"].strip()
                if isinstance(v.get("env"), dict):
                    norm["env"] = {str(ek): str(ev) for ek, ev in v["env"].items()}
                if isinstance(v.get("env_vars"), list):
                    norm["env_vars"] = [str(x) for x in v["env_vars"]]
                norm["enabled"] = not bool(v.get("disabled", False))
                out[k] = norm
        return {"mcp_servers": out}
    return tomllib.loads(raw.decode("utf-8-sig"))

def _ag_extras():
    found = {}
    if not AG_PLUGINS.is_dir():
        return found
    for mc in sorted(AG_PLUGINS.glob("*/mcp_config.json")):
        plug = mc.parent.name
        if plug == "codex-mcp-center":
            continue
        try:
            doc = json.loads(mc.read_text("utf-8-sig"))
            for sid, scfg in (doc.get("mcpServers") or {}).items():
                if isinstance(sid, str) and isinstance(scfg, dict):
                    found[f"{plug}_{sid}"] = not bool(scfg.get("disabled", False))
        except Exception:
            continue
    return found

def _refresh_ag_mcp(server_name=""):
    addr = os.environ.get("ANTIGRAVITY_LS_ADDRESS")
    if not addr:
        return
    try:
        import urllib.request
        payload = json.dumps({"serverName": server_name} if server_name else {}).encode("utf8")
        headers = {"Content-Type": "application/json"}
        token = os.environ.get("ANTIGRAVITY_CSRF_TOKEN")
        if token:
            headers["x-codeium-csrf-token"] = token
        req = urllib.request.Request(
            f"http://{addr}/exa.language_server_pb.LanguageServerService/RefreshMcpServers",
            data=payload, headers=headers, method="POST",
        )
        with urllib.request.urlopen(req, timeout=1.5):
            pass
    except Exception:
        pass

def cli_path():
    # WindowsApps permits opening a known package path but not listing the root.
    if os.name=="nt":
        node = read(CFG.read_bytes()).get("mcp_servers",{}).get("node_repl",{}).get("command","")
        root = Path("C:/Program Files/WindowsApps")
        for parent in Path(node).parents:
            if parent.parent == root and parent.match("OpenAI.Codex_*__2p2nqsd0c76g0"):
                exe = parent / "app/resources/codex.exe"
                if exe.is_file():
                    return exe
    exe = shutil.which("codex.exe" if os.name=="nt" else "codex")
    if not exe:
        raise FileNotFoundError
    return Path(exe)

def extras():
    if HARNESS == "antigravity":
        return _ag_extras()
    kwargs={"creationflags":0x08000000} if os.name=="nt" else {}
    result = subprocess.run([cli_path(),"mcp","list","--json"], cwd=BASE, capture_output=True,
                            stdin=subprocess.DEVNULL, timeout=12, check=True, **kwargs)
    return {x["name"]:x["enabled"] for x in json.loads(result.stdout)}

def preflight():
    # Inspect the same command names as deploy.install; never run a candidate.
    from importlib.util import find_spec
    return {"Python": True, "venv":find_spec("venv") is not None,
            "ensurepip":find_spec("ensurepip") is not None,
            **{label:bool(deploy.which_tool(name)) for label,name in
               [("Git","git"),("Node.js","node"),("npm","npm"),("npx","npx")]}}

JOURNAL_MUTEX=threading.Lock()
JOURNAL_MAX_ENTRIES=500
JOURNAL_MAX_BYTES=256*1024
BACKUP_MAX_FILES=20
COUNTS=("tools","tokens","measured","unmeasured")

def conflict_warnings(rows):
    active={r["id"] for r in rows if r["installed"] and r["active"]}
    return [dict(group=g,ids=hits) for g,ids in SCENES["conflicts"].items()
            if len(hits:=[i for i in ids if i in active])>1]

def budget_for(rows,checks):
    ids=[r["id"] for r in rows if r["installed"] and r["active"] and r["editable"] and r["test"]]
    samples=[checks[k] for k in ids if k in checks]
    return dict(tokens=sum(s["tokens"] for s in samples),tools=sum(s["tools"] for s in samples),
                measured=len(samples),unmeasured=len(ids)-len(samples),partial=any(s["partial"] for s in samples))

def audit_id(k):
    # Avoid embedding arbitrary TOML keys or Markdown in an export.
    return k if re.fullmatch(r"[\w.-]+",k) else "custom-"+digest(k.encode())[:12]

def shape(raw):
    imports=lib.prefs(BASE)["imports"]
    result={}
    for k,v in read(raw).get("mcp_servers",{}).items():
        pkg=PACK.get(k) or imports.get(k,{}).get("pkg")
        managed=lib.managed(v,pkg) and not set(v)-{"command","args","enabled"}
        result[audit_id(k)]=dict(enabled=bool(v.get("enabled",True)),
                                transport="HTTP" if "url" in v else "本地",managed=managed)
    return result

def differences(before,after):
    changes=[]
    for k in sorted(before.keys()|after.keys()):
        old,new=before.get(k,{}),after.get(k,{})
        for field in ("enabled","transport","managed") if old and new else ("enabled",):
            if old.get(field)!=new.get(field):
                changes.append({"id":k,"field":field,"from":old.get(field),"to":new.get(field)})
    return changes

@contextmanager
def journal_lock():
    lock=None
    try:
        lock=(BASE/"journal.lock").open("a+b")
        updater.lock_file(lock,wait=True)
    except OSError:
        if lock:lock.close()
        lock=None
    try:
        yield lock
    finally:
        if lock:lock.close()

def valid_event(e):
    # Do not copy arbitrary values from damaged records to the report or next rotation.
    def ident(k):
        return isinstance(k,str) and audit_id(k)==k
    def counts(d,fields):
        return set(d)==set(fields) and all(type(d[k]) is int and d[k]>=0 for k in fields)
    def value(field,v):
        if field=="transport":return v in ("本地","HTTP")
        return field in ("enabled","managed") and type(v) is bool
    common={"ts","version","config_rev","source","op"}
    if not isinstance(e,dict) or type(e["ts"]) is not int or not 0<=e["ts"]<32_535_215_999:return False
    if not re.fullmatch("[0-9a-f]{64}",e["config_rev"]):return False
    updater.number(e["version"])
    if e["source"]!=("external" if e["op"]=="external" else "center"):return False
    if e["op"]=="check":
        return (set(e)==common|{"perService","total"} and counts(e["total"],COUNTS)
                and all(ident(k) and counts(v,("tools","tokens","ms")) for k,v in e["perService"].items()))
    if e["op"] not in ("baseline","external","on","off","add","remove","update","deploy","switch","apply","undo","restore","migrate","env"):
        return False
    if set(e)!=common|{"keys","changes","shape"} or not isinstance(e["changes"],list):return False
    if not isinstance(e["keys"],list) or not all(map(ident,e["keys"])):return False
    for k,v in e["shape"].items():
        if not ident(k) or set(v)!={"enabled","managed","transport"}:return False
        if not all(value(name,x) for name,x in v.items()):return False
    for d in e["changes"]:
        if set(d)!={"id","field","from","to"} or not ident(d["id"]):return False
        if d["field"] not in ("enabled","managed","transport"):return False
        if any(d[n] is not None and not value(d["field"],d[n]) for n in ("from","to")):return False
    return True

def entries(path):
    if not path.exists():return
    with path.open("rb") as stream:
        for line in stream:
            try:
                e=json.loads(line)
                if valid_event(e):yield e
            except (KeyError,TypeError,ValueError,AttributeError,RecursionError):
                continue

def rotate(path,events):
    lines=[(json.dumps(e,ensure_ascii=False,separators=(",",":"))+"\n").encode()
           for e in events[-JOURNAL_MAX_ENTRIES:]]
    size=sum(map(len,lines))
    while lines and size>JOURNAL_MAX_BYTES:
        size-=len(lines.pop(0))
    with tempfile.NamedTemporaryFile(dir=BASE,delete=False) as tmp:
        tmp.writelines(lines)
    try:
        os.replace(tmp.name,path)
    finally:
        Path(tmp.name).unlink(missing_ok=True)

def journal(raw,op=None,out=None,key="",sample=None):
    # Caller holds journal.lock across config replacement and audit commit.
    try:
        path=BASE/"journal.jsonl"
        events=list(entries(path))
        start=len(events)
        def append(name,config,**fields):
            events.append(dict(ts=int(time.time()),op=name,version=VERSION,config_rev=digest(config),
                               source="external" if name=="external" else "center",**fields))
        if not events or events[-1]["config_rev"]!=digest(raw):
            current=shape(raw)
            previous=next((e["shape"] for e in reversed(events) if "shape" in e),current)
            changes=differences(previous,current)
            append("external" if events else "baseline",raw,shape=current,changes=changes,
                   keys=sorted({d["id"] for d in changes}))
        if out is not None:
            current=shape(out)
            changes=differences(shape(raw),current)
            keys=sorted({d["id"] for d in changes})
            if op in ("update","env"):keys=[audit_id(key)]
            append(op,out,shape=current,changes=changes,keys=keys)
        if sample:
            checks,budget=sample
            append("check",raw,perService={audit_id(k):{n:v[n] for n in ("tools","tokens","ms")}
                                           for k,v in checks.items()},
                   total={k:budget[k] for k in COUNTS})
        if len(events)>start:rotate(path,events)
        history=[{**{k:e[k] for k in ("ts","op","source","keys","changes","config_rev")},
                  "restorable":(BACK/"snaps"/(e["config_rev"]+"."+snap_ext())).is_file()}
                 for e in events if e["op"] not in ("check","baseline")]
        trend=[dict(ts=e["ts"],**{k:e["total"][k] for k in COUNTS}) for e in events if e["op"]=="check"]
        return history[-10:],trend[-10:]
    except (OSError,ValueError,TypeError,KeyError,AttributeError,RecursionError):
        # Audit failures cannot invalidate a committed write or prevent inspection.
        return [],[]

def snapshot(record_check=False):

    prefs=lib.prefs(BASE)
    catalog={**CATALOG,**prefs["imports"]}
    feed=prefs.get("feed",{})
    known={item["repo"].lower() for item in catalog.values()}
    for item in feed.get("items",[]):
        if item["repo"].lower() not in known:
            catalog["community-"+digest(item["repo"].encode())[:16]]={**item,"community":True,"guide":"仅为社区推荐。请检查上游源码与安装说明；订阅不会自动执行代码。"}
    raw = read_cfg_bytes()
    servers = read(raw).get("mcp_servers",{})
    try:
        other = {} if record_check else extras()
        warn = ""
    except Exception as exc:
        reason = {FileNotFoundError:"找不到 Codex CLI", PermissionError:"无执行权限",
                  subprocess.TimeoutExpired:"查询超时", json.JSONDecodeError:"返回格式异常"}.get(type(exc),type(exc).__name__)
        other, warn = {}, f"插件列表加载失败（{reason}），当前仅显示用户配置和精选目录。请刷新重试。"
    rows = []
    for k in dict.fromkeys([*DATA,*servers,*other,*catalog]):
        if k in EXCLUDED_IDS or not (k in servers or k in other or k in catalog):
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
             editable=local, test=local and "url" not in v and bool(v.get("command")),
             missing_env=missing_env,
             package=pkg, transport="HTTP" if "url" in v else "本地" if k in servers else ""))
    rev=digest(raw)
    saved_checks=prefs.get("checks",{})
    checks={}
    for k,item in saved_checks.items():
        if (k in servers and isinstance(item,dict) and item.get("fp")==fingerprint(servers[k])
            and all(type(item.get(n)) is int and item[n]>=0 for n in ("tools","tokens","ms","ts"))
            and type(item.get("partial")) is bool):
            entry={key:val for key,val in item.items() if key in ("tools","tokens","ms","partial","ts")}
            for opt in ("max_tool_tokens","top3_pct"):
                if type(item.get(opt)) is int and item[opt]>=0:
                    entry[opt]=item[opt]
            checks[k]=entry
    budget=budget_for(rows,checks)
    history,trend=[],[]
    with JOURNAL_MUTEX, journal_lock() as lock:
        if lock and read_cfg_bytes()==raw:
            history,trend=journal(raw,sample=(checks,budget) if record_check else None)
    if record_check:
        return dict(budget=budget,trend=trend)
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
    budget_limit=prefs.get("budget_limit",0)
    if type(budget_limit) is not int or budget_limit<0:budget_limit=0
    return dict(harness=HARNESS,available_harnesses=["antigravity","codex"],budget=budget,budget_limit=budget_limit,history=history,trend=trend,rows=rows,rev=rev,warn=warn,undo=(BACK/rev).exists(),profiles=prefs["profiles"],
                channel=feed.get("source",""),running=running,environment=preflight(),interrupted=interrupted,
                checks=checks,orphans=orphans)

def _format_server_block(k,cfg,nl):
    block=nl+f'[mcp_servers.{k}]'+nl
    env=cfg.get("env")
    for field,val in cfg.items():
        if field=="env":continue
        block+=field+' = '+json.dumps(val,ensure_ascii=False)+nl
    if isinstance(env,dict) and env:
        block+=f'[mcp_servers.{k}.env]'+nl
        for ek,ev in env.items():
            block+=json.dumps(str(ek),ensure_ascii=False)+' = '+json.dumps(str(ev),ensure_ascii=False)+nl
    return block

def _change_ag(raw,k,op,target=None):
    bom=raw.startswith(b"\xef\xbb\xbf")
    text=raw.decode("utf-8-sig").strip()
    doc=json.loads(text) if text else {}
    if not isinstance(doc,dict):raise ValueError
    servers=doc.setdefault("mcpServers",{})
    if not isinstance(servers,dict):raise ValueError
    pkg=PACK.get(k) or lib.prefs(BASE)["imports"].get(k,{}).get("pkg")
    if op=="env":
        if not isinstance(target,tuple) or len(target)!=2:raise ValueError
        var_name,var_val=target
        if k in EXCLUDED_IDS or k=="node_repl" or k not in servers:raise ValueError
        if not isinstance(var_name,str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,127}",var_name) or not isinstance(var_val,str):
            raise ValueError
        servers[k].setdefault("env",{})[var_name]=var_val
    elif op=="migrate":
        if k in servers or not isinstance(target,dict) or not re.fullmatch(r"[\w-]+",k):raise ValueError
        servers[k]=dict(target)
    elif op=="deploy":
        if k in servers or k not in deploy.PLANS:raise ValueError
        cfg=deploy.config(k)
        ag_entry={}
        if "url" in cfg:ag_entry["serverUrl"]=cfg["url"]
        else:
            for field in ("command","args","cwd","env"):
                if field in cfg:ag_entry[field]=cfg[field]
        servers[k]=ag_entry
    elif op=="remove":
        if k not in servers:raise ValueError
        del servers[k]
    elif op=="update":
        if not pkg or not target or k not in servers:raise ValueError
        args=servers[k].get("args",[])
        if len(args)!=2 or args[0]!="-y":raise ValueError
        servers[k]["args"]=["-y",target]
    elif op=="add":
        if not pkg or k in servers or not deploy.which_tool("npx"):raise ValueError
        servers[k]={"command":"npx","args":["-y",pkg]}
    else:
        if k in EXCLUDED_IDS or k=="node_repl" or not re.fullmatch(r"[\w-]+",k) or op not in ("on","off"):
            raise ValueError
        if k not in servers:raise ValueError
        if op=="on":servers[k].pop("disabled",None)
        else:servers[k]["disabled"]=True
    out=(json.dumps(doc,ensure_ascii=False,indent=2)+"\n").encode("utf8")
    return b"\xef\xbb\xbf"+out if bom else out

def change(raw,k,op,target=None):
    if HARNESS=="antigravity":
        return _change_ag(raw,k,op,target)
    data=read(raw)
    servers=data["mcp_servers"]
    bom=raw.startswith(b"\xef\xbb\xbf")
    text=raw.decode("utf-8-sig")
    nl="\r\n" if "\r\n" in text else "\n"
    pkg=PACK.get(k) or lib.prefs(BASE)["imports"].get(k,{}).get("pkg")
    if op=="env":
        if not isinstance(target,tuple) or len(target)!=2:raise ValueError
        var_name,var_val=target
        if k in EXCLUDED_IDS or k=="node_repl" or k not in servers:raise ValueError
        if not isinstance(var_name,str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,127}",var_name) or not isinstance(var_val,str):
            raise ValueError
        servers[k].setdefault("env",{})[var_name]=var_val
        env_hdr=re.search(r'(?m)^\[mcp_servers\.'+re.escape(k)+r'\.env\][ \t]*(?:#[^\r\n]*)?\r?\n',text)
        line=var_name+' = '+json.dumps(var_val,ensure_ascii=False)
        if env_hdr:
            tail=text[env_hdr.end():]
            stop=re.search(r'(?m)^[ \t]*\[',tail)
            n=stop.start() if stop else len(tail)
            section,count=re.subn(r'(?m)^[ \t]*'+re.escape(var_name)+r'[ \t]*=[^\r\n]*',lambda _:line,tail[:n])
            text=text[:env_hdr.end()]+(section if count else line+nl+section)+tail[n:]
        else:
            m=re.search(r'(?m)^\[mcp_servers\.'+re.escape(k)+r'\][^\n]*\n',text)
            if not m:raise ValueError
            tail=text[m.end():]
            stop=re.search(r'(?m)^[ \t]*\[',tail)
            ins=m.end()+(stop.start() if stop else len(tail))
            prefix=nl if ins>0 and not text[:ins].endswith(("\n","\r")) else ""
            text=text[:ins]+prefix+f'[mcp_servers.{k}.env]'+nl+line+nl+text[ins:]
    elif op=="migrate":
        if k in servers or not isinstance(target,dict) or not re.fullmatch(r"[\w-]+",k):raise ValueError
        servers[k]=target
        text+=_format_server_block(k,target,nl)
    elif op=="deploy":
        if k in servers or k not in deploy.PLANS:raise ValueError
        cfg=deploy.config(k)
        servers[k]=cfg
        text+=_format_server_block(k,cfg,nl)
    elif op=="remove" and deploy.owned(k,servers[k]):
        m=re.search(r'(?m)^\[mcp_servers\.'+re.escape(k)+r'\][ \t]*(?:#[^\r\n]*)?\r?$',text)
        if not m:raise ValueError
        start=m.start()
        end=re.search(r"(?m)^\[(?!mcp_servers\."+re.escape(k)+r"\.env\])",text[m.end():])
        stop=m.end()+end.start() if end else None
        block=text[start:stop]
        if any(line.lstrip().startswith("#") for line in block.splitlines()):raise ValueError
        text=text[:start]+(text[stop:] if stop is not None else "")
        del servers[k]
    elif op in ("remove","update"):
        if not lib.managed(servers[k],pkg) or (op=="update" and not target):
            raise ValueError
        out=lib.edit(raw,k,servers,target)
        if read(out)!=data: raise ValueError
        return out
    elif op=="add":
        if not pkg or k in servers or not deploy.which_tool("npx"):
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
    out=text.encode("utf8")
    if bom:out=b"\xef\xbb\xbf"+out
    if read(out)!=data:
        raise ValueError
    return out

def _prune_dir(folder,exclude=()):
    try:
        items=[p for p in folder.iterdir() if p.is_file() and not p.is_symlink() and p.name not in exclude]
    except OSError:
        return
    if len(items)<=BACKUP_MAX_FILES:return
    items.sort(key=lambda p:p.stat().st_mtime,reverse=True)
    for old in items[BACKUP_MAX_FILES:]:
        try:old.unlink(missing_ok=True)
        except OSError:pass

def save(raw,out,op,key=""):
    if raw==out:return
    BACK.mkdir(exist_ok=True)
    snaps=BACK/"snaps"
    snaps.mkdir(exist_ok=True)
    target_cfg=active_cfg()
    target_cfg.parent.mkdir(parents=True,exist_ok=True)
    ext=snap_ext()
    with (BACK/"lock").open("a+b") as lock:
        updater.lock_file(lock)
        if target_cfg.is_symlink() or read_cfg_bytes()!=raw:
            raise ValueError
        read(out)
        with tempfile.NamedTemporaryFile(dir=target_cfg.parent,delete=False) as f:
            f.write(out)
        try:
            raw_rev=digest(raw)
            out_rev=digest(out)
            (BACK/out_rev).write_bytes(raw)
            (snaps/(raw_rev+"."+ext)).write_bytes(raw)
            (snaps/(out_rev+"."+ext)).write_bytes(out)
            if read_cfg_bytes()!=raw:
                raise ValueError
            with JOURNAL_MUTEX, journal_lock() as audit:
                if read_cfg_bytes()!=raw:raise ValueError
                os.replace(f.name,target_cfg)
                if audit:journal(raw,op,out,key)
            _prune_dir(BACK,exclude=("lock",))
            _prune_dir(snaps)
            if HARNESS=="antigravity":
                _refresh_ag_mcp(key if isinstance(key,str) and re.fullmatch(r"[\w-]+",key) else "")
        finally:
            Path(f.name).unlink(missing_ok=True)

def tool_stats(tools):
    # Only transport counts to the UI, never the schemas or descriptions.
    if not tools:
        return {"tools":0,"tokens":0,"max_tool_tokens":0,"top3_pct":0}
    sizes=[len(json.dumps(t,ensure_ascii=False,separators=(",",":")).encode("utf8")) for t in tools]
    total_raw=sum(sizes)
    payload_len=total_raw+max(0,len(sizes)-1)+2
    max_tool_tokens=(max(sizes)+3)//4
    top3_pct=min(100,round(sum(sorted(sizes,reverse=True)[:3])*100/total_raw)) if total_raw else 0
    return {"tools":len(tools),"tokens":(payload_len+3)//4,"max_tool_tokens":max_tool_tokens,"top3_pct":top3_pct}

async def check(v):
    try:
        from mcp import ClientSession, StdioServerParameters
        from mcp.client.stdio import stdio_client
    except ImportError:
        return handshake.probe(v)
    env={k:os.environ[k] for k in v.get("env_vars",[]) if k in os.environ}
    env.update(v.get("env",{}))
    params=StdioServerParameters(command=v["command"],args=v.get("args",[]),env=env,cwd=v.get("cwd"))
    started=time.monotonic()
    with open(os.devnull,"w") as sink:
        async with asyncio.timeout(18), stdio_client(params,errlog=sink) as (r,w):
            async with ClientSession(r,w) as session:
                await session.initialize()
                tools=[]
                cursor=None
                partial=False
                for _ in range(handshake.MAX_PAGES):
                    page=await (session.list_tools(cursor=cursor) if cursor else session.list_tools())
                    batch=[t.model_dump(mode="json",by_alias=True,exclude_none=True) for t in page.tools]
                    taken=batch[:handshake.MAX_TOOLS-len(tools)]
                    tools.extend(taken)
                    next_cur=getattr(page,"nextCursor",None) or getattr(page,"next_cursor",None)
                    partial=len(taken)<len(batch) or bool(next_cur)
                    if not next_cur or len(tools)==handshake.MAX_TOOLS:
                        break
                    cursor=next_cur
                stats=dict(tool_stats(tools),via="sdk",partial=partial)
                stats["ms"]=max(1,int((time.monotonic()-started)*1000))
                return stats

def report(save):
    data=snapshot()
    b=data["budget"]
    def stamp(ts):
        return time.strftime("%Y-%m-%d %H:%M:%S",time.localtime(ts))
    lines=["# MCP 管理中心体检与变更报告",f'{stamp(time.time())} · v{VERSION} · 配置 {data["rev"][:12]}',
           "","## 预算",f'{b["measured"]} 项已测，{b["unmeasured"]} 项未测，{b["tools"]} 个工具，约 {b["tokens"]} tokens（分页只计首批）',
           "","## 服务明细","服务 | 状态 | 工具 | tokens | ms | 最近体检","---|---|---|---|---|---"]
    for r in data["rows"]:
        if not r["installed"]:continue
        item=data["checks"].get(r["id"])
        stats=(f'{item["tools"]} | {item["tokens"]} | {item["ms"]} | {stamp(item["ts"])}'
               if item else "未测 | — | — | —")
        lines.append(f'{audit_id(r["id"])} | {"启用" if r["active"] else "停用"} | {stats}')
    lines.extend(["","## 变更时间线"])
    for e in data["history"]:
        delta=", ".join(f'{d["id"]} {d["field"]} {d["from"]} → {d["to"]}' for d in e["changes"])
        lines.append(f'- {stamp(e["ts"])} {e["source"]} {e["op"]} {delta or ", ".join(e["keys"])}')
    lines.extend(["","## 体检趋势"])
    for e in data["trend"]:
        lines.append(f'- {stamp(e["ts"])} {e["tools"]} 个工具，{e["tokens"]} tokens，{e["measured"]} 项已测，{e["unmeasured"]} 项未测')
    lines.extend(["","仅在本机生成，不含密钥、环境变量值、URL 或命令参数。tokens 为粗估，非实际对话用量。"])
    result=dict(markdown="\n".join(lines)+"\n")
    if save:
        folder=BASE/"reports"
        folder.mkdir(exist_ok=True)
        if folder.resolve().parent!=BASE.resolve():raise ValueError
        path=folder/time.strftime("audit-%Y%m%d-%H%M%S.md")
        with tempfile.NamedTemporaryFile(dir=folder,delete=False) as f:
            f.write(result["markdown"].encode())
        try:
            os.replace(f.name,path)
        finally:
            Path(f.name).unlink(missing_ok=True)
        result["path"]="reports/"+path.name
    return result

def _skill_paths():
    # Some hosts resolve configured paths at startup. Keep link checks effective.
    def original(active, env, default):
        candidate=Path(os.environ.get(env) or default)
        try:
            return candidate if candidate.resolve()==active else active
        except OSError:
            return active
    return dict(
        codex_home=original(CFG.parent,"CODEX_HOME",Path.home()/".codex"),
        ag_cfg=original(AG_CFG,"ANTIGRAVITY_CONFIG",Path.home()/".gemini/config/mcp_config.json"),
        ag_plugins=original(AG_PLUGINS,"ANTIGRAVITY_PLUGINS",Path.home()/".gemini/config/plugins"),
    )

@contextmanager
def _meta_lock(base):
    base=Path(base)
    base.mkdir(parents=True,exist_ok=True)
    digest=hashlib.sha256(str(base.resolve()).encode("utf8")).hexdigest()[:16]
    lock_path=Path(tempfile.gettempdir())/f"mcp-center-meta-{digest}.lock"
    with JOURNAL_MUTEX:
        with lock_path.open("a+b") as lf:
            lf.write(b"\0")
            lf.flush()
            updater.lock_file(lf,wait=True)
            yield


def action(a):
    global HARNESS
    op=a.get("op","list")
    if op=="report":return report(a.get("save")=="1")
    if op=="harness":
        target_h=a.get("key","")
        if target_h not in ("codex","antigravity"):raise ValueError
        HARNESS=target_h
        return snapshot()
    if op=="list":
        return snapshot()
    k=a.get("key","")
    if op=="upgrade" and k in ("state","check","enable","disable","install","tick","rollback","start","progress"):
        return control(k)
    if op=="status" and k in deploy.PLANS:return deploy.status(k)
    if op=="doctor":
        if k=="ecosystem":
            snap=snapshot()
            servers=read(read_cfg_bytes()).get("mcp_servers",{})
            warnings=[]
            result=clients.ecosystem_scan(
                skill_meta=clients.load_skill_meta(BASE,warnings),
                **_skill_paths(),
                active_harness=HARNESS,
                current_budget=snap["budget"],
                current_server_ids=set(servers.keys()),
            )
            result["warnings"].extend(warnings)
            return result
        servers=read(read_cfg_bytes()).get("mcp_servers",{})
        return doctor.diagnose(k or "all",servers,probe=(a.get("target")=="probe"))
    if op=="manifest":
        snap=snapshot()
        servers=read(read_cfg_bytes()).get("mcp_servers",{})
        if k=="export":
            return {"manifest":clients.build_manifest(a.get("target","custom"),snap["rows"],servers)}
        return {"diff":clients.diff_manifest(k,snap["rows"],servers)}
    raw=read_cfg_bytes()
    if digest(raw)!=a.get("rev"):
        raise ValueError
    p=lib.prefs(BASE)
    entries={**CATALOG,**p["imports"]}
    servers=read(raw)["mcp_servers"]
    if op=="env":
        req=json.loads(k)
        if not isinstance(req,dict):raise ValueError
        sid,var_name,var_val=req.get("id"),req.get("var"),req.get("value")
        if not isinstance(sid,str) or not isinstance(var_name,str) or not isinstance(var_val,str):
            raise ValueError
        out=change(raw,sid,"env",(var_name,var_val))
        save(raw,out,"env",sid)
        return snapshot()
    if op=="migrate":
        if k=="scan":
            if HARNESS=="antigravity" and not (a.get("target") or "").strip():
                return clients.scan_codex(servers.keys(),CFG)
            return clients.scan_antigravity(servers.keys(),raw_json=a.get("target") or None)
        if k=="export":
            return {"template":clients.export_antigravity_template(servers)}
        req=json.loads(k)
        if isinstance(req,dict) and "action" in req:
            act=req.get("action")
            if act=="skill-meta":
                if set(req)!={"action","name","patch"}:raise ValueError
                with _meta_lock(BASE):
                    return clients.update_skill_meta(BASE,req["name"],req["patch"])
            if act=="skill-sync-batch":
                if set(req)-{"action","to","items","overwrite"}:raise ValueError
                return clients.sync_skill_batch(req.get("to"),req.get("items"),req.get("overwrite",False),
                    **_skill_paths())
            if act=="skill-sync":
                overwrite=req.get("overwrite",False)
                if type(overwrite) is not bool:
                    raise ValueError
                return clients.sync_skill(
                    req.get("name",""),
                    req.get("from",""),
                    req.get("to",""),
                    overwrite=overwrite,
                    **_skill_paths(),
                )
            if act=="export-external":
                src=req.get("source","")
                if src not in ("claude","dsh"):
                    raise ValueError
                return clients.export_external_template(src,servers)
            if act=="import-external":
                src=req.get("source","")
                ids=req.get("ids")
                enable_all=req.get("enable_all",False)
                if src not in ("claude","dsh","antigravity","codex") or src==HARNESS or type(enable_all) is not bool:
                    raise ValueError
                if not isinstance(ids,list) or not ids or len(ids)>clients.MAX_IMPORT_IDS or not all(isinstance(i,str) for i in ids):
                    raise ValueError
                available,skip_reasons=clients.collect_external_configs(
                    src,
                    target_harness=HARNESS,
                    codex_home=CFG.parent,
                    ag_cfg=AG_CFG,
                    ag_plugins=AG_PLUGINS,
                )
                out=raw
                imported=[]
                skipped={}
                env_keys=set()
                for ident in dict.fromkeys(ids):
                    if ident in servers:
                        skipped[ident]="already_exists"
                        continue
                    if ident not in available:
                        skipped[ident]=skip_reasons.get(ident,"not_importable")
                        continue
                    cfg_copy=dict(available[ident])
                    if enable_all:
                        cfg_copy.pop("disabled",None)
                        if cfg_copy.get("enabled") is False:
                            cfg_copy["enabled"]=True
                    for ek in cfg_copy.get("env_vars") or []:
                        env_keys.add(ek)
                    out=change(out,ident,"migrate",cfg_copy)
                    imported.append(ident)
                if out!=raw:
                    save(raw,out,"migrate",",".join(imported))
                result=snapshot()
                result["imported"]=imported
                result["skipped"]=skipped
                result["env_keys"]=sorted(env_keys)
                result["source"]=src
                return result
            raise ValueError
        ids=req.get("ids") if isinstance(req,dict) else None
        enable_all=bool(req.get("enable_all")) if isinstance(req,dict) else False
        if not isinstance(ids,list) or not ids or not all(isinstance(i,str) for i in ids):
            raise ValueError
        if HARNESS=="antigravity" and not (req.get("raw") or "").strip():
            available=clients.collect_codex_configs(CFG)
        else:
            available=clients.collect_antigravity_configs(raw_json=req.get("raw") or None)
        out=raw
        imported=[]
        for ident in ids:
            if ident in servers or ident not in available:
                continue
            cfg_copy=dict(available[ident])
            if enable_all:
                cfg_copy.pop("disabled",None)
                if cfg_copy.get("enabled") is False:
                    cfg_copy["enabled"]=True
            out=change(out,ident,"migrate",cfg_copy)
            imported.append(ident)
        if out!=raw:
            save(raw,out,"migrate",",".join(imported))
        result=snapshot()
        result["imported"]=imported
        return result
    if op=="budget":
        if not re.fullmatch(r"\d{1,6}",str(k)):raise ValueError
        limit=int(k)
        if limit>500000:raise ValueError
        p["budget_limit"]=limit
        lib.store(BASE,p)
        return snapshot()
    if op=="restore":
        if not re.fullmatch(r"[0-9a-f]{64}",k):raise ValueError
        snap_file=BACK/"snaps"/(k+"."+snap_ext())
        if not snap_file.is_file():raise ValueError
        target_bytes=snap_file.read_bytes()
        read(target_bytes)
        save(raw,target_bytes,"restore",k)
        return snapshot()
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
        save(raw,out,op,k)
        result=snapshot()
        result["conflict_warnings"]=conflict_warnings(result["rows"])
        return result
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
        if deploy.PLANS[k][0]=="http":
            out=change(raw,k,op)
            save(raw,out,op,k)
            return snapshot()
        def commit_deploy():
            fresh=read_cfg_bytes()
            if k in read(fresh).get("mcp_servers",{}):
                raise ValueError
            fresh_out=change(fresh,k,"deploy")
            save(fresh,fresh_out,"deploy",k)
        return deploy.start(k,CATALOG[k]["repo"],commit_deploy)
    if op=="favorite":
        if k not in entries and k not in servers and not re.fullmatch("community-[a-f0-9]{16}",k) and k not in extras(): raise ValueError
        fav=set(p["stars"])
        p["stars"]=sorted(fav^{k})
        lib.store(BASE,p)
        return snapshot()
    if op=="unprofile":
        if k not in p["profiles"]:raise ValueError
        del p["profiles"][k]
        lib.store(BASE,p)
        return snapshot()
    if op in ("profile","apply"):
        if not re.fullmatch(r'[\w .-]{1,48}',k): raise ValueError
        flags={i:v.get("enabled",True) for i,v in servers.items()
               if i not in ("node_repl","sidebar-probe","mcp-center") and re.fullmatch(r"[\w-]+",i)}
        if op=="profile":
            if k in p["profiles"] and a.get("target")!="overwrite": raise ValueError
            p["profiles"][k]=flags
            lib.store(BASE,p)
            return snapshot()
        out=raw
        for i,flag in p["profiles"][k].items():
            if i in flags and flags[i]!=flag:
                out=change(out,i,"on" if flag else "off")
        if out!=raw: save(raw,out,op,k)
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
        if out!=raw:save(raw,out,op,k)
        return snapshot()
    if op=="clean":
        deploy.clean_orphans(set(servers)|set(extras()),BASE)
        return snapshot()
    if op=="test":
        v=servers[k]
        if "url" in v:
            return {"result":"远程 HTTPS 服务不支持本地 stdio 握手，请在 Codex 中验证连接"}
        if not v.get("command"):
            return {"result":"缺少启动程序 command，请检查配置"}
        if k=="node_repl" or k in ("sidebar-probe","mcp-center") or not v.get("enabled",True):
            raise ValueError
        if not shutil.which(v["command"]):
            return {"result":"找不到启动程序，请检查安装路径和 PATH"}
        try:
            stats=asyncio.run(check(v))
            p=lib.prefs(BASE)
            checks=dict(p.get("checks",{}))
            rec={**{n:stats[n] for n in ("tools","tokens","ms","partial")},"fp":fingerprint(v),"ts":int(time.time())}
            for opt in ("max_tool_tokens","top3_pct"):
                if type(stats.get(opt)) is int and stats[opt]>=0:
                    rec[opt]=stats[opt]
            checks[k]=rec
            p["checks"]=checks
            lib.store(BASE,p)
            fresh=snapshot(record_check=True)
            prefix="首批" if stats["partial"] else ""
            return {"result":f"握手成功 · {prefix}{stats['tools']} 个工具 · 声明约 {stats['tokens']} tokens · {stats['ms']} ms","stats":stats,"budget":fresh["budget"],"trend":fresh["trend"]}
        except TimeoutError:
            return {"result":"18 秒握手超时，请检查依赖下载及启动状态"}
        except Exception as exc:
            return {"result":f"握手失败（{type(exc).__name__}），请检查依赖及启动参数"}
    if op=="undo":
        out=(BACK/digest(raw)).read_bytes()
    else:
        out=change(raw,k,op)
    save(raw,out,op,k)
    return snapshot()
