import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from center import SCENES,CODE,TITLE,URI,VERSION,snapshot,action
resource={"uri":URI,"name":TITLE,"mimeType":"text/html;profile=mcp-app"}
tools=[]
for op in ["open","list","test","on","off","add","undo","favorite","profile","apply","switch","lookup","import","latest","update","remove","deploy","status","channel","sync","upgrade","clean","report"]:
    ui={"visibility":["app"],"resourceUri":URI}
    meta={"ui":ui}
    if op=="open":
        meta["openai/ui"]={"entrypoints":[{"type":"global"}]}
    write=op not in ("open","list","test","latest","lookup","status","report")
    schema={"type":"object","properties":{},"additionalProperties":False}
    if op=="report":
        schema["properties"]["save"]={"type":"string"}
    elif op not in ("open","list","clean"):
        keys=["rev"] if op=="undo" else ["key","rev"]
        if op in ("import","update"):keys.append("target")
        schema.update(properties={k:{"type":"string"} for k in keys}, required=keys)
    elif op=="clean":
        schema.update(properties={"rev":{"type":"string"}}, required=["rev"])
    tools.append({"name":"center_"+op,"title":TITLE+" v"+VERSION if op=="open" else TITLE+" · "+op,
        "description":{"add":"注册精选 npm 服务，启动时会下载并执行软件","test":"启动已配置服务检查 MCP 握手",
        "on":"启用服务","off":"停用服务","undo":"还原最近一次配置","profile":"保存当前组合","apply":"切换全局组合",
        "switch":"批量切换已安装服务的用户级启停状态","favorite":"切换收藏","lookup":"查询 GitHub 和 npm","import":"导入目录","remove":"移除服务配置",
        "deploy":"下载、构建并注册固定来源的第三方服务或注册远程 URL","channel":"订阅或取消公共目录","sync":"同步公共目录元数据",
        "latest":"检查 npm 版本","update":"更新 npm 固定版本","upgrade":"检查或安装管理中心稳定版，设置自动更新",
        "report":"生成本地体检与变更报告（不含密钥）","clean":"清理已卸载服务的孤立运行目录"} .get(op,"查看本地 MCP 服务"),
        "inputSchema":schema,"annotations":{"readOnlyHint":not write and op!="test",
        "destructiveHint":write,"openWorldHint":op in ("upgrade","test","add","on","lookup","import","latest","update","deploy","sync","channel")},"_meta":meta})

def reply(m,p):
    if m=="initialize":
        return {"protocolVersion":p.get("protocolVersion","2025-06-18"),
            "capabilities":{"tools":{},"resources":{}},
            "serverInfo":{"name":"sidebar-probe","title":TITLE,"version":VERSION}}
    if m=="ping": return {}
    if m=="tools/list": return {"tools":tools}
    if m=="resources/list": return {"resources":[resource]}
    if m=="resources/templates/list": return {"resourceTemplates":[]}
    if m=="resources/read" and p["uri"]==URI:
        html=(CODE/"index.html").read_text("utf8")
        html=html.replace("__VERSION__",VERSION).replace("__SCENES__",json.dumps(SCENES).replace("<",r"\u003c")).replace("__STATE__",json.dumps(snapshot()).replace("<",r"\u003c"))
        return {"contents":[{**resource,"text":html}]}
    if m=="tools/call" and p["name"] in [t["name"] for t in tools]:
        op=p["name"][7:]
        try:
            result=action({**(p.get("arguments") or {}),"op":"list" if op=="open" else op})
            return {"structuredContent":result,"content":[{"type":"text","text":json.dumps(result,ensure_ascii=False)}]}
        except Exception:
            return {"isError":True,"content":[{"type":"text","text":"操作失败，请刷新后检查配置、权限或依赖。"}]}
    raise ValueError

for line in sys.stdin.buffer:
    req=json.loads(line)
    if "id" not in req: continue
    res={"jsonrpc":"2.0","id":req["id"]}
    try: res["result"]=reply(req["method"],req.get("params") or {})
    except Exception: res["error"]={"code":-32603,"message":"MCP center request failed"}
    print(json.dumps(res),flush=True)
