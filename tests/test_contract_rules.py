# -*- coding: utf-8 -*-
"""合同判定口径（`desens/contract_rules__desens.is_contract_doc`）。

口径（业务定的，别随手改）：**文件类型必须是 PDF/Word**，且
**文件名含"合同/协议"** 或 **标题区有以"合同/协议(书)"结尾的标题行**。
后面这条"必须以该字样结尾"是为了不让"合同金额 / 合同编号"这类**栏目**被判成合同。
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from desens import contract_rules__desens as cr        # noqa: E402


class TestIsContractDoc(unittest.TestCase):
    def test_filename_hit_pdf(self):
        v = cr.is_contract_doc("施工合同.pdf", [])
        self.assertTrue(v.passed)
        self.assertEqual(v.hit_in, "filename")
        self.assertTrue(v.in_scope)

    def test_filename_hit_docx(self):
        v = cr.is_contract_doc("某某协议书.docx", [])
        self.assertTrue(v.passed)
        self.assertIn(v.hit_token, ("合同", "协议", "协议书"))

    def test_title_line_hit(self):
        v = cr.is_contract_doc("扫描件_001.pdf", ["建设工程施工合同"])
        self.assertTrue(v.passed)
        self.assertEqual(v.hit_in, "title")

    def test_label_line_is_not_a_title(self):
        """「合同金额：100 万」是栏目，不是标题 → 不算合同。"""
        v = cr.is_contract_doc("扫描件_001.pdf", ["合同金额：100 万"])
        self.assertFalse(v.passed)
        self.assertEqual(v.hit_in, "")

    def test_non_pdf_word_out_of_scope(self):
        for name in ("合同金额.xlsx", "往来明细.xlsx", "清单.csv"):
            with self.subTest(name=name):
                v = cr.is_contract_doc(name, [])
                self.assertFalse(v.passed, f"{name} 不是 PDF/Word，不该判成合同")
                self.assertFalse(v.in_scope)

    def test_irrelevant_pdf_is_not_contract(self):
        v = cr.is_contract_doc("会议纪要.pdf", ["本次会议讨论了工期问题"])
        self.assertFalse(v.passed)
        self.assertTrue(v.in_scope)          # 类型在范围内，但名字/标题没命中
        self.assertTrue(v.reasons)

    def test_empty_name_rejected(self):
        v = cr.is_contract_doc(None, [])
        self.assertFalse(v.passed)
        self.assertTrue(v.reasons)

    def test_verdict_is_serializable(self):
        d = cr.is_contract_doc("施工合同.pdf", []).to_dict()
        self.assertIsInstance(d, dict)
        self.assertIsInstance(d["tokens"], list)


if __name__ == "__main__":
    unittest.main()
