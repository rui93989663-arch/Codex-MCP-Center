import hashlib, io, json, subprocess, sys, tempfile, unittest, zipfile
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import updater as u

class Updates(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.state = self.root / "versions.json"
        u.save(self.state, dict(active=u.VERSION, auto=False))
        self.files = {n:(u.CODE/n).read_bytes() for n in u.FILES}
        u.stage(self.root, u.VERSION, self.files)
        self.files["updater.py"] = self.files["updater.py"].replace(u.VERSION.encode(), b"1.6.0")

    def test_archive(self):
        data = io.BytesIO()
        with zipfile.ZipFile(data, "w") as z:
            for name, body in self.files.items():
                z.writestr(u.PREFIX+name, body)
            z.writestr("../config.toml", "ignored")
        raw = data.getvalue()
        sums = hashlib.sha256(raw).hexdigest().encode()+b"  Codex-MCP-Center-v1.6.0-Windows.zip"
        with patch.object(u,"fetch",side_effect=[sums,raw,sums,raw+b"x"]):
            self.assertEqual(u.package("1.6.0"),self.files)
            with self.assertRaises(ValueError):
                u.package("1.6.0")

    def test_invalid(self):
        for v in ["1.6.0-rc1","../2.0.0","1.6"]:
            with self.assertRaises(ValueError):
                u.number(v)
        with self.assertRaises(ValueError):
            u.stage(self.root,"1.7.0",self.files)

    @unittest.skipUnless(sys.platform=="win32","Windows file lock")
    def test_auto_and_rollback(self):
        def call(k):
            return u.control(k,self.root)
        with patch.object(u,"latest",side_effect=["1.4.0","1.6.0","1.6.0"]) as latest, patch.object(u,"package",side_effect=[ValueError(),self.files]) as pkg:
            call("tick")
            latest.assert_not_called()
            call("enable")
            call("tick")
            call("tick")
            latest.assert_called_once()
            pkg.assert_not_called()
            call("install")
            self.assertEqual(json.loads(self.state.read_text())["active"],u.VERSION)
            call("enable")
            call("tick")
            self.assertEqual(json.loads(self.state.read_text())["active"],"1.6.0")
            launcher = self.root/"server.py"
            launcher.write_bytes((u.CODE/"launcher.py").read_bytes())
            subprocess.run([sys.executable,"-I",launcher,"--rollback"],check=True)
            self.assertEqual(json.loads(self.state.read_text())["active"],u.VERSION)
            self.assertFalse(call("state")["auto"])

if __name__=="__main__":
    unittest.main()
