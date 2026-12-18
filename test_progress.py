import os, sys, tempfile, time, unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import deploy as d

class Progress(unittest.TestCase):
    def test_events(self):
        self.assertEqual(d.activity("Progress 17 of 20"),("当前文件下载",85))
        self.assertEqual(d.activity("Receiving objects:  16%"),("接收源码",16))
        self.assertIsNone(d.activity("Progress 1 of 0"))
        self.assertNotIn("secret",str(d.activity("Downloading https://secret@example.org")))

    @unittest.skipUnless(sys.platform=="win32","Windows worker")
    def test_live(self):
        def fake(k,repo,phase,notify):
            phase("创建环境")
            phase("安装依赖")
            d.monitored([sys.executable,"-I","-u","-c",
                "import time; print('Progress 42 of 100'); time.sleep(1.2)"],
                d.ROOT,os.environ,notify)
            phase("校验")
        key="robotmcp-ros-mcp-server"
        with tempfile.TemporaryDirectory() as tmp, patch.object(d,"ROOT",Path(tmp)), patch.object(d,"install",fake):
            d.start(key,"",lambda:None)
            seen=False
            for _ in range(150):
                s=d.status(key)
                if not s["pending"]:break
                if s["percent"]==42 and s["step"]==2:seen=True
                time.sleep(.04)
            self.assertTrue(seen)
            self.assertTrue(s["success"])
            self.assertEqual(s["step"],s["total"])
            self.assertGreaterEqual(s["elapsed"],1)

if __name__=="__main__":
    unittest.main()
