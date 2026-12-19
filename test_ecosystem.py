"""Unit & security tests for v2.3.0 Multi-Agent Ecosystem Hub (clients.py + center.py)."""
import builtins
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import center as c
import clients
import doctor
import updater as u


class EcosystemHub(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        self.codex_dir = self.home / ".codex"
        self.codex_dir.mkdir(parents=True)
        self.cfg = self.codex_dir / "config.toml"
        self.cfg.write_text(
            '[mcp_servers.platformio]\ncommand = "python"\nargs = ["-m", "pio"]\n'
            '[mcp_servers.platformio.env]\nPIO_SECRET = "CODEX_SECRET_DO_NOT_EXPORT"\n',
            "utf8",
        )
        self.ag_cfg = self.home / ".gemini" / "config" / "mcp_config.json"
        self.ag_plugins = self.home / ".gemini" / "config" / "plugins"
        self.ag_cfg.parent.mkdir(parents=True)
        self.ag_cfg.write_text(json.dumps({"mcpServers": {}}), "utf8")
        self.base = self.home / "center_data"
        self.base.mkdir()

        self.enterContext(patch.object(clients, "HOME", self.home))
        self.enterContext(
            patch.multiple(
                c,
                BASE=self.base,
                CFG=self.cfg,
                AG_CFG=self.ag_cfg,
                AG_PLUGINS=self.ag_plugins,
                BACK=self.base / "backups",
                HARNESS="codex",
                extras=lambda: {},
            )
        )
        self.enterContext(patch.object(c.deploy, "ROOT", self.base))
        self.enterContext(patch.object(c.shutil, "which", return_value=sys.executable))

    def _rev(self):
        return c.digest(c.read_cfg_bytes())

    def test_privacy_sentinels_and_claude_settings_never_opened(self):
        # Set up Claude Code with forbidden privacy files & sentinels
        claude_dir = self.home / ".claude"
        claude_dir.mkdir(parents=True)
        settings_path = claude_dir / "settings.json"
        settings_path.write_text(json.dumps({"permissions": {"allow": ["SENTINEL_CLAUDE_SETTINGS_999"]}}), "utf8")
        (claude_dir / ".env").write_text("TOKEN=SENTINEL_DOTENV_888\n", "utf8")
        (claude_dir / ".credentials.json").write_text('{"key":"SENTINEL_CRED_777"}', "utf8")
        (claude_dir / "CLAUDE.md").write_text("# Claude rules\nKeep edits small.\n", "utf8")
        (claude_dir / "hooks.json").write_text(
            json.dumps({"hooks": {"PreToolUse": [{"command": "echo SENTINEL_HOOK_CMD_XYZ"}]}}),
            "utf8",
        )
        (self.home / ".claude.json").write_text(
            json.dumps({
                "mcpServers": {
                    "claude_safe": {
                        "command": "npx",
                        "args": ["-y", "@example/safe-mcp"],
                        "env": {"CLAUDE_API_KEY": "SENTINEL_CLAUDE_ENV_666"},
                        "headers": {"Authorization": "Bearer SENTINEL_CLAUDE_HDR_555"},
                    },
                    "claude_http": {
                        "url": "https://SENTINEL_PRIVATE_URL_444.example/mcp",
                    },
                    "claude_bad_arg": {
                        "command": "node",
                        "args": ["srv.js", "--api-key=SENTINEL_ARG_LEAK_321"],
                    },
                },
                "projects": {
                    "/private/project": {
                        "mcpServers": {
                            "proj_only": {"command": "SENTINEL_PROJECT_333"}
                        }
                    }
                },
            }),
            "utf8",
        )

        # Set up DSH with YAML secrets, headers, profiles
        dsh_dir = self.home / ".dsh"
        (dsh_dir / "profiles" / "work").mkdir(parents=True)
        (dsh_dir / "profiles" / "work" / "secret.txt").write_text("SENTINEL_PROFILE_TXT", "utf8")
        (dsh_dir / "prompt-inject.md").write_text("Always verify outputs.\n", "utf8")
        (dsh_dir / "settings.yaml").write_text(
            "model: deepseek-reasoner\n"
            "api_key: SENTINEL_DSH_TOP_222\n"
            "mcp_servers:\n"
            "  dsh_safe:\n"
            "    command: python\n"
            "    args:\n"
            "      - '-m'\n"
            "      - 'dsh_tool'\n"
            "    env:\n"
            "      DSH_TOKEN: SENTINEL_DSH_ENV_111\n"
            "    headers:\n"
            "      Authorization: Bearer SENTINEL_DSH_HDR_000\n"
            "  dsh_secret_arg:\n"
            "    command: node\n"
            "    args: ['run.js', '--password=SENTINEL_DSH_ARG_PASS']\n",
            "utf8",
        )
        # Antigravity hooks with secret command
        (self.ag_cfg.parent / "hooks.json").write_text(
            json.dumps({"BeforeTool": [{"command": "SENTINEL_AG_HOOK_CMD"}]}),
            "utf8",
        )

        opened_paths = []
        real_open = builtins.open
        real_os_open = os.open

        def spy_open(file, *args, **kwargs):
            opened_paths.append(str(file))
            return real_open(file, *args, **kwargs)

        def spy_os_open(path, *args, **kwargs):
            opened_paths.append(str(path))
            return real_os_open(path, *args, **kwargs)

        with patch.object(builtins, "open", side_effect=spy_open), patch.object(os, "open", side_effect=spy_os_open):
            eco = c.action({"op": "doctor", "key": "ecosystem"})

        # Verify forbidden privacy files were NEVER opened
        for p in opened_paths:
            low = p.replace("\\", "/").lower()
            self.assertNotIn(".claude/settings.json", low)
            self.assertNotIn(".claude/.env", low)
            self.assertNotIn(".credentials.json", low)
            self.assertNotIn("profiles/work/secret.txt", low)

        self.assertEqual(eco["schema"], "mcp-center-ecosystem/v1")
        claude_hooks = [h for h in eco["hooks"] if h["agent"] == "claude"]
        self.assertTrue(any(h["path"] == "~/.claude/settings.json" and h["status"] == "skipped_privacy" for h in claude_hooks))
        self.assertTrue(any(h["path"] == "~/.claude/hooks.json" and h["events"] == {"PreToolUse": 1} for h in claude_hooks))

        dsh_agent = next(a for a in eco["agents"] if a["id"] == "dsh")
        self.assertEqual(dsh_agent["profile_count"], 1)

        # Verify NO privacy sentinels and NO real home path leak in scan output
        eco_blob = json.dumps(eco, ensure_ascii=False)
        sentinels = [
            "SENTINEL_CLAUDE_SETTINGS_999",
            "SENTINEL_DOTENV_888",
            "SENTINEL_CRED_777",
            "SENTINEL_CLAUDE_ENV_666",
            "SENTINEL_CLAUDE_HDR_555",
            "SENTINEL_PRIVATE_URL_444",
            "SENTINEL_ARG_LEAK_321",
            "SENTINEL_PROJECT_333",
            "SENTINEL_DSH_TOP_222",
            "SENTINEL_DSH_ENV_111",
            "SENTINEL_DSH_HDR_000",
            "SENTINEL_DSH_ARG_PASS",
            "SENTINEL_PROFILE_TXT",
            "SENTINEL_HOOK_CMD_XYZ",
            "SENTINEL_AG_HOOK_CMD",
            "CODEX_SECRET_DO_NOT_EXPORT",
            str(self.home),
        ]
        for s in sentinels:
            self.assertNotIn(s, eco_blob)

        # Verify secret_like_args flagged and not importable
        mcp_by_id = {(m["agent"], m["id"]): m for m in eco["mcp"]}
        self.assertTrue(mcp_by_id[("claude", "claude_safe")]["importable"])
        self.assertEqual(mcp_by_id[("claude", "claude_safe")]["env_keys"], ["CLAUDE_API_KEY"])
        self.assertTrue(mcp_by_id[("claude", "claude_bad_arg")]["secret_like_args"])
        self.assertFalse(mcp_by_id[("claude", "claude_bad_arg")]["importable"])
        self.assertTrue(mcp_by_id[("dsh", "dsh_safe")]["importable"])
        self.assertEqual(mcp_by_id[("dsh", "dsh_safe")]["env_keys"], ["DSH_TOKEN"])
        self.assertTrue(mcp_by_id[("dsh", "dsh_secret_arg")]["secret_like_args"])
        self.assertFalse(mcp_by_id[("dsh", "dsh_secret_arg")]["importable"])
        self.assertNotIn(("claude", "proj_only"), mcp_by_id)

        # Verify import-external writes ONLY env_vars, never env values or secrets in config/journal
        imp = c.action({
            "op": "migrate",
            "key": json.dumps({
                "action": "import-external",
                "source": "claude",
                "ids": ["claude_safe", "claude_bad_arg"],
                "enable_all": True,
            }),
            "rev": self._rev(),
        })
        self.assertEqual(imp["imported"], ["claude_safe"])
        self.assertEqual(imp["skipped"]["claude_bad_arg"], "secret_like_args")
        self.assertEqual(imp["env_keys"], ["CLAUDE_API_KEY"])
        cfg_text = self.cfg.read_text("utf8")
        self.assertNotIn("SENTINEL_CLAUDE_ENV_666", cfg_text)
        self.assertNotIn("SENTINEL_CLAUDE_HDR_555", cfg_text)
        parsed = c.read(self.cfg.read_bytes())["mcp_servers"]["claude_safe"]
        self.assertEqual(parsed.get("env_vars"), ["CLAUDE_API_KEY"])
        self.assertNotIn("env", parsed)

        # Verify export-external never leaks Codex env secret
        exp = c.action({
            "op": "migrate",
            "key": json.dumps({"action": "export-external", "source": "claude"}),
            "rev": self._rev(),
        })
        self.assertEqual(exp["target"], "~/.claude.json")
        self.assertIn("<SET_VALUE>", exp["template"])
        self.assertNotIn("CODEX_SECRET_DO_NOT_EXPORT", exp["template"])

        journal_text = (self.base / "journal.jsonl").read_text("utf8") if (self.base / "journal.jsonl").is_file() else ""
        for s in sentinels:
            self.assertNotIn(s, journal_text)

    def test_path_traversal_reserved_names_size_and_symlink_guards(self):
        # Create valid source skill in Codex
        src_dir = self.codex_dir / "skills" / "valid-skill"
        src_dir.mkdir(parents=True)
        (src_dir / "SKILL.md").write_text("---\nname: valid-skill\ndescription: demo\n---\nHello\n", "utf8")
        (self.home / ".agents").mkdir(parents=True)

        bad_names = ["", ".", "..", "../escape", "a/b", "a\\b", ".hidden", "trail.", "CON", "PRN", "AUX", "NUL", "COM1", "LPT9", "con.md", "bad*name", "x" * 65]
        for bad in bad_names:
            self.assertFalse(clients._is_safe_skill_name(bad), bad)
            with self.assertRaises(ValueError):
                clients.sync_skill(bad, "codex", "agents", home=self.home)

        # Missing target agent root must NOT auto-create
        res_missing = clients.sync_skill("valid-skill", "codex", "dsh", home=self.home)
        self.assertFalse(res_missing["ok"])
        self.assertEqual(res_missing["status"], "target_root_missing")
        self.assertFalse((self.home / ".dsh").exists())

        # Oversized SKILL.md (>256 KiB) refused
        big_dir = self.codex_dir / "skills" / "big-skill"
        big_dir.mkdir(parents=True)
        (big_dir / "SKILL.md").write_bytes(b"a" * (clients.MAX_TEXT_BYTES + 10))
        with self.assertRaises(ValueError):
            clients.sync_skill("big-skill", "codex", "agents", home=self.home)

        # Symlink refusal (mocked so test works identically on Windows without Developer Mode)
        with patch.object(Path, "is_symlink", return_value=True):
            with self.assertRaises(ValueError):
                clients.sync_skill("valid-skill", "codex", "agents", home=self.home)
            raw, status = clients._safe_read_bytes(src_dir / "SKILL.md", self.codex_dir, clients.MAX_TEXT_BYTES)
            self.assertIsNone(raw)
            self.assertEqual(status, "symlink_refused")

        # Real symlink test if OS permits creating symlinks
        link_dir = self.codex_dir / "skills" / "link-skill"
        link_dir.mkdir(parents=True)
        try:
            os.symlink(src_dir / "SKILL.md", link_dir / "SKILL.md")
            can_symlink = True
        except OSError:
            can_symlink = False
        if can_symlink:
            with self.assertRaises(ValueError):
                clients.sync_skill("link-skill", "codex", "agents", home=self.home)

    def test_malformed_yaml_and_json_tolerance(self):
        (self.home / ".claude").mkdir(parents=True)
        (self.home / ".claude.json").write_text("{broken json", "utf8")
        (self.home / ".claude" / "hooks.json").write_text("[not valid", "utf8")
        (self.home / ".dsh").mkdir(parents=True)
        (self.home / ".dsh" / "mcp_connector.json").write_text("{oops", "utf8")
        (self.home / ".dsh" / "settings.yaml").write_text(
            "mcp_servers:\n\tbad_tab: 1\n  ok_srv:\n    command: python\n    args: [broken\n",
            "utf8",
        )
        eco = clients.ecosystem_scan(home=self.home)
        self.assertEqual(eco["schema"], "mcp-center-ecosystem/v1")
        self.assertTrue(len(eco["warnings"]) >= 3)
        self.assertTrue(any(h["status"] == "parse_error" for h in eco["hooks"]))

    def test_skills_drift_and_safe_sync_only_skill_md(self):
        # Codex skill + extra script that must NOT be copied
        c_skill = self.codex_dir / "skills" / "pcb-review"
        c_skill.mkdir(parents=True)
        (c_skill / "SKILL.md").write_text("---\nname: PCB Review\ndescription: Check clearances\n---\nBody v1\n", "utf8")
        (c_skill / "evil.sh").write_text("echo do-not-copy\n", "utf8")
        # Drifted version in Claude
        cl_skill = self.home / ".claude" / "skills" / "pcb-review"
        cl_skill.mkdir(parents=True)
        (cl_skill / "SKILL.md").write_text("---\nname: PCB Review\ndescription: Check clearances\n---\nBody v2\n", "utf8")
        # Plugin skill in Antigravity
        ag_skill = self.ag_plugins / "eda-kit" / "skills" / "gerber-check"
        ag_skill.mkdir(parents=True)
        (ag_skill / "SKILL.md").write_text("---\nname: Gerber Check\ndescription: Verify fab files\n---\nSteps\n", "utf8")
        (self.home / ".agents").mkdir(parents=True)

        eco = c.action({"op": "doctor", "key": "ecosystem"})
        by_name = {s["name"]: s for s in eco["skills"]}
        self.assertTrue(by_name["pcb-review"]["drift"])
        self.assertEqual(by_name["pcb-review"]["count"], 2)
        self.assertFalse(by_name["gerber-check"]["drift"])
        self.assertEqual(by_name["gerber-check"]["sources"]["antigravity"]["origin"], "plugin:eda-kit")

        # Sync via center_migrate action=skill-sync
        res = c.action({
            "op": "migrate",
            "key": json.dumps({"action": "skill-sync", "name": "pcb-review", "from": "codex", "to": "agents", "overwrite": False}),
            "rev": self._rev(),
        })
        self.assertTrue(res["ok"])
        self.assertEqual(res["status"], "synced")
        self.assertEqual(res["target"], "~/.agents/skills/pcb-review/SKILL.md")
        self.assertTrue((self.home / ".agents" / "skills" / "pcb-review" / "SKILL.md").is_file())
        self.assertFalse((self.home / ".agents" / "skills" / "pcb-review" / "evil.sh").exists())

        # Second sync with overwrite=False must refuse overwrite
        res2 = c.action({
            "op": "migrate",
            "key": json.dumps({"action": "skill-sync", "name": "pcb-review", "from": "codex", "to": "agents", "overwrite": False}),
            "rev": self._rev(),
        })
        self.assertFalse(res2["ok"])
        self.assertEqual(res2["status"], "exists")

    def test_dsh_import_export_doctor_and_legacy_migrate_regression(self):
        # DSH mcp_connector.json
        (self.home / ".dsh").mkdir(parents=True)
        (self.home / ".dsh" / "mcp_connector.json").write_text(
            json.dumps({
                "mcpServers": {
                    "dsh_http": {"url": "https://example.org/dsh", "disabled": True},
                    "dsh_ph": {"command": "node", "args": ["${PLUGIN_ROOT}/index.js"]},
                }
            }),
            "utf8",
        )
        # Switch to Antigravity harness and import from DSH with enable_all=True
        c.action({"op": "harness", "key": "antigravity"})
        imp = c.action({
            "op": "migrate",
            "key": json.dumps({"action": "import-external", "source": "dsh", "ids": ["dsh_http", "dsh_ph"], "enable_all": True}),
            "rev": self._rev(),
        })
        self.assertEqual(imp["imported"], ["dsh_http"])
        self.assertEqual(imp["skipped"]["dsh_ph"], "has_placeholders")
        ag_doc = json.loads(self.ag_cfg.read_text("utf8"))
        self.assertEqual(ag_doc["mcpServers"]["dsh_http"]["serverUrl"], "https://example.org/dsh")
        self.assertNotIn("disabled", ag_doc["mcpServers"]["dsh_http"])

        # Export DSH template from Antigravity
        exp = c.action({
            "op": "migrate",
            "key": json.dumps({"action": "export-external", "source": "dsh"}),
            "rev": self._rev(),
        })
        self.assertEqual(exp["target"], "~/.dsh/mcp_connector.json")
        self.assertIn("dsh_http", exp["template"])

        # Reject > 50 IDs
        with self.assertRaises(ValueError):
            c.action({
                "op": "migrate",
                "key": json.dumps({"action": "import-external", "source": "dsh", "ids": [f"s{i}" for i in range(51)]}),
                "rev": self._rev(),
            })

        # Legacy center_doctor hardware branch unaffected
        with patch.object(doctor, "serial_ports", return_value=["COM9"]), patch.object(doctor, "solidworks_years", return_value=[]):
            hw = c.action({"op": "doctor", "key": "STM32 调试"})
        self.assertEqual(hw["serial_ports"], ["COM9"])

        # Legacy center_migrate scan/export unaffected
        c.action({"op": "harness", "key": "codex"})
        legacy_scan = c.action({"op": "migrate", "key": "scan", "rev": self._rev(), "target": '{"mcpServers":{"leg":{"command":"node","args":["a.js"]}}}'})
        self.assertEqual(legacy_scan["items"][0]["id"], "leg")
        legacy_exp = c.action({"op": "migrate", "key": "export", "rev": self._rev()})
        self.assertIn("mcpServers", legacy_exp["template"])

        # Confirm updater.FILES remains exact 14 entries (no new runtime modules)
        self.assertEqual(len(u.FILES), 14)
        self.assertNotIn("test_ecosystem.py", u.FILES)

    def test_review_polish_edge_cases(self):
        # 1. Zero enabled MCP on active harness -> ledger mcp_status == 'none' and is_partial == False
        res = clients.ecosystem_scan(
            home=self.home,
            active_harness="antigravity",
            current_budget={"tokens": 0, "measured": 0, "unmeasured": 0},
            codex_home=self.codex_dir,
            ag_cfg=self.ag_cfg,
            ag_plugins=self.ag_plugins,
        )
        ag_ledger = next(x for x in res["ledger"] if x["agent"] == "antigravity")
        self.assertEqual(ag_ledger["mcp_status"], "none")
        self.assertFalse(ag_ledger["is_partial"])

        # 2. YAML flow list with trailing inline comment
        self.assertEqual(clients._parse_yaml_flow_list('["--stdio", "run"] # inline note'), ["--stdio", "run"])

        # 3. Independent ANTIGRAVITY_PLUGINS dir outside AG_CFG.parent
        ext_plugins = self.home / "external_ag_plugins"
        (ext_plugins / "my-plug" / "skills" / "ext-skill").mkdir(parents=True)
        (ext_plugins / "my-plug" / "skills" / "ext-skill" / "SKILL.md").write_text("---\nname: Ext Skill\ndescription: External plugin skill\n---\n", "utf8")
        (ext_plugins / "my-plug" / "rules").mkdir(parents=True)
        (ext_plugins / "my-plug" / "rules" / "AGENTS.md").write_text("# Ext rule\n", "utf8")
        res2 = clients.ecosystem_scan(
            home=self.home,
            active_harness="codex",
            codex_home=self.codex_dir,
            ag_cfg=self.ag_cfg,
            ag_plugins=ext_plugins,
        )
        self.assertTrue(any(s["name"] == "ext-skill" for s in res2["skills"]))
        self.assertTrue(any(r["kind"] == "plugin:my-plug" for r in res2["rules"]))
        sync_ext = clients.sync_skill("ext-skill", "antigravity", "codex", home=self.home, codex_home=self.codex_dir, ag_cfg=self.ag_cfg, ag_plugins=ext_plugins)
        self.assertTrue(sync_ext["ok"])

        # 4. NTFS junction mocked refusal
        with patch.object(os.path, "isjunction", return_value=True, create=True):
            self.assertTrue(clients._has_symlink_segment(self.codex_dir / "AGENTS.md", self.codex_dir))

        # 5. Center defensively rejects import-external when source == HARNESS
        with self.assertRaises(ValueError):
            c.action({
                "op": "migrate",
                "key": json.dumps({"action": "import-external", "source": c.HARNESS, "ids": ["any_id"]}),
                "rev": self._rev(),
            })


if __name__ == "__main__":
    unittest.main()
