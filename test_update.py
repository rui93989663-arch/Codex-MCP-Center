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
        self.files["updater.py"] = self.files["updater.py"].replace(u.VERSION.encode(), b"2.1.1")

    def test_archive(self):
        data = io.BytesIO()
        with zipfile.ZipFile(data, "w") as z:
            for name, body in self.files.items():
                z.writestr(u.PREFIX+name, body)
            z.writestr("../config.toml", "ignored")
        raw = data.getvalue()
        sums = hashlib.sha256(raw).hexdigest().encode()+b"  Codex-MCP-Center-v2.1.1-Windows.zip"
        with patch.object(u,"fetch",side_effect=[sums,raw,sums,raw+b"x"]):
            self.assertEqual(u.package("2.1.1"),self.files)
            with self.assertRaises(ValueError):
                u.package("2.1.1")

    def test_release_manifest(self):
        self.assertEqual(set(u.FILES), set(
            "server.py ag_server.py center.py updater.py library.py deploy.py community.py "
            "handshake.py doctor.py clients.py scenes.json recipes.json market.json catalog.json index.html".split()))
        name = f"Codex-MCP-Center-v{u.VERSION}-Windows.zip"
        for doc in ("RELEASES.md", "docs/INSTALL.md"):
            contents = (u.CODE/doc).read_text("utf8")
            self.assertIn(name, contents)
            self.assertIn("SHA256SUMS.txt", contents)
        data = io.BytesIO()
        with zipfile.ZipFile(data, "w") as archive:
            for filename in [*u.FILES, "install.py", "launcher.py"]:
                if filename != "recipes.json":
                    archive.writestr("Codex-MCP-Center/"+filename, (u.CODE/filename).read_bytes())
        raw = data.getvalue()
        digest = hashlib.sha256(raw).hexdigest()
        for filename, error in [(name, KeyError), ("wrong.zip", ValueError)]:
            sums = f"{digest}  {filename}\n".encode()
            with patch.object(u, "fetch", side_effect=[sums, raw]) as fetch:
                with self.assertRaises(error):
                    u.package(u.VERSION)
                fetch.assert_called_with(f"download/v{u.VERSION}/{name}", 8 << 20)

    def test_notes(self):
        first=f"# v{u.VERSION} · Cross-Platform & Antigravity\n\nnotes"
        self.assertEqual(u.release_notes(first+"\n# v1.9.1\nold",u.VERSION),first)
        for bad in ("notes", f"# v{u.VERSION}1", "# v1.9.1\n"+first, f"## v{u.VERSION}", f"# v{u.VERSION}-rc"):
            with self.assertRaises(ValueError):
                u.release_notes(bad,u.VERSION)

    def test_invalid(self):
        for v in ["2.1.1-rc1","../2.2.0","1.6"]:
            with self.assertRaises(ValueError):
                u.number(v)
        with self.assertRaises(ValueError):
            u.stage(self.root,"2.1.2",self.files)

    def test_auto_and_rollback(self):
        def call(k):
            return u.control(k,self.root)
        with patch.object(u,"latest",side_effect=["1.4.0","2.1.1","2.1.1"]) as latest, patch.object(u,"package",side_effect=[ValueError(),self.files]) as pkg:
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
            self.assertEqual(json.loads(self.state.read_text())["active"],"2.1.1")
            launcher = self.root/"server.py"
            launcher.write_bytes((u.CODE/"launcher.py").read_bytes())
            subprocess.run([sys.executable,"-I",launcher,"--rollback"],check=True)
            self.assertEqual(json.loads(self.state.read_text())["active"],u.VERSION)
            self.assertFalse(call("state")["auto"])

if __name__=="__main__":
    unittest.main()
