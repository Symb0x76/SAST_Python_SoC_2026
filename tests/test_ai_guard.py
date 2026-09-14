# -*- coding: utf-8 -*-
"""AI 输入边界（`desens/ai_guard__desens`）：只许读当前仓库的 hub。

这是整套脱敏设计的地基之一——**原始件（input/）、OCR 原文缓存（output/）、日志（logs/）
一律不许喂给 AI**。这里锁住：hub 内的路径放行，其余一律 AIInputForbidden。

注意：hub 根随"当前生效仓库"变化（`workspaces/<slug>/hub` 或仓库内 `hub/`），
所以基准取自 `guard.hub_dir()`，不写死路径。
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from desens import ai_guard__desens as guard        # noqa: E402


class TestAiInputBoundary(unittest.TestCase):
    def test_hub_dir_exists_and_is_path(self):
        hub = guard.hub_dir()
        self.assertIsInstance(hub, Path)
        self.assertTrue(str(hub))

    def test_inside_hub_allowed(self):
        hub = guard.hub_dir()
        self.assertTrue(guard.is_hub_path(hub / "some_doc.json"))
        self.assertTrue(guard.is_hub_path(hub / "sub" / "deep" / "x.json"))

    def test_outside_hub_forbidden(self):
        for rel in ("input", "output", "logs", "workspaces", ".env"):
            p = ROOT / rel / "x.json"
            with self.subTest(rel=rel):
                self.assertFalse(guard.is_hub_path(p))

    def test_require_hub_file_raises_for_original_files(self):
        with self.assertRaises(guard.AIInputForbidden):
            guard.require_hub_file(ROOT / "input" / "原始件.pdf")

    def test_require_hub_dir_raises_outside_hub(self):
        with self.assertRaises(guard.AIInputForbidden):
            guard.require_hub_dir(ROOT / "output")

    def test_require_hub_file_missing_gives_filenotfound(self):
        """路径在 hub 内但文件不存在 → FileNotFoundError（不是放行）。"""
        hub = guard.hub_dir()
        hub.mkdir(parents=True, exist_ok=True)
        with self.assertRaises(FileNotFoundError):
            guard.require_hub_file(hub / "__definitely_not_here__.json")


if __name__ == "__main__":
    unittest.main()
