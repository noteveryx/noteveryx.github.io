#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
软考（中项）系统集成项目管理工程师 · 错题本聚合与回炉调度

用途：
  1. 扫描每日学习文档中的「## 错题记录」区块，聚合为总控台错题本
  2. 按五类错因统计分布，定位真正的薄弱环节
  3. 输出「需回炉清单」，并计算每条错题的复习到期日（1/3/7/14/30 天间隔）

约定（每日文档末尾固定区块，缺失视为该日无错题）：
    ## 错题记录
    | 题号 | 我的答案 | 正确答案 | 错因 | 关联知识点 | 复盘日期 |
    |------|---------|---------|------|-----------|---------|
    | 3 | B | C | 概念混淆 | 新基建三方面归属 | 2026-12-05 |

错因只允许五类：概念混淆 / 细节忽略 / 公式不会 / 审题失误 / 完全不会

用法：
    python3 scripts/ruankao_wrongbook.py             # 统计 + 回炉清单
    python3 scripts/ruankao_wrongbook.py --update    # 同时回写总控台错题本与进度台账
    python3 scripts/ruankao_wrongbook.py --json      # JSON 输出
"""

import os
import re
import json
import sys
from datetime import date, datetime, timedelta
from collections import Counter, defaultdict

KB_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TARGET_DIR = os.path.join(
    KB_ROOT, "docs", "软考", "（中级）系统集成项目管理工程师"
)
CONTROL_FILE = os.path.join(TARGET_DIR, "00-备考总控台.md")

REASONS = ["概念混淆", "细节忽略", "公式不会", "审题失误", "完全不会"]

# 复习间隔（天）：错因不同，回炉节奏不同
REVIEW_INTERVALS = {
    "完全不会": [1, 3, 7, 14, 30],
    "公式不会": [1, 2, 5, 10],
    "概念混淆": [2, 5, 14],
    "细节忽略": [3, 10],
    "审题失误": [7],
}

ROW_RE = re.compile(
    r"^\|\s*([^|]+?)\s*\|\s*([^|]*?)\s*\|\s*([^|]*?)\s*\|\s*([^|]*?)\s*\|"
    r"\s*([^|]*?)\s*\|\s*([^|]*?)\s*\|\s*([^|]*?)\s*\|\s*$"
)


def chapter_of(body):
    """从文档正文推断所属章节。

    优先取「## 今日主题」行中的章节标注；模考文档没有该区块，
    退回从「## 错题登记」表格上方的说明行、或正文首个「第N章」提取。
    """
    m = re.search(r"^## 今日主题\s*\n+(.+)$", body, re.M)
    if m:
        line = m.group(1)
        mc = re.search(r"第(\d+)章\s*([^—\-—、，,\s]{2,12})", line)
        if mc:
            return "第%s章 %s" % (mc.group(1), mc.group(2).strip())
        mc = re.search(r"第(\d+)章", line)
        if mc:
            return "第%s章" % mc.group(1)

    # 模考文档兜底：取正文中最先出现的「第N章 名称」
    mc = re.search(r"第(\d+)章\s*([一-龥A-Za-z]{2,12})", body)
    if mc:
        return "第%s章 %s" % (mc.group(1), mc.group(2).strip())
    mc = re.search(r"第(\d+)章", body)
    if mc:
        return "第%s章" % mc.group(1)
    return ""


ERROR_SECTIONS = ("错题记录", "错题登记")


def iter_doc_files():
    """遍历主目录与「模考/」子目录下的日更 / 模考文档。

    模考文件命名为 YYYY-MM-DD-第N周模考.md，需一并采集，
    否则模考产生的错题永远不会进入回炉调度。
    """
    if not os.path.isdir(TARGET_DIR):
        return
    for fn in sorted(os.listdir(TARGET_DIR)):
        if fn.endswith(".md"):
            yield os.path.join(TARGET_DIR, fn), fn
    mock_dir = os.path.join(TARGET_DIR, "模考")
    if os.path.isdir(mock_dir):
        for fn in sorted(os.listdir(mock_dir)):
            if fn.endswith(".md"):
                yield os.path.join(mock_dir, fn), "模考/" + fn


def load_records():
    """读取所有日更 / 模考文档的「## 错题记录」或「## 错题登记」区块。

    返回 [(日期, 文件名, 章节, 行记录)]
    """
    records = []
    for path, fn in iter_doc_files():
        base = os.path.basename(path)
        m = re.match(r"(\d{4}-\d{2}-\d{2})", base)
        if not m:
            continue
        with open(path, encoding="utf-8") as fp:
            body = fp.read()
        chap = chapter_of(body)
        # 定位「## 错题记录」/「## 错题登记」到下一个二级标题
        seg = None
        for name in ERROR_SECTIONS:
            seg = re.search(
                r"^## %s\s*\n(.*?)(?=^## |\Z)" % name, body, re.M | re.S
            )
            if seg:
                break
        if not seg:
            continue
        d = m.group(1)
        for line in seg.group(1).split("\n"):
            if not line.strip().startswith("|"):
                continue
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) < 6:
                continue
            if cells[0] in ("题号", "------") or set(cells[0]) <= set("-: "):
                continue
            if not cells[0]:
                continue
            records.append((d, fn, chap, cells))
    return records


def normalize(records):
    """标准化为字典列表，并校验错因"""
    out = []
    for d, fn, chap, cells in records:
        qno, mine, right, reason, point, review = (cells + [""] * 6)[:6]
        if reason not in REASONS:
            reason = "完全不会"  # 未按约定填写时归入最保守类别
        out.append({
            "date": d, "file": fn, "chapter": chap, "qno": qno, "mine": mine,
            "right": right, "reason": reason, "point": point, "review": review,
        })
    return out


def due_items(recs, today=None):
    """计算到期需回炉的错题"""
    today = today or date.today()
    due = []
    for r in recs:
        try:
            base = datetime.strptime(r["date"], "%Y-%m-%d").date()
        except ValueError:
            continue
        intervals = REVIEW_INTERVALS.get(r["reason"], [1, 3, 7])
        stages = [base + timedelta(days=x) for x in intervals]
        if any(s <= today for s in stages):
            last = max(s for s in stages if s <= today)
            overdue = (today - last).days
            due.append((r, last, overdue))
    return due


def report(recs):
    print("=" * 78)
    print("软考（中项）· 错题本聚合与回炉调度")
    print("生成时间：%s" % date.today().isoformat())
    print("=" * 78)
    if not recs:
        print("\n尚未采集到错题记录。")
        print("提示：每日学习文档末尾需包含「## 错题记录」区块，格式见脚本头部注释。")
        return
    total = len(recs)
    by_reason = Counter(r["reason"] for r in recs)
    by_date = defaultdict(int)
    for r in recs:
        by_date[r["date"]] += 1

    print("\n【总量】累计错题 %d 条，覆盖 %d 个学习日" % (total, len(by_date)))
    print("\n【错因分布】")
    for reason in REASONS:
        cnt = by_reason.get(reason, 0)
        pct = cnt * 100.0 / total if total else 0
        bar = "█" * int(pct / 5)
        print("  %-6s %3d 条  %5.1f%%  %s" % (reason, cnt, pct, bar))
    print("\n【错因处置建议】")
    for reason in REASONS:
        cnt = by_reason.get(reason, 0)
        if cnt == 0:
            continue
        if reason == "完全不会":
            act = "必须回炉重读该知识点，并按 1/3/7/14/30 天间隔重复，直到连续两次做对"
        elif reason == "公式不会":
            act = "必须重做计算专项，把公式代入过程写一遍再核对"
        elif reason == "概念混淆":
            act = "回看该知识点，做成对比表（与易混概念逐项对照）"
        elif reason == "细节忽略":
            act = "重看限定语与关键词，练习圈出限定词的习惯"
        else:
            act = "训练审题：先圈出问题动词（判断/选择/计算/说明）与问数"
        print("  · %s（%d 条）：%s" % (reason, cnt, act))

    print("\n【近 7 日错题量】")
    recent = sorted(by_date.items())[-7:]
    for d, c in recent:
        print("  %s  %d 条" % (d, c))

    due = due_items(recs)
    print("\n【当前到期需回炉】共 %d 条" % len(due))
    if due:
        by_point = defaultdict(list)
        for r, last, od in due:
            by_point[r["point"]].append((r, od))
        for point, items in sorted(by_point.items(), key=lambda x: -len(x[1])):
            print("  · %s（%d 条）" % (point or "(未标注知识点)", len(items)))
            for r, od in items:
                print("      %s 第%s题  错因=%s  我的%s→正确%s  已逾期%d天"
                      % (r["date"], r["qno"], r["reason"], r["mine"], r["right"], od))
    else:
        print("  （无到期项）")


def build_tables(recs):
    """生成总控台错题本表格与进度台账行"""
    lines = []
    for r in recs:
        lines.append("| %s | %s | %s | %s | %s | %s | %s | %s |" % (
            r["date"], r.get("chapter", ""), r["qno"], r["mine"], r["right"],
            r["reason"], r["point"], r["review"] or "-"))
    return "\n".join(lines)


def update_control(recs):
    """回写总控台的错题本与错因统计"""
    if not os.path.exists(CONTROL_FILE):
        print("总控台不存在，跳过回写")
        return
    with open(CONTROL_FILE, encoding="utf-8") as fp:
        content = fp.read()

    total = len(recs)
    by_reason = Counter(r["reason"] for r in recs)
    stat_lines = []
    for reason in REASONS:
        cnt = by_reason.get(reason, 0)
        pct = cnt * 100.0 / total if total else 0.0
        stat_lines.append("| %s | %d | %.1f%% |" % (reason, cnt, pct))
    stat_table = "\n".join(stat_lines)

    # 回写错题本表格主体
    row_pat = re.compile(
        r"(\| 日期 \| 章节 \| 错题号 \| 我的答案 \| 正确答案 \| 错因 \| 关联知识点 \| 复盘日期 \|\n"
        r"\|[-|]+\|\n)"
    )
    m = row_pat.search(content)
    if m:
        start = m.end()
        end = start
        while end < len(content):
            nl = content.find("\n", end)
            if nl == -1:
                break
            line = content[end:nl]
            if not line.startswith("|"):
                break
            end = nl + 1
        body = build_tables(recs) if recs else ""
        content = content[:start] + body + "\n" + content[end:]

    # 回写错因统计表
    stat_pat = re.compile(
        r"(### 错因统计（自动统计，勿手改）\n\n\| 错因 \| 条数 \| 占比 \|\n"
        r"\|[-|]+\|\n)(?:\|.*\n)*"
    )
    ms = stat_pat.search(content)
    if ms:
        content = content[:ms.end(1)] + stat_table + "\n" + content[ms.end():]
    else:
        # 首次创建统计表，插在「### 错因分类」之前
        anchor = "### 错因分类（只允许这五类，便于统计）"
        block = ("### 错因统计（自动统计，勿手改）\n\n"
                 "| 错因 | 条数 | 占比 |\n|------|------|------|\n"
                 + stat_table + "\n\n")
        if anchor in content:
            content = content.replace(anchor, block + anchor, 1)

    with open(CONTROL_FILE, "w", encoding="utf-8") as fp:
        fp.write(content)
    print("已回写总控台：错题本 %d 条 + 错因统计" % total)


def main():
    recs = normalize(load_records())
    if "--json" in sys.argv:
        print(json.dumps({
            "total": len(recs),
            "by_reason": dict(Counter(r["reason"] for r in recs)),
            "due": [
                {"date": r["date"], "qno": r["qno"], "reason": r["reason"],
                 "point": r["point"], "overdue_days": od}
                for r, last, od in due_items(recs)
            ],
            "records": recs,
        }, ensure_ascii=False, indent=2))
    else:
        report(recs)
    if "--update" in sys.argv:
        update_control(recs)


if __name__ == "__main__":
    main()
