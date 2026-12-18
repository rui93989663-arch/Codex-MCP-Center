import subprocess
import json, os, sys, tempfile, unittest
from collections import Counter
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import center as c
import install
import updater as u


class Consistency(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        self.cfg = self.home / "config.toml"
        self.original = b'[mcp_servers.platformio]\ncommand="demo"\n'
        self.cfg.write_bytes(self.original)
        self.enterContext(patch.dict(os.environ, CODEX_HOME=str(self.home)))
        self.enterContext(patch.multiple(c, BASE=self.home, CFG=self.cfg,
                                         BACK=self.home/"backups", extras=lambda: {}))
        self.enterContext(patch.object(c.deploy, "ROOT", self.home))

    def test_catalog(self):
        def load(name):
            return json.loads((c.CODE/name).read_text("utf8"))
        base, market, recipes = map(load, ("catalog.json", "market.json", "recipes.json"))
        self.assertEqual((len(base), len(market), len(c.CATALOG)), (29, 93, 122))
        self.assertEqual(c.CATALOG, base | market)
        self.assertEqual(c.deploy.PLANS, recipes)
        self.assertEqual(len(recipes), 36)
        self.assertEqual(Counter(v[0] for v in recipes.values()),
                         dict(py=21, gitpy=3, gitjs=3, http=9))
        packages = {k: v["pkg"] for k, v in c.CATALOG.items() if "pkg" in v}
        self.assertLessEqual(packages.items(), c.PACK.items())
        self.assertEqual((len(packages), len(c.PACK.keys() - packages.keys())), (8, 4))
        rows = c.snapshot()["rows"]
        curated = {r["id"] for r in rows if r["market"] or r["package"]}
        shortcuts = c.PACK.keys() | recipes.keys()
        self.assertEqual((len(curated), len(shortcuts)), (116, 48))
        self.assertLessEqual(shortcuts, c.CATALOG.keys())
        self.assertEqual(shortcuts - curated, {"platformio"})
        self.assertEqual(len(shortcuts & curated), 47)
        self.assertEqual(sum(recipes[k][0] == "py" for k in curated & recipes.keys()), 20)
        readme = (c.CODE/"README.md").read_text("utf8")
        for text in ("catalog.json 29 项", "market.json 93 项", "内置 4 项", "目录补充 8 项",
                     "recipes.json 的 36 条配方"):
            self.assertIn(text, readme)
        for name in ("README.md", "README.en.md", "RELEASES.md"):
            doc = (c.CODE/name).read_text("utf8").split("# v1.7.0")[0]
            for value, label in [(122, "项|catalog"), (116, "项|in the curated"),
                                 (47, "项|shortcuts"), (20, "(?:项 )?Python"),
                                 (48, "项|shortcuts"), (12, "(?:项 )?npm"),
                                 (21, "(?:项 )?Python"), (6, "(?:项 )?GitHub"),
                                 (9, "(?:项远程 |项 )?HTTPS")]:
                self.assertRegex(doc, rf"(?<!\d){value} ?(?:{label})", name)

    def test_write_and_undo(self):
        rev = c.digest(self.original)
        result = c.action(dict(op="off", key="platformio", rev=rev))
        self.assertFalse(c.read(self.cfg.read_bytes())["mcp_servers"]["platformio"]["enabled"])
        self.assertEqual((c.BACK/result["rev"]).read_bytes(), self.original)
        with self.assertRaises(ValueError):
            c.action(dict(op="undo", rev=rev))
        c.action(dict(op="undo", rev=result["rev"]))
        self.assertEqual(self.cfg.read_bytes(), self.original)

    def invoke(self, names, *flags):
        exe = self.home/"codex.exe"
        exe.touch()
        entries = json.dumps([dict(name=n) for n in names])
        with patch.object(install.shutil, "which", return_value=str(exe)), \
             patch.object(install.subprocess, "check_output", return_value=entries), \
             patch.object(install.subprocess, "run") as run, \
             patch.object(sys, "platform", "win32"), patch.object(sys, "argv", ["install.py", *flags]):
            install.main()
            return run

    def test_new_registration(self):
        target = self.home/"mcp"/"mcp-center"
        self.invoke([], "--check").assert_not_called()
        self.assertFalse(target.exists())
        self.invoke([]).assert_called_once_with(
            [str(self.home/"codex.exe"), "mcp", "add", "mcp-center", "--",
             sys.executable, "-I", str(target/"server.py")], cwd=self.home, check=True)
        self.assertEqual((target/"server.py").read_bytes(), (c.CODE/"launcher.py").read_bytes())

    def test_migration(self):
        names = ["sidebar-probe", "mcp-center"]
        with self.assertRaises(SystemExit):
            self.invoke(names, "--upgrade")
        for name, folder in zip(names, ["sidebar-probe", "mcp-center-1.4.0"]):
            with self.subTest(name=name):
                target = self.home/"mcp"/folder
                target.mkdir(parents=True)
                server = target/"server.py"
                server.write_bytes(b"legacy")
                args = json.dumps(["-I", str(server)])
                original = f"[mcp_servers.{name}]\nargs={args}\n".encode()
                self.cfg.write_bytes(original)
                with self.assertRaises(SystemExit):
                    self.invoke([name])
                with self.assertRaisesRegex(SystemExit, "unmodified"):
                    self.invoke([name], "--upgrade")
                self.assertEqual(server.read_bytes(), b"legacy")
                with patch.object(install, "hashlib") as hashes:
                    hashes.sha256.return_value.hexdigest.return_value = (
                        "d93e69a17df619933e57ec869a37c43b8bc34bd4039f47f727d0009ab8286993")
                    self.invoke([name], "--upgrade").assert_not_called()
                self.assertEqual(self.cfg.read_bytes(), original)
                self.assertEqual((target/"server-legacy.py").read_bytes(), b"legacy")
                self.assertEqual(json.loads((target/"versions.json").read_bytes())["previous"], "1.4.0")
                output=subprocess.check_output([sys.executable,"-I",str(server),"--rollback"],text=True)
                self.assertIn("Restored 1.4.0",output)
                state=json.loads((target/"versions.json").read_text())
                self.assertEqual((state["active"],state["previous"]),("1.4.0",u.VERSION))
                self.assertIs(state["auto"],False)
                self.assertNotIn(name, {r["id"] for r in c.snapshot()["rows"]})


if __name__ == "__main__":
    unittest.main()
