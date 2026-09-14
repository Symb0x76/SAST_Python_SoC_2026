# -*- coding: utf-8 -*-
"""单元测试包。

只测**不依赖数据库、不跑 OCR**的纯逻辑（AGENTS §1.1：我自己不跑 OCR）：

    .\.venv\Scripts\python.exe -m unittest discover -s tests -t . -v

覆盖：
  · infra/proc__infra.py          控制台占用问题（黑框）
  · infra/database_serv__infra.py 建库口令的占位符注入与护栏
  · infra/project_audit__infra.py 目录结构检查 + 凭据泄露扫描（脱敏）
  · ai/query_planner__ai.py       需求判断的"规则快路覆盖度闸"
  · desens/contract_rules__desens.py 合同判定口径（防止杂糅）
  · desens/ai_guard__desens.py    AI 输入边界（只许读 hub）
"""
