import json, re, runpy, sys, tempfile, unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import center as c


class Audit(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.cfg=self.root/"config.toml"
        self.log=self.root/"journal.jsonl"
        self.cfg.write_text('[mcp_servers.platformio]\ncommand="demo"\n',"utf8")
        self.enterContext(patch.multiple(c,BASE=self.root,CFG=self.cfg,BACK=self.root/"backups",extras=lambda:{}))
        self.enterContext(patch.object(c.deploy,"ROOT",self.root))
        self.enterContext(patch.object(c.shutil,"which",return_value=sys.executable))

    def act(self,op,key="",**kw):
        return c.action(dict(op=op,key=key,rev=c.digest(self.cfg.read_bytes()),**kw))

    def events(self):
        return [json.loads(line) for line in self.log.read_text("utf8").splitlines()]

    def test_scenes(self):
        workflows=c.SCENES["workflows"]
        conflicts=c.SCENES["conflicts"]
        self.assertEqual((len(workflows),len(conflicts)),(5,4))
        rules=(c.CODE/"index.html").read_text("utf8").split("const rules=[")[1].split("return rules.map")[0]
        self.assertEqual(re.findall(r"\['([^']+)',/",rules),list(workflows))
        groups=list(conflicts.values())
        for scene in workflows.values():
            self.assertTrue(scene["tip"] and scene["steps"])
            groups.extend(scene["steps"].values())
        for ids in groups:
            self.assertTrue(ids)
            self.assertEqual(len(ids),len(set(ids)))
            self.assertLessEqual(set(ids),c.CATALOG.keys())
        keys=["embedded-debugger","probe-debug"]
        self.cfg.write_text("".join(f'[mcp_servers.{k}]\ncommand="demo"\nenabled=false\n' for k in keys))
        result=self.act("switch",json.dumps(dict.fromkeys(keys,True)))
        self.assertEqual(result["conflict_warnings"],[dict(group="探针调试",ids=keys)])
        self.assertTrue(all(v["enabled"] for v in c.read(self.cfg.read_bytes())["mcp_servers"].values()))
        self.assertEqual(result["history"][-1]["op"],"switch")
        self.assertEqual(self.act("switch",'{"probe-debug":false}')["conflict_warnings"],[])

    def test_writes(self):
        self.act("profile","p")
        self.act("off","platformio")
        self.act("off","platformio")
        self.act("on","platformio")
        self.act("undo")
        self.act("apply","p")
        self.act("add","memory")
        target=c.PACK["memory"].rsplit("@",1)[0]+"@9.9.9"
        with patch.object(c.lib,"release",return_value=target):
            self.act("update","memory",target=target)
        self.act("remove","memory")
        http=next(k for k,v in c.deploy.PLANS.items() if v[0]=="http")
        self.act("deploy",http)
        self.act("remove",http)
        events=self.events()
        self.assertEqual([e["op"] for e in events],"baseline off on undo apply add update remove deploy remove".split())
        self.assertEqual(events[6]["keys"],["memory"])
        self.assertEqual(events[6]["changes"],[])
        self.assertIsNone(events[8]["changes"][0]["from"])
        self.assertIsNone(events[9]["changes"][0]["to"])
        self.assertNotIn("https://",self.log.read_text("utf8"))

    def test_delayed_deploy(self):
        key="robotmcp-ros-mcp-server"
        with patch.object(c.deploy,"start") as start:
            self.act("deploy",key)
            self.assertFalse(self.log.exists())
            start.call_args.args[-1]()
            self.assertEqual(self.events()[-1]["op"],"deploy")

    def test_external(self):
        self.assertFalse(c.snapshot()["history"])
        self.cfg.write_text('[mcp_servers.platformio]\nurl="https://hidden"\nenabled=false\n[mcp_servers.memory]\ncommand="demo"\n')
        e=c.snapshot()["history"][-1]
        self.assertEqual(e["keys"],["memory","platformio"])
        self.assertEqual(e["source"],"external")
        self.assertEqual({d["field"] for d in e["changes"]},{"transport","enabled"})
        self.assertEqual(len(c.snapshot()["history"]),1)
        with self.cfg.open("a") as f:f.write('[mcp_servers.memory.env]\nKEY="private"\n')
        self.assertEqual(c.snapshot()["history"][-1]["changes"],[])
        self.assertEqual(len(self.events()),3)
        bad=self.events()[-1]|{"changes":[{"from":"secret"}]}
        with self.log.open("ab") as f:
            f.write(b"broken\n\xff\n{}\nnull\n"+json.dumps(bad).encode()+b"\n")
        self.assertNotIn("secret",c.action({"op":"report"})["markdown"])
        self.assertEqual(len(c.snapshot()["history"]),2)
        with patch.object(c.updater,"lock_file",side_effect=OSError):
            self.assertEqual(c.snapshot()["history"],[])

    def test_concurrency_rotation(self):
        def append(_):c.snapshot(record_check=True)
        with ThreadPoolExecutor(6) as pool:list(pool.map(append,range(14)))
        self.assertEqual(len(self.events()),15)
        self.assertEqual(len(c.snapshot()["trend"]),10)
        with patch.object(c,"JOURNAL_MAX_ENTRIES",3):
            append(None)
            self.assertEqual(len(self.events()),3)
        limit=len(self.log.read_bytes().splitlines(keepends=True)[-1])
        with patch.object(c,"JOURNAL_MAX_BYTES",limit):
            append(None)
            self.assertEqual(len(self.events()),1)
            self.assertLessEqual(self.log.stat().st_size,limit)

    def test_budget_report(self):
        self.cfg.write_text("""[mcp_servers.platformio]
command="secretcommand"
args=["secretarg"]
env={KEY="secretvalue"}
[mcp_servers.solidworks]
command="demo"
[mcp_servers.context7]
command="demo"
[mcp_servers.memory]
command="demo"
enabled=false
[mcp_servers.playwright]
url="https://private"
[mcp_servers.git-local]
[mcp_servers.unknown]
command="demo"
""","utf8")
        original=self.cfg.read_bytes()
        self.assertIn("HTTPS",self.act("test","playwright")["result"])
        self.assertIn("command",self.act("test","git-local")["result"])
        self.assertEqual(c.snapshot()["budget"]["unmeasured"],4)
        self.act("on","memory")
        self.act("undo")
        stats=dict(tools=3,tokens=11,partial=True,ms=5,via="builtin")
        with patch.object(c,"check",return_value=stats):
            for k in ["platformio","solidworks"]:
                self.assertEqual(self.act("test",k)["stats"],stats)
        snap=c.snapshot()
        self.assertEqual(snap["budget"],dict(measured=2,unmeasured=2,tools=6,tokens=22,partial=True))
        self.assertEqual(snap["trend"][-1]["tokens"],22)
        self.assertEqual(set(c.lib.prefs(self.root)["checks"]["platformio"]),{"tools","tokens","ms","partial","fp","ts"})
        self.assertEqual(set(c.action({"op":"report"})),{"markdown"})
        self.assertFalse((self.root/"reports").exists())
        result=c.action(dict(op="report",save="1"))
        md=result["markdown"]
        self.assertRegex(result["path"],r"^reports/audit-\d{8}-\d{6}\.md$")
        self.assertEqual((self.root/result["path"]).read_text("utf8"),md)
        self.assertEqual(original,self.cfg.read_bytes())
        for label in ["预算","服务明细","变更时间线","体检趋势","粗估","22 tokens"]:self.assertIn(label,md)
        for secret in ["secret","https://private","KEY"]:
            self.assertNotIn(secret,md+self.log.read_text("utf8"))

    def test_protocol(self):
        with patch.object(sys,"stdin") as stream:
            stream.buffer=[]
            reply=runpy.run_path(str(c.CODE/"server.py"))["reply"]
        tools=reply("tools/list",{})["tools"]
        self.assertEqual(len(tools),30)
        tool=tools[-1]
        self.assertEqual(tool["name"],"center_report")
        self.assertEqual(tool["annotations"],dict(readOnlyHint=True,destructiveHint=False,openWorldHint=False))
        self.assertEqual(tool["inputSchema"],dict(type="object",properties=dict(save=dict(type="string")),additionalProperties=False))
        html=reply("resources/read",dict(uri=c.URI))["contents"][0]["text"]
        self.assertNotIn("__SCENES__",html)
        self.assertNotIn("__STATE__",html)
