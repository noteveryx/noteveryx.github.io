#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
软考（中项）系统集成项目管理工程师 · 考纲覆盖度追踪

用途：统计 18 章官方教材考纲在本地资料中的覆盖情况，
      输出「覆盖篇数 / 最新日期 / 缺口判定」，作为每日排课依据。

官方依据：清华大学出版社《系统集成项目管理工程师教程》（第4版，依据2023年审定考纲）
        http://tup.com.cn/bookscenter/bookbrief?id=10316401

用法：
    python scripts/ruankao_coverage.py            # 输出表格
    python scripts/ruankao_coverage.py --json     # 输出 JSON（供自动化任务读取）
    python scripts/ruankao_coverage.py --update   # 同时回写总控台的覆盖矩阵
"""

import os
import re
import json
import sys
import time
from datetime import date

KB_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TARGET_DIR = os.path.join(
    KB_ROOT, "docs", "软考", "（中级）系统集成项目管理工程师"
)
CONTROL_FILE = os.path.join(TARGET_DIR, "00-备考总控台.md")

# 官方 18 章。每章给出判别关键词（命中任一即认为该篇覆盖该章）
CHAPTERS = [
    ("第1章", "信息化发展", [
        "信息化发展", "数字中国", "数字政府", "数字经济", "数字社会",
        "数字生态", "元宇宙", "新型基础设施", "新基建", "工业互联网",
        "两化融合", "数字化转型", "信息化体系",
    ]),
    ("第2章", "信息技术发展", [
        "信息技术发展", "新一代信息技术", "物联网", "云计算", "大数据",
        "区块链", "人工智能", "虚拟现实", "计算机网络", "存储和数据库",
        "OSI", "TCP/IP", "DAS", "NAS", "SAN",
    ]),
    ("第3章", "信息技术服务", [
        "信息技术服务", "IT服务", "ITIL", "ITSS", "服务标准化",
        "服务质量", "服务生命周期", "服务集成", "IT审计", "IT治理",
    ]),
    ("第4章", "信息系统架构", [
        "信息系统架构", "架构模式", "云原生", "容器", "编排",
        "应用架构", "数据架构", "技术架构", "网络架构", "安全架构",
        "微服务", "服务化",
    ]),
    ("第5章", "软件工程", [
        "软件工程", "需求分析", "需求规格", "软件设计", "软件测试",
        "软件维护", "软件实现", "软件部署", "软件交付", "持续交付",
        "持续部署", "过程能力成熟度", "CMMI", "UML", "设计模式",
        "软件复用", "构件",
    ]),
    ("第6章", "数据工程", [
        "数据工程", "数据治理", "数据标准", "数据质量", "数据分级",
        "数据分类", "数据模型", "数据建模", "元数据", "数据仓库",
        "数据资产", "数据采集", "数据预处理", "数据容灾", "数据脱敏",
        "数据可视化",
    ]),
    ("第7章", "软硬件系统集成", [
        "软硬件系统集成", "系统集成基础", "弱电工程", "数据中心集成",
        "机柜集成", "服务器集成", "存储集成", "软件集成", "基础软件集成",
        "应用软件集成", "业务应用集成", "综合布线",
    ]),
    ("第8章", "信息安全工程", [
        "信息安全工程", "信息安全", "等级保护", "等保", "密码应用",
        "国密", "PKI", "应急响应", "灾难恢复", "RTO", "RPO",
        "ISSE", "安全服务", "WPDRRC", "安全架构",
    ]),
    ("第9章", "项目管理概论", [
        "项目管理概论", "PMBOK", "项目经理角色", "项目生命周期",
        "项目组织", "项目集", "项目组合", "PMO", "绩效域",
        "项目基本要素", "项目阶段",
    ]),
    ("第10章", "启动过程组", [
        "启动过程组", "制定项目章程", "项目章程", "识别干系人",
        "立项管理", "可行性研究",
    ]),
    ("第11章", "规划过程组", [
        "规划过程组", "规划范围管理", "规划进度管理", "规划成本管理",
        "规划质量管理", "规划沟通管理", "规划风险管理", "规划采购管理",
        "收集需求", "定义范围", "创建WBS", "创建工作分解结构",
        "估算活动", "制订进度计划", "制定预算", "规划资源管理",
        "干系人参与规划",
    ]),
    ("第12章", "执行过程组", [
        "执行过程组", "指导与管理项目工作", "管理项目团队",
        "管理团队", "实施采购", "实施质量保证", "管理干系人参与",
        "实施风险应对", "实施质量控制",
    ]),
    ("第13章", "监控过程组", [
        "监控过程组", "监控项目工作", "整体变更控制", "实施整体变更控制",
        "控制进度", "控制成本", "控制质量", "控制范围",
        "实施定量风险", "实施定性风险", "监控风险", "挣值",
        "绩效报告", "绩效基准",
    ]),
    ("第14章", "收尾过程组", [
        "收尾过程组", "结束项目或阶段", "行政收尾", "合同收尾",
        "项目收尾", "经验教训", "项目后评价", "项目移交",
    ]),
    ("第15章", "组织保障", [
        "组织保障", "配置管理", "变更管理", "文档管理", "信息管理",
        "版本管理", "配置库", "配置基线", "组织过程资产",
    ]),
    ("第16章", "监理基础知识", [
        "监理基础知识", "监理", "总监理工程师", "监理规划",
        "监理实施细则", "监理单位", "监理机构",
    ]),
    ("第17章", "法律法规和标准规范", [
        "法律法规", "著作权法", "招标投标法", "政府采购法", "标准化",
        "标准规范", "专利法", "商标法", "民法典", "信息系统集成资质",
    ]),
    ("第18章", "职业道德规范", [
        "职业道德", "爱岗敬业", "诚实守信", "办事公道", "服务群众",
        "奉献社会", "道德修养", "职业行为准则",
    ]),
]

# 明显超纲、应排除在覆盖统计外的信号词
OUT_OF_SCOPE = [
    "智能建筑", "楼宇智能化", "IBMS", "点位表", "软件规模度量",
    "功能点分析", "COCOMO", "内部结算", "共享服务计价",
]


SPECIAL_RE = re.compile(r"^(\d{2})-专项突破-第(\d+)章")
SECTION_RE = re.compile(r"^#{3,4}\s+(.+?)\s*$", re.M)


def load_docs():
    """读取所有日更文档与专项突破卷。

    返回 [(日期, 文件名, 正文, 章节归属或None)]：
    - 日更文档：日期取文件名，章节归属由关键词判定
    - 专项突破卷：文件名形如 03-专项突破-第4章xxx.md，日期取文件 mtime，章节归属直接由文件名指定
    - 00-总控台：排除
    """
    docs = []
    if not os.path.isdir(TARGET_DIR):
        return docs
    for fn in os.listdir(TARGET_DIR):
        if not fn.endswith(".md"):
            continue
        if fn.startswith("00-"):  # 备考总控台属管理文件，不计入覆盖
            continue
        path = os.path.join(TARGET_DIR, fn)
        with open(path, encoding="utf-8") as fp:
            body = fp.read()
        m = re.match(r"(\d{4}-\d{2}-\d{2})", fn)
        if m:
            docs.append((m.group(1), fn, body, None))
            continue
        ms = SPECIAL_RE.match(fn)
        if ms:
            chap = "第%s章" % ms.group(2)
            mtime = os.path.getmtime(path)
            stamp = time.strftime("%Y-%m-%d", time.localtime(mtime))
            docs.append((stamp, fn, body, chap))
    docs.sort()
    return docs


def chapter_hits(body, keywords):
    """返回某章关键词在正文中的命中数。"""
    return sum(1 for k in keywords if k in body)


def is_scope_dominated(body, keywords):
    """判断该篇是否由超纲内容主导。

    旧逻辑是「正文出现任一超纲词就整篇排除」，导致 12-03 这类
    正文顺带提到「智能建筑」的考纲篇被误杀，排课会重复排同一章。
    现改为：超纲词命中数 ≥ 2 倍考纲命中数且考纲命中 < 5，才认定为主导。
    """
    oos_hits = sum(1 for o in OUT_OF_SCOPE if o in body)
    if oos_hits == 0:
        return False
    kw_hits = chapter_hits(body, keywords)
    return oos_hits >= max(2, kw_hits * 2) and kw_hits < 5


def compute_coverage(docs):
    result = []
    for chap_no, chap_name, keywords in CHAPTERS:
        hit_files = []
        for d, fn, body, forced in docs:
            # 专项突破卷：文件名已声明章节，直接归属，不再受关键词阈值限制
            if forced is not None:
                if forced == chap_no:
                    hit_files.append((d, fn, len(keywords), "专项卷"))
                continue
            if is_scope_dominated(body, keywords):
                continue
            hits = chapter_hits(body, keywords)
            if hits >= 2:
                hit_files.append((d, fn, hits, "计入"))
        latest = hit_files[-1][0] if hit_files else "—"
        result.append({
            "chapter": chap_no,
            "name": chap_name,
            "count": len(hit_files),
            "latest": latest,
            "files": [f[1] for f in hit_files],
        })
    return result


def build_section_index(docs):
    """提取每章已讲过的三级/四级小节标题，作为「避重」依据。

    返回 {章节: {"files": [...], "sections": [...]}}，sections 去掉序号前缀便于比对。
    归属判定与 compute_coverage 使用同一套规则，保证两者口径一致。
    """
    index = {}
    for d, fn, body, forced in docs:
        chap = forced
        if chap is None:
            # 归属判定：取命中最多的章节（与覆盖度同口径）
            best, best_hits = None, 0
            for chap_no, _name, keywords in CHAPTERS:
                if is_scope_dominated(body, keywords):
                    continue
                hits = chapter_hits(body, keywords)
                if hits > best_hits:
                    best, best_hits = chap_no, hits
            if best is None or best_hits < 2:
                continue
            chap = best
        secs = []
        for line in SECTION_RE.findall(body):
            t = re.sub(r"^\d+[.、]\s*", "", line).strip()
            t = re.sub(r"^（对应.*?）$", "", t).strip()
            if t:
                secs.append(t)
        slot = index.setdefault(chap, {"files": [], "sections": []})
        slot["files"].append(fn)
        for s in secs:
            if s not in slot["sections"]:
                slot["sections"].append(s)
    return index


def judge(count):
    if count == 0:
        return "❌ 空白", "必须立即补齐"
    if count <= 3:
        return "⚠ 严重不足", "优先补齐"
    if count <= 7:
        return "⚠ 偏薄", "安排补充"
    if count <= 15:
        return "✅ 尚可", "可读可用"
    return "✅ 充足", "仅作回顾"


def print_table(result):
    print("=" * 78)
    print("软考（中项）系统集成项目管理工程师 · 考纲覆盖度追踪")
    print(f"生成时间：{date.today().isoformat()}")
    print("=" * 78)
    print(f"{'章节':<8}{'名称':<18}{'篇数':>5}  {'最新日期':<12}{'判定':<12}补救动作")
    print("-" * 78)
    weak = []
    for r in result:
        st, act = judge(r["count"])
        if r["count"] <= 7:
            weak.append(r)
        print(f"{r['chapter']:<8}{r['name']:<18}{r['count']:>5}  {r['latest']:<12}{st:<12}{act}")
    print("-" * 78)
    total = sum(r["count"] for r in result)
    print(f"覆盖命中合计 {total} 次；薄弱章节 {len(weak)} 个")
    if weak:
        # 排课优先顺序：按薄弱程度（篇数升序）排，同篇数按章节号排。
        # 原实现沿用 CHAPTERS 顺序，导致「2 篇的章」排在「4 篇的章」之后，
        # 会让排课把仍严重不足的章节排到后面。
        weak.sort(key=lambda r: (r["count"], r["chapter"]))
        print("\n【排课优先顺序】薄弱程度升序（篇数少者优先）")
        for i, r in enumerate(weak, 1):
            st, _act = judge(r["count"])
            print(f"  {i}. {r['chapter']} {r['name']}（{r['count']} 篇，{st}）")
    return weak


def update_control(result):
    """把覆盖矩阵回写到总控台（替换表格主体）"""
    if not os.path.exists(CONTROL_FILE):
        print("总控台不存在，跳过回写")
        return
    with open(CONTROL_FILE, encoding="utf-8") as fp:
        content = fp.read()

    lines = []
    for r in result:
        st, act = judge(r["count"])
        lines.append(
            f"| {r['chapter']} | {r['name']} | {r['count']} | {r['latest']} | {st} | {act} |"
        )
    table_body = "\n".join(lines)

    # 定位覆盖矩阵表格：从表头行到下一个非表格行（空行/标题行）为止
    header_pat = re.compile(
        r"(\| 章节 \| 主题 \| 已有篇数 \| 最新日期 \| 状态 \| 补救动作 \|\n"
        r"\|------\|------\|---------\|---------\|------\|----------\|\n)"
    )
    m = header_pat.search(content)
    if not m:
        print("未匹配到覆盖矩阵表头，跳过回写")
        return
    start = m.end()
    # 找到表格结束位置（下一个空行或非 | 开头的行）
    end = start
    while end < len(content):
        nl = content.find("\n", end)
        if nl == -1:
            break
        line = content[end:nl]
        if not line.startswith("|"):
            break
        end = nl + 1
    new_content = content[:start] + table_body + "\n" + content[end:]
    with open(CONTROL_FILE, "w", encoding="utf-8") as fp:
        fp.write(new_content)
    print(f"已回写总控台覆盖矩阵：{len(result)} 章")


def print_sections(index, chapters):
    """打印每章已讲小节，用于排课时避重"""
    print("=" * 78)
    "已讲小节索引（排课避重用）"
    print("=" * 78)
    for chap_no, name, _kw in chapters:
        slot = index.get(chap_no)
        if not slot:
            print(f"\n{chap_no} {name}：无记录")
            continue
        print(f"\n{chap_no} {name}（{len(slot['files'])} 篇）")
        for s in slot["sections"]:
            print(f"  - {s}")
    print()


def main():
    docs = load_docs()
    result = compute_coverage(docs)
    if "--json" in sys.argv:
        print(json.dumps(
            {"total_docs": len(docs), "coverage": result},
            ensure_ascii=False, indent=2
        ))
    else:
        print_table(result)
    if "--sections" in sys.argv:
        print_sections(build_section_index(docs), CHAPTERS)
    if "--update" in sys.argv:
        update_control(result)


if __name__ == "__main__":
    main()
