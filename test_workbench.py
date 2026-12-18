import sys,json,unittest,tempfile
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import center as c

class Workbench(unittest.TestCase):
    def test_stats(self):
        self.assertEqual(c.tool_stats([]),{"tools":0,"tokens":0})
        result=c.tool_stats([{"name":"工具"}])
        self.assertEqual(result["tools"],1)
        self.assertGreater(result["tokens"],0)
        self.assertNotIn("工具",str(result))

    @unittest.skipUnless(sys.platform=="win32","Windows configuration lock")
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

if __name__=="__main__":unittest.main()
