# -*- coding: utf-8 -*-
"""`infra/proc__infra`：子进程静默封装。

为什么值得测：GUI（pythonw）下若直接 `subprocess.run`，Windows 会给控制台子进程
新建一个黑窗口并抢焦点（2026-09-15 实测：monitor 每 3 秒一个）。这里锁住"包装一定
带上 CREATE_NO_WINDOW"这件事，避免以后有人改回去。
"""
from __future__ import annotations

import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from infra import proc__infra as proc        # noqa: E402


class TestSilentSubprocess(unittest.TestCase):
    def test_no_window_constant_matches_platform(self):
        if sys.platform == "win32":
            self.assertEqual(proc.NO_WINDOW, 0x08000000)      # CREATE_NO_WINDOW
        else:
            self.assertEqual(proc.NO_WINDOW, 0)

    def test_run_adds_creationflags(self):
        with mock.patch("subprocess.run", return_value="sentinel") as m:
            self.assertEqual(proc.run(["echo", "x"], capture_output=True), "sentinel")
        kwargs = m.call_args.kwargs
        if proc.NO_WINDOW:
            self.assertEqual(kwargs.get("creationflags"), proc.NO_WINDOW)
        else:
            self.assertNotIn("creationflags", kwargs)
        self.assertTrue(kwargs.get("capture_output"))

    def test_run_respects_explicit_creationflags(self):
        with mock.patch("subprocess.run", return_value=None) as m:
            proc.run(["echo"], creationflags=0)
        self.assertEqual(m.call_args.kwargs.get("creationflags"), 0)

    def test_popen_and_helpers_are_wrapped(self):
        for name in ("popen", "check_output", "call"):
            fn = getattr(proc, name)
            target = {"popen": "subprocess.Popen", "check_output": "subprocess.check_output",
                      "call": "subprocess.call"}[name]
            with mock.patch(target, return_value=None) as m:
                fn(["echo"])
            if proc.NO_WINDOW:
                self.assertEqual(m.call_args.kwargs.get("creationflags"), proc.NO_WINDOW,
                                 f"{name} 没有带上 CREATE_NO_WINDOW")

    def test_real_run_still_works(self):
        """真跑一次：确认包装没把 stdio 弄坏（capture_output 仍能拿到 stdout）。"""
        r = proc.run([sys.executable, "-c", "print('ok')"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0)
        self.assertEqual((r.stdout or "").strip(), "ok")


if __name__ == "__main__":
    unittest.main()
