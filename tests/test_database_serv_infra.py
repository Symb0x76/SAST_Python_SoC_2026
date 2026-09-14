# -*- coding: utf-8 -*-
"""建库口令的注入与护栏（`infra/database_serv__infra.render_init_sql`）。

背景：`init_db.sql` 是**入库文件**，里面只有 `__APP_DB_PASS__` 占位符，
真口令只存在 `.env`（被 .gitignore 挡住）。这里锁住三条：
  1. 占位符会被替换，且单引号被正确转义（SQL 注入面）；
  2. 口令为空 → 直接报错（不许静默建出空口令角色）；
  3. 口令还是 `.env.example` 的 `your_…` 占位符 → 报错（不许把占位符当真口令）。
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from infra import database_serv__infra as db        # noqa: E402

SQL = "DO $$ BEGIN EXECUTE format('CREATE ROLE r PASSWORD %L', '__APP_DB_PASS__'); END $$;"


class TestRenderInitSql(unittest.TestCase):
    def test_injects_password(self):
        out = db.render_init_sql(SQL, password="s3cret-value")
        self.assertNotIn(db.INIT_SQL_PASSWORD_TOKEN, out)
        self.assertIn("s3cret-value", out)

    def test_escapes_single_quote(self):
        out = db.render_init_sql(SQL, password="a'b")
        self.assertIn("a''b", out)              # SQL 字面量里的单引号要成对
        self.assertNotIn("a'b", out)

    def test_empty_password_rejected(self):
        for bad in ("", "   ", "\t"):
            with self.assertRaises(RuntimeError):
                db.render_init_sql(SQL, password=bad)

    def test_template_placeholder_rejected(self):
        for bad in ("your_app_db_password_here", "YOUR_DB_PASS", "changeme", "password"):
            with self.assertRaises(RuntimeError):
                db.render_init_sql(SQL, password=bad)

    def test_real_init_db_sql_uses_placeholder(self):
        """真文件里必须是占位符——防止有人又把明文口令写回去。"""
        text = (ROOT / "init_db.sql").read_text(encoding="utf-8")
        self.assertIn(db.INIT_SQL_PASSWORD_TOKEN, text)

    def test_no_fallback_password_in_config(self):
        """`APP_DB_CONFIG` 不许有兜底口令（曾经写死过本机真口令）。"""
        self.assertEqual(db.APP_DB_CONFIG.get("password") or "",
                         __import__("os").getenv("APP_DB_PASS", "").strip())


if __name__ == "__main__":
    unittest.main()
