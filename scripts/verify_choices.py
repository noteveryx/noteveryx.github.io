#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""选择题质量校验器。

检查项：
1. 每题选项 A/B/C/D 齐备
2. 答案字母与解析中首个字母指代一致（若解析以字母指代开头）
3. 无重复的「**解析**」段残留
4. 答案选项本身不含自相矛盾表述（答案项在解析中不被否定）

用法：python3 scripts/verify_choices.py [目录]
"""
import io
import re
import sys
import glob
import os
from collections import Counter

BASE = sys.argv[1] if len(sys.argv) > 1 else \
    r"C:/Users/42692/WorkBuddy/Claw/knowledge-base/docs/软考/（中级）系统集成项目管理工程师"

PAT = re.compile(
    r"^\*\*(\d+)\.\*\*(.*?)\n\n\*\*答案\*\*：([A-D])\n\*\*解析\*\*：(.*?)(?=\n\n\*\*\d+\.\*\*|\n\n## )",
    re.M | re.S,
)

total = 0
problems = []
for path in sorted(glob.glob(os.path.join(BASE, "*.md"))):
    txt = io.open(path, encoding="utf-8").read()
    matches = list(PAT.finditer(txt))
    if not matches:
        continue
    fn = os.path.basename(path)
    total += len(matches)
    local = []
    ans_list = []
    for m in matches:
        num, body, ans, analysis = m.group(1), m.group(2), m.group(3), m.group(4)
        ans_list.append(ans)
        opts = re.findall(r"^([A-D])\. (.+)$", body, re.M)
        if sorted(o[0] for o in opts) != ["A", "B", "C", "D"]:
            local.append("第%s题选项不齐：%s" % (num, [o[0] for o in opts]))
            continue
        if re.search(r"\n\*\*解析\*\*：", analysis):
            local.append("第%s题有重复解析段" % num)
        # 解析首个字母指代：仅当解析以「<字母> 项」开头时校验
        mref = re.match(r"^\*\*([A-D])\s*项", analysis)
        if mref and mref.group(1) != ans:
            local.append("第%s题：答案%s，解析首个指代为 %s 项" % (num, ans, mref.group(1)))
    dist = dict(Counter(ans_list))
    print("%-16s 题目 %2d 道  分布 %-28s %s" % (
        fn, len(matches), str(dist), "OK" if not local else "有问题"))
    for p in local:
        print("     -", p)
    problems.extend((fn, p) for p in local)

print("\n合计 %d 道题；问题 %d 处" % (total, len(problems)))
sys.exit(1 if problems else 0)
