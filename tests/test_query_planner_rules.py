# -*- coding: utf-8 -*-
"""需求判断的"规则快路覆盖度闸"（`ai/query_planner__ai.route_by_rules`）。

实测教训（AGENTS §6.3）：早先"看到『多少』就直答"，17 个刁钻问句里 13 个被误判成
计数题，回了一个口径完全不同的数字。现在的判据是——把问句按闭合词表切分，
**词表外还有字（条件/分析/第二诉求/标点分句）就一律交 AI**。

这些用例就是那条教训的回归测试：干净问句能直答，刁钻问句必须返回 None。
"""
from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ai import query_planner__ai as qp        # noqa: E402

# 完全落在词表内 → 规则可以直答（0 token）
CLEAN = {
    "库里有多少份文件": "count_docs",
    "有多少份合同？": "count_docs",
    "有哪些文件？": "list_docs",
    "仓库里有什么": "overview",
    "有多少条事实？": "count_facts",
    "图里有多少条边？": "count_edges",
}

# 带条件/分析/第二诉求 → 必须交 AI（返回 None）
TRICKY = [
    "去年签的合同有多少份？",
    "金额超过10万的合同有多少份？",
    "一共有多少份文件，顺便分析一下风险",
    "有多少份合同还没入账",
    "这些文件的付款进度怎么样了",
]


class TestRuleCoverageGate(unittest.TestCase):
    def setUp(self):
        # 这两个开关默认是开的；显式设一遍，免得测试受本机 .env 影响
        self._env = mock.patch.dict(os.environ,
                                    {"QUERY_PLANNER": "1", "QUERY_PLANNER_RULES": "1"})
        self._env.start()
        self.addCleanup(self._env.stop)

    def test_clean_questions_route_to_expected_action(self):
        for q, action in CLEAN.items():
            with self.subTest(q=q):
                got = qp.route_by_rules(q)
                self.assertIsNotNone(got, f"干净问句应当能直答：{q}")
                self.assertEqual(got["action"], action)
                self.assertEqual(got["source"], "rule")

    def test_residue_empty_for_clean_questions(self):
        for q in CLEAN:
            with self.subTest(q=q):
                self.assertEqual(qp._residue(q), "", f"干净问句不该有词表外残留：{q}")

    def test_tricky_questions_go_to_ai(self):
        for q in TRICKY:
            with self.subTest(q=q):
                self.assertIsNone(qp.route_by_rules(q),
                                  f"带条件/第二诉求的问句必须交 AI，不许直答：{q}")
                self.assertNotEqual(qp._residue(q), "", f"应当能看出残留：{q}")

    def test_rules_can_be_forced_off(self):
        with mock.patch.dict(os.environ, {"QUERY_PLANNER_RULES": "0"}):
            self.assertTrue(qp.rules_forced_off())
            self.assertIsNone(qp.route_by_rules("库里有多少份文件"))

    def test_unsupported_conditions_are_detected(self):
        """执行器守门用的词表：带这些条件的问句不能被当成"全量数字"回答。"""
        for q in ("去年签的合同有多少份", "金额大于10万的发票", "未入账的合同有几份"):
            with self.subTest(q=q):
                self.assertTrue(qp._unsupported_condition(q), f"应当识别出不支持的条件：{q}")
        self.assertEqual(qp._unsupported_condition("库里有多少份文件"), "")


if __name__ == "__main__":
    unittest.main()
