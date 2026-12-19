import asyncio
import json
import os
import stat
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import center as c
import clients
import deploy
import doctor
import library as lib
import updater as u


class V2Features(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.cfg = self.root / "config.toml"
        self.original = b'[mcp_servers.platformio]\ncommand="demo"\n'
        self.cfg.write_bytes(self.original)
        self.enterContext(patch.multiple(c, BASE=self.root, CFG=self.cfg, BACK=self.root / "backups", extras=lambda: {}))
        self.enterContext(patch.object(c.deploy, "ROOT", self.root))
        self.enterContext(patch.object(c.shutil, "which", return_value=sys.executable))

    def act(self, op, key="", **kw):
        return c.action(dict(op=op, key=key, rev=c.digest(self.cfg.read_bytes()), **kw))

    def test_delayed_deploy_race_free(self):
        key = "robotmcp-ros-mcp-server"
        with patch.object(c.deploy, "start") as start:
            self.act("deploy", key)
            # Simulate config modification while background deploy is running.
            self.act("off", "platformio")
            start.call_args.args[-1]()
        servers = c.read(self.cfg.read_bytes())["mcp_servers"]
        self.assertFalse(servers["platformio"]["enabled"])
        self.assertIn(key, servers)

    def test_clean_readonly_orphan_runtime(self):
        orphan = self.root / "runtimes" / "abcdef01234567"
        git_obj = orphan / ".git" / "objects"
        git_obj.mkdir(parents=True)
        ro = git_obj / "packfile.idx"
        ro.write_bytes(b"readonly")
        os.chmod(ro, stat.S_IREAD)
        removed = deploy.clean_orphans(set(), self.root)
        self.assertEqual(removed, 1)
        self.assertFalse(orphan.exists())

    def test_bom_and_generic_env_serialization(self):
        bom_cfg = b'\xef\xbb\xbf[mcp_servers.platformio]\ncommand="demo"\n'
        self.cfg.write_bytes(bom_cfg)
        out = c.change(bom_cfg, "demo_srv", "migrate", {"command": "node", "args": ["srv.js"], "env": {"TOKEN": "abc"}})
        self.assertTrue(out.startswith(b"\xef\xbb\xbf"))
        parsed = c.read(out)["mcp_servers"]
        self.assertEqual(parsed["demo_srv"]["env"], {"TOKEN": "abc"})
        # library.edit also preserves BOM
        npx_bom = b'\xef\xbb\xbf[mcp_servers.memory]\ncommand="npx"\nargs=["-y","@modelcontextprotocol/server-memory@2.2.3"]\n'
        servers = c.read(npx_bom)["mcp_servers"]
        edited = lib.edit(npx_bom, "memory", servers, "@modelcontextprotocol/server-memory@2.2.4")
        self.assertTrue(edited.startswith(b"\xef\xbb\xbf"))
        self.assertIn(b"2.2.4", edited)

    def test_sdk_pagination_and_custom_local_test(self):
        sdk, stdio = MagicMock(), MagicMock()
        stdio.stdio_client.return_value.__aenter__.return_value = (None, None)
        session = AsyncMock()
        tool1 = MagicMock()
        tool1.model_dump.return_value = {"name": "a", "description": "first"}
        tool2 = MagicMock()
        tool2.model_dump.return_value = {"name": "b", "description": "second"}
        page1 = MagicMock(tools=[tool1], nextCursor="p2", next_cursor=None)
        page2 = MagicMock(tools=[tool2], nextCursor=None, next_cursor=None)
        session.list_tools.side_effect = [page1, page2]
        sdk.ClientSession.return_value.__aenter__.return_value = session
        with patch.dict(sys.modules, {"mcp": sdk, "mcp.client.stdio": stdio}):
            stats = asyncio.run(c.check({"command": sys.executable, "args": []}))
        self.assertEqual((stats["tools"], stats["via"], stats["partial"]), (2, "sdk", False))
        self.assertGreater(stats["max_tool_tokens"], 0)
        self.assertEqual(stats["top3_pct"], 100)

        # Custom local server (not in catalog) is now testable
        self.cfg.write_bytes(b'[mcp_servers.my_custom]\ncommand="demo"\n')
        fake_stats = {"tools": 2, "tokens": 50, "max_tool_tokens": 30, "top3_pct": 100, "partial": False, "ms": 12, "via": "builtin"}
        with patch.object(c, "check", return_value=fake_stats):
            res = self.act("test", "my_custom")
        self.assertIn("50 tokens", res["result"])
        self.assertEqual(c.snapshot()["checks"]["my_custom"]["top3_pct"], 100)

    def test_profiles_budget_timemachine_and_pruning(self):
        self.act("profile", "work")
        self.act("profile", "work", target="overwrite")
        self.assertIn("work", c.snapshot()["profiles"])
        self.act("unprofile", "work")
        self.assertNotIn("work", c.snapshot()["profiles"])

        self.act("budget", "8000")
        self.assertEqual(c.snapshot()["budget_limit"], 8000)

        rev0 = c.digest(self.cfg.read_bytes())
        self.act("off", "platformio")
        self.assertFalse(c.read(self.cfg.read_bytes())["mcp_servers"]["platformio"]["enabled"])
        snap = c.snapshot()
        self.assertTrue(any(e["restorable"] for e in snap["history"]))
        self.act("restore", rev0)
        self.assertTrue(c.read(self.cfg.read_bytes())["mcp_servers"].get("platformio", {}).get("enabled", True))

        with patch.object(c, "BACKUP_MAX_FILES", 2):
            for _ in range(4):
                self.act("off", "platformio")
                self.act("on", "platformio")
            top_files = [p for p in c.BACK.iterdir() if p.is_file() and p.name != "lock"]
            snap_files = [p for p in (c.BACK / "snaps").iterdir() if p.is_file()]
            self.assertLessEqual(len(top_files), 2)
            self.assertLessEqual(len(snap_files), 2)

    def test_updater_rollback_action(self):
        state_path = self.root / "versions.json"
        files = {n: (u.CODE / n).read_bytes() for n in u.FILES}
        u.stage(self.root, u.VERSION, files)
        prev_files = dict(files)
        prev_files["updater.py"] = prev_files["updater.py"].replace(u.VERSION.encode(), b"1.9.1")
        u.stage(self.root, "1.9.1", prev_files)
        u.save(state_path, dict(active=u.VERSION, previous="1.9.1", auto=True))
        res = u.control("rollback", self.root)
        self.assertIn("1.9.1", res["message"])
        self.assertFalse(res["auto"])
        self.assertEqual(json.loads(state_path.read_text("utf8"))["active"], "1.9.1")

    def test_doctor_and_clients_antigravity_and_manifest(self):
        with patch.object(doctor, "serial_ports", return_value=["COM3"]), \
             patch.object(doctor, "solidworks_years", return_value=["2024"]), \
             patch.object(doctor, "probe_port", return_value=False):
            diag = c.action({
                "op": "doctor",
                "key": "SolidWorks",
                "target": "probe",
            })
        self.assertEqual(diag["serial_ports"], ["COM3"])
        self.assertEqual(diag["solidworks_years"], ["2024"])
        self.assertIn("bridges", diag)

        # Antigravity scan must NOT leak secret env values
        raw_ag = json.dumps({
            "mcpServers": {
                "ag_demo": {
                    "command": "node",
                    "args": ["${PLUGIN_ROOT}/server.js"],
                    "env": {"API_SECRET": "SUPER_SECRET_VALUE"}
                },
                "ag_http": {
                    "serverUrl": "https://example.com/mcp"
                }
            }
        })
        scan = self.act("migrate", "scan", target=raw_ag)
        self.assertEqual(len(scan["items"]), 2)
        self.assertNotIn("SUPER_SECRET_VALUE", json.dumps(scan))
        self.assertTrue(scan["items"][0]["has_placeholders"])

        # Export template replaces secrets with <SET_VALUE>
        self.cfg.write_bytes(b'[mcp_servers.platformio]\ncommand="demo"\n[mcp_servers.platformio.env]\nTOKEN="TOP_SECRET"\n')
        tmpl = self.act("migrate", "export")["template"]
        self.assertNotIn("TOP_SECRET", tmpl)
        self.assertIn("<SET_VALUE>", tmpl)

        # Import selected Antigravity server into Codex config.toml
        imp = self.act("migrate", json.dumps({"ids": ["ag_http"], "raw": raw_ag}))
        self.assertEqual(imp["imported"], ["ag_http"])
        self.assertEqual(c.read(self.cfg.read_bytes())["mcp_servers"]["ag_http"]["url"], "https://example.com/mcp")

        # Manifest export & diff
        exported = c.action({"op": "manifest", "key": "export", "target": "STM32 调试"})["manifest"]
        self.assertEqual(exported["schema"], "codex-mcp-manifest/v1")
        self.assertIn("platformio", exported["required"])
        exported["required"].append("missing_srv")
        exported["env_vars"].append("UNSET_TEAM_KEY")
        diff = c.action({"op": "manifest", "key": json.dumps(exported)})["diff"]
        self.assertEqual(diff["unknown"], ["missing_srv"])
        self.assertIn("UNSET_TEAM_KEY", diff["missing_env"])


if __name__ == "__main__":
    unittest.main()
