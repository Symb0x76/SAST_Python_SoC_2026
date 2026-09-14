# -*- coding: utf-8 -*-
"""项目体检自己的回归测试（`infra/project_audit__infra`）。

它盯三件事，也正是本仓库踩过的坑：
  1. **目录结构**——模块都该在 `<层>/` 下，根目录不许再堆 .py；
  2. **凭据泄露**——`.env` 里的真口令/真密钥不许出现在任何入库（git 跟踪）文件里；
  3. **.gitignore 漏项**——`.env`、hub/、input/、output/、logs/、workspaces/、密钥、AGENTS.md。
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from infra import project_audit__infra as audit        # noqa: E402


class TestProjectStructure(unittest.TestCase):
    def test_layer_dirs_have_modules(self):
        mods = audit.layer_modules()
        self.assertGreaterEqual(len(mods), 50, "层包里应当有 50+ 个模块")
        for fname in mods:
            self.assertTrue(fname.endswith(".py"))

    def test_no_stray_modules_at_root(self):
        stray = sorted(p.name for p in ROOT.glob("*.py"))
        self.assertEqual(stray, [], f"根目录不该再有模块 .py：{stray}")

    def test_every_module_suffix_matches_its_layer(self):
        bad = []
        for layer in audit.LAYER_DIRS:
            for p in (ROOT / layer).glob("*.py"):
                if p.name == "__init__.py":
                    continue
                want = audit.SUFFIX_EXCEPTIONS.get(p.stem)
                ok = (want == layer) if want else p.stem.endswith("__" + layer)
                if not ok:
                    bad.append(f"{layer}/{p.name}")
        self.assertEqual(bad, [], f"这些模块的命名后缀与所在层不符：{bad}")

    def test_gitignore_covers_sensitive_paths(self):
        patterns = audit.gitignore_lines()
        for item in (".env", "hub/", "input/", "output/", "logs/", "workspaces/",
                     "hub_encryption.key", "AGENTS.md"):
            with self.subTest(item=item):
                self.assertIn(item, audit.MUST_IGNORE)
                self.assertTrue(audit.ignored_by_gitignore(item, patterns),
                                f"{item} 应当被 .gitignore 挡住")


class TestCredentialScan(unittest.TestCase):
    def test_no_secret_leaks_in_tracked_files(self):
        leaks = audit.secret_leaks()
        self.assertEqual(leaks, [], f"入库文件里出现了真口令/硬编码口令：{leaks}")

    def test_secret_keys_cover_all_chains(self):
        for key in ("APP_DB_PASS", "POSTGRES_ADMIN_PASSWORD", "AI_API_KEY",
                    "CHAT_AI_API_KEY", "EDGE_AI_API_KEY", "GRAPH_AI_API_KEY"):
            with self.subTest(key=key):
                self.assertIn(key, audit.SECRET_KEYS)

    def test_placeholder_values_are_not_treated_as_secrets(self):
        """`your_…` 这类模板占位符不该被当成真值（否则文档里到处误报）。"""
        for placeholder in ("your_app_db_password_here", "postgres", "changeme", "short"):
            with self.subTest(v=placeholder):
                self.assertFalse(audit._looks_like_secret(placeholder))


class TestAuditReport(unittest.TestCase):
    def test_report_is_clean(self):
        res = audit.report()
        self.assertEqual(res["empty_files"], [])
        self.assertEqual(res["root_stray_py"], [])
        self.assertEqual(res["mislayered"], [])
        self.assertEqual(res["secret_leaks"], [])
        self.assertEqual(res["gitignore"]["missing"], [])

    def test_report_is_json_serializable(self):
        import json
        json.dumps(audit.report(), ensure_ascii=False)


if __name__ == "__main__":
    unittest.main()
