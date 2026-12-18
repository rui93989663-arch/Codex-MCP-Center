import asyncio, json, os, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch, MagicMock, AsyncMock

sys.path.insert(0,str(Path(__file__).resolve().parent))
import center as c
import handshake as h

FAKE=r"""
import json, os, sys, time, subprocess
from pathlib import Path
mode=sys.argv[1]
for line in sys.stdin:
    m=json.loads(line)
    method=m["method"]
    with open("calls","a") as log:print(method,file=log)
    if method=="initialize":
        assert m["params"]["protocolVersion"]=="2025-06-18"
        assert m["params"]["clientInfo"]["name"]=="mcp-center"
        assert "PRIVATE_VAR" not in os.environ
        assert os.environ["EXPORTED"]=="ok" and os.environ["CUSTOM"]=="set"
        result={}
    elif method=="notifications/initialized":continue
    else:
        assert method=="tools/list"
        if mode=="timeout":
            child=subprocess.Popen([sys.executable,"-I","-c","import time;time.sleep(10)"])
            Path("child").write_text(str(child.pid))
            time.sleep(10)
        page=int(m["params"].get("cursor","1"))
        result={"tools":[{"name":"private_name","description":"说明"}]}
        if mode=="empty":result["tools"]=[]
        if mode=="many":result["tools"]*=2001
        if mode=="pages" or mode=="two" and page==1:result["nextCursor"]=str(page+1)
        if mode=="bad":result={"tools":{}}
        if mode=="noise":
            print("not json",flush=True)
            break
        if mode=="long":print("x"*4200000,flush=True)
    print("noise")
    print('{"jsonrpc":"2.0","method":"notifications/message"}')
    reply={"jsonrpc":"2.0","id":m["id"],"result":result}
    if mode=="error":reply={"id":m["id"],"error":{"message":"sensitive"}}
    print(json.dumps(reply),flush=True)
"""

class Handshake(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        (self.root/"fake.py").write_text(FAKE,"utf8")
        self.enterContext(patch.dict(os.environ,PRIVATE_VAR="secret",EXPORTED="ok"))

    def config(self,mode):
        return dict(command=sys.executable,args=["-I","fake.py",mode],cwd=str(self.root),
                    env_vars=["EXPORTED"],env={"CUSTOM":"set"})

    def test_builtin(self):
        with patch.dict(sys.modules,{"mcp":None}):
            stats=asyncio.run(c.check(self.config("two")))
        self.assertEqual(stats["via"],"builtin")
        self.assertFalse(stats["partial"])
        self.assertEqual((self.root/"calls").read_text().splitlines(),
                         ["initialize","notifications/initialized","tools/list","tools/list"])
        tools=[dict(name="private_name",description="说明")]*2
        self.assertEqual(stats,c.tool_stats(tools)|dict(via="builtin",partial=False,ms=stats["ms"]))

    def test_limits(self):
        for mode,n in [("empty",0),("pages",20),("many",2000)]:
            stats=h.probe(self.config(mode))
            self.assertEqual((stats["tools"],stats["partial"]),(n,n>0))
            if not n:self.assertEqual(stats["tokens"],0)

    def test_errors(self):
        for mode in ["error","noise","bad","long"]:
            with self.subTest(mode=mode),self.assertRaises(ValueError):
                h.probe(self.config(mode))
        with self.assertRaises(ValueError):h.probe({})
        with self.assertRaises(FileNotFoundError):h.probe(dict(command=str(self.root/"missing")))

    def test_timeout_tree(self):
        with self.assertRaises(TimeoutError):h.probe(self.config("timeout"),1.5)
        pid=int((self.root/"child").read_text())
        if os.name=="nt":
            import ctypes
            self.assertFalse(ctypes.windll.kernel32.OpenProcess(0x1000,False,pid))
        else:
            status=Path(f"/proc/{pid}/status")
            if status.exists():self.assertIn("Z (zombie)",status.read_text())

    def test_sdk(self):
        sdk,stdio=MagicMock(),MagicMock()
        stdio.stdio_client.return_value.__aenter__.return_value=(None,None)
        session=AsyncMock()
        session.list_tools.return_value=MagicMock(tools=[],nextCursor=None,next_cursor=None)
        sdk.ClientSession.return_value.__aenter__.return_value=session
        with patch.dict(sys.modules,{"mcp":sdk,"mcp.client.stdio":stdio}),patch.object(h,"probe") as fallback:
            self.assertEqual(asyncio.run(c.check(self.config("empty")))["via"],"sdk")
            session.initialize.side_effect=ImportError()
            with self.assertRaises(ImportError):asyncio.run(c.check(self.config("empty")))
            fallback.assert_not_called()
