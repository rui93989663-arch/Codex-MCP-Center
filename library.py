"""Local preferences and explicit public repository lookups. Never execute a repo."""
import json,os,re,tempfile,urllib.request,urllib.parse
from pathlib import Path

REPO=r'[A-Za-z0-9][\w-]{0,38}/[A-Za-z0-9_][\w.-]{0,99}'
NPM=r'(?:@[a-z0-9][a-z0-9._-]*/)?[a-z0-9][a-z0-9._-]*'
VER=r'\d+\.\d+\.\d+'

def prefs(base):
    f=base/"library.json"
    return json.loads(f.read_text("utf8")) if f.exists() else {"stars":[],"profiles":{},"imports":{}}

def store(base,p):
    with tempfile.NamedTemporaryFile(dir=base,delete=False) as f:
        f.write(json.dumps(p,ensure_ascii=False).encode())
    os.replace(f.name,base/"library.json")

class Direct(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args):
        raise ValueError("redirect")

def fetch(url):
    with urllib.request.build_opener(Direct()).open(url,timeout=6) as response:
        return json.loads(response.read(1000000))

def release(name,repo):
    if not re.fullmatch(NPM,name): raise ValueError
    doc=fetch("https://registry.npmjs.org/"+urllib.parse.quote(name,safe="@")+"/latest")
    source=doc.get("repository",{})
    url=source.get("url","") if isinstance(source,dict) else source
    if not re.fullmatch(r'(?:git\+)?https://github\.com/'+re.escape(repo)+r'(?:\.git)?/?',url,re.I):
        raise ValueError
    bins=doc.get("bin",{})
    if not bins or (isinstance(bins,dict) and len(bins)>1 and name.split('/')[-1] not in bins):
        raise ValueError
    if doc["name"]!=name or doc.get("deprecated") or not re.fullmatch(VER,doc["version"]):
        raise ValueError
    return name+"@"+doc["version"]

def lookup(value):
    repo=value.strip().removeprefix("https://github.com/").rstrip("/").removesuffix(".git")
    if not re.fullmatch(REPO,repo,re.ASCII): raise ValueError
    doc=fetch("https://raw.githubusercontent.com/"+repo+"/HEAD/package.json")
    if "mcp" not in (doc["name"]+" "+str(doc.get("description",""))+" "+str(doc.get("dependencies",{}))).lower():
        raise ValueError
    pkg=release(doc["name"],repo)
    return {"title":repo.split("/")[-1],"cat":"自定义","repo":repo,"desc":"来自 GitHub 的 npm 服务",
            "stars":0,"pkg":pkg,"icon":"code","guide":"仅核对了 npm 来源与可执行入口。请自行审查代码、权限及所需参数，未验证兼容性。"}

def managed(v,pkg):
    args=v.get("args",[])
    if not pkg or v.get("command")!="npx" or len(args)!=2 or args[0]!="-y":return False
    return bool(re.fullmatch(re.escape(pkg.rsplit("@",1)[0])+"@"+VER,args[1]))

def edit(raw,key,servers,replacement=None):
    # Only manage simple, uncustomized npx entries. Caller verifies the full TOML.
    v=servers[key]
    if set(v)-{"args","command","enabled"}: raise ValueError
    bom=raw.startswith(b"\xef\xbb\xbf")
    text=raw.decode("utf-8-sig")
    m=re.search(r'(?ms)^\[mcp_servers\.'+re.escape(key)+r'\][ \t]*\r?\n.*?(?=^[ \t]*\[|\Z)',text)
    if not m:raise ValueError
    if replacement:
        block=m[0].replace(v["args"][1],replacement,1)
        v["args"][1]=replacement
    else:
        block="".join(x for x in m[0].splitlines(True) if x.lstrip().startswith("#") or not x.strip())
        del servers[key]
    out=(text[:m.start()]+block+text[m.end():]).encode("utf8")
    return b"\xef\xbb\xbf"+out if bom else out
