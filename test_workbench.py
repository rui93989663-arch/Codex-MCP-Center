import sys,json,unittest,tempfile
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import center as c

class Workbench(unittest.TestCase):
    def test_stats(self):
        self.assertEqual(c.tool_stats([]),{"tools":0,"tokens":0,"max_tool_tokens":0,"top3_pct":0})
        result=c.tool_stats([{"name":"工具"}])
        self.assertEqual(result["tools"],1)
        self.assertGreater(result["tokens"],0)
        self.assertGreater(result["max_tool_tokens"],0)
        self.assertEqual(result["top3_pct"],100)
        self.assertNotIn("工具",str(result))

    def test_switch(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            cfg=root/"config.toml"
            original=b'[mcp_servers.platformio]\ncommand="demo"\n[mcp_servers.platformio.env]\nPOLICY="safe"\n[mcp_servers.solidworks]\ncommand="demo"\nenabled=false\n[mcp_servers.node_repl]\ncommand="demo"\n'
            cfg.write_bytes(original)
            with patch.multiple(c,BASE=root,CFG=cfg,BACK=root/"backups",extras=lambda:{}),patch.object(c.deploy,"ROOT",root):
                def switch(flags):
                    return c.action(dict(op="switch",key=json.dumps(flags),rev=c.digest(original)))
                for invalid in [{"platformio":False,"node_repl":False},{"solidworks":1},{"missing":True}]:
                    with self.assertRaises(ValueError):switch(invalid)
                    self.assertEqual(cfg.read_bytes(),original)
                result=switch({"platformio":False,"solidworks":True})
                servers=c.read(cfg.read_bytes())["mcp_servers"]
                self.assertTrue(servers["solidworks"]["enabled"])
                self.assertFalse(servers["platformio"]["enabled"])
                self.assertEqual(servers["platformio"]["env"]["POLICY"],"safe")
                with self.assertRaises(ValueError):switch({"solidworks":True})
                c.action(dict(op="undo",rev=result["rev"]))
                self.assertEqual(cfg.read_bytes(),original)

    def test_orphans_env_and_checks(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            cfg=root/"config.toml"
            cfg.write_bytes(b'[mcp_servers.platformio]\ncommand="python"\nenv_vars=["MISSING_TOKEN","PRESENT_TOKEN"]\n')
            runtimes=root/"runtimes"
            active_dir=c.deploy.location("platformio")
            kept=runtimes/active_dir.name
            kept.mkdir(parents=True)
            (kept/"marker.bin").write_bytes(b"1234")
            orphan=runtimes/"abcdef01234567"
            orphan.mkdir()
            (orphan/"junk.bin").write_bytes(b"12345678")
            ignored=runtimes/"custom-folder"
            ignored.mkdir()
            async def fake_check(_):
                return {"tools":4,"tokens":120,"partial":False,"ms":85}
            with patch.multiple(c,BASE=root,CFG=cfg,BACK=root/"backups",extras=lambda:{}),patch.object(c.deploy,"ROOT",root),patch.dict("os.environ",{"PRESENT_TOKEN":"secret_value_do_not_leak"},clear=False),patch.object(c.shutil,"which",return_value="python"),patch.object(c,"check",fake_check):
                snap=c.snapshot()
                self.assertEqual(snap["orphans"],{"count":1,"bytes":8})
                row=next(r for r in snap["rows"] if r["id"]=="platformio")
                self.assertEqual(row["missing_env"],["MISSING_TOKEN"])
                self.assertNotIn("secret_value_do_not_leak",json.dumps(snap))
                res=c.action(dict(op="test",key="platformio",rev=snap["rev"]))
                self.assertIn("85 ms",res["result"])
                snap2=c.snapshot()
                self.assertEqual(snap2["checks"]["platformio"]["ms"],85)
                snap3=c.action(dict(op="clean",rev=snap2["rev"]))
                self.assertEqual(snap3["orphans"],{"count":0,"bytes":0})
                self.assertFalse(orphan.exists())
                self.assertTrue(kept.exists())
                self.assertTrue(ignored.exists())
                cfg.write_bytes(b'[mcp_servers.platformio]\ncommand="python3"\n')
                self.assertNotIn("platformio",c.snapshot()["checks"])

if __name__=="__main__":unittest.main()
