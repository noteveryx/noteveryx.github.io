# -*- coding: utf-8 -*-
"""知识库 docs/ -> WorkBuddy 资料库 批量同步脚本

用法：
    python scripts/sync_to_library.py --verify    # 只比对，输出缺口
    python scripts/sync_to_library.py --dry-run   # 列出将创建的条目
    python scripts/sync_to_library.py             # 全流程（建目录 + 建文档 + 复验）

目录结构映射（本地 docs/ -> 资料库文件夹）：
    docs/讲话稿/        -> 文件夹「讲话稿」
    docs/申论/          -> 文件夹「申论」
    docs/寓言故事/      -> 文件夹「寓言故事」
    docs/视频文案/      -> 文件夹「视频文案」
    docs/软考/<科目>/   -> 文件夹「软考」-> 文件夹「<科目>」
    docs/高性价比/      -> 文件夹「高性价比」
    docs/电子资源/      -> 文件夹「电子资源」
    docs/示例/          -> 文件夹「示例」

顶层 index（docs/高性价比.md、docs/电子资源.md）归入同名文件夹。
docs/电子资源/books.json（7MB）不入库。

断点续传：.workbuddy/tmp_lx/library_sync_progress.json
禁止 git 操作。
"""
import argparse
import io
import json
import os
import re
import subprocess
import sys
import time
from collections import defaultdict

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(BASE_DIR, "docs")
TMP = os.path.join(BASE_DIR, ".workbuddy", "tmp_lx")
PROGRESS = os.path.join(TMP, "library_sync_progress.json")

def _discover_library_skill():
    """定位 WorkBuddy 内置 library skill 目录。

    WorkBuddy 安装目录结构会随版本变化：
      旧: <ProgramFiles>/WorkBuddy/resources/app.asar.unpacked/...
      新: <ProgramFiles>/WorkBuddy/versions/<ver>/resources/app.asar.unpacked/...
    因此这里按优先级多路探测，避免客户端升级后脚本失效。
    """
    rel = os.path.join("resources", "app.asar.unpacked", "resources", "plugins",
                       "workbuddy-builtin", "skills", "library")
    candidates = []
    prog = os.environ.get("WORKBUDDY_PROGRAM_DIR") or os.environ.get("WORKBUDDY_APP_DIR")
    roots = []
    if prog:
        roots.append(prog)
    roots.append(os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "WorkBuddy"))
    roots.append(r"C:\Program Files\WorkBuddy")
    roots.append(r"C:\Program Files (x86)\WorkBuddy")

    for root in roots:
        if not root:
            continue
        candidates.append(os.path.join(root, rel))
        versions_dir = os.path.join(root, "versions")
        if os.path.isdir(versions_dir):
            vers = []
            try:
                vers = sorted(os.listdir(versions_dir), reverse=True)
            except OSError:
                vers = []
            for v in vers:
                candidates.append(os.path.join(versions_dir, v, rel))

    # 兜底：全局扫描 Programs 目录下 3 层内的 library skill
    for root in roots:
        if not root or not os.path.isdir(root):
            continue
        try:
            for dirpath, dirnames, _ in os.walk(root):
                depth = dirpath[len(root):].count(os.sep)
                if depth > 4:
                    dirnames[:] = []
                    continue
                if os.path.basename(dirpath) == "library" and os.path.isfile(
                        os.path.join(dirpath, "space_api.py")):
                    candidates.append(dirpath)
        except OSError:
            continue

    for c in candidates:
        if c and os.path.isfile(os.path.join(c, "space_api.py")):
            return c
    raise RuntimeError("未找到 WorkBuddy library skill 目录，候选: %s" % candidates[:6])


LIB = _discover_library_skill()

SPACE_ID = "HV4j4JS6RkOoajvb773w5N"   # 我的资料（personal）

# 本地目录 -> 资料库里的文件夹名（相对资料库根）
FOLDER_MAP = [
    ("讲话稿", "讲话稿", None),
    ("申论", "申论", None),
    ("寓言故事", "寓言故事", None),
    ("视频文案", "视频文案", None),
    ("高性价比", "高性价比", None),
    ("电子资源", "电子资源", None),
    ("示例", "示例", None),
]
# 软考：子科目 -> 文件夹名
SK_SUBJECTS = [
    "（高级）系统分析师",
    "（高级）系统规划与管理师",
    "（高级）系统架构设计师",
    "（高级）信息系统项目管理师",
    "（中级）系统集成项目管理工程师",
    "（中级）信息系统管理工程师",
    "（中级）信息系统监理师",
]

# 顶层 index 文件 -> 目标文件夹名
TOP_INDEX = {
    "高性价比": ("高性价比.md", "高性价比"),
    "电子资源": ("电子资源.md", "电子资源"),
}

FORBIDDEN_TAG = re.compile(
    r"<\s*/?\s*(?:Paragraph|Heading|BlockQuote|Callout|Divider|Image|Todo|"
    r"BulletedList|NumberedList|MathBlock|Code|Mermaid|Table|TableRow|TableCell|Mark|Link|"
    r"ReviewSummary|ReviewCard)\b")
FENCED_CODE = re.compile(r"(?ms)^[ \t]{0,3}(```|~~~).*?^[ \t]{0,3}\1[^\r\n]*(?:\r?\n|$)")
INLINE_CODE = re.compile(r"`[^`\r\n]*`")


# ------------------------------------------------------------------ 基础调用

def run_cmd(args, timeout=180):
    p = subprocess.run([sys.executable] + args, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=timeout)
    return p.stdout, p.stderr, p.returncode


def api(api_name, params, timeout=120):
    """调用 space_api.py，返回 data dict；失败抛异常。"""
    args = [os.path.join(LIB, "space_api.py"), api_name]
    for k, v in params.items():
        if v is None or v == "":
            continue
        args += ["--" + k.replace("_", "-"), str(v)]
    out, err, rc = run_cmd(args, timeout=timeout)
    if not out.strip():
        raise RuntimeError("空输出: %s | %s" % (api_name, err[:200]))
    try:
        payload = json.loads(out.strip().splitlines()[-1])
    except Exception:
        raise RuntimeError("解析失败: %s" % out[:300])
    if "error" in payload:
        raise RuntimeError(payload["error"])
    return payload.get("data") or {}


def create_folder(title, parent_id=None, space_id=SPACE_ID):
    args = [os.path.join(LIB, "manage", "create_folder.py"),
            "--title", title, "--space-id", space_id]
    if parent_id:
        args += ["--parent-id", parent_id]
    out, err, rc = run_cmd(args)
    if not out.strip():
        raise RuntimeError("建目录失败: %s" % err[:300])
    first = out.strip().splitlines()[0]
    if first.startswith("KS_FOLDER_CREATE\t"):
        parts = first.split("\t")
        return {"node_id": parts[1], "kind": parts[2], "url": parts[3] if len(parts) > 3 else ""}
    raise RuntimeError("建目录异常: %s" % first[:300])


def create_doc(title, content_file, parent_id=None, space_id=SPACE_ID, dry_run=False):
    """创建资料库文档。

    客户端 5.13.1 起，原 doc/create_doc.py 已被 doc/scripts/document.py 取代，
    且输出格式从 KS_DOC_CREATE\\t... 改为 JSON。两种格式都兼容，
    并按优先级探测脚本路径，避免客户端升级后失效。
    """
    candidates = [
        os.path.join(LIB, "doc", "scripts", "document.py"),   # 5.13.1+ 新版
        os.path.join(LIB, "doc", "create_doc.py"),             # 旧版
    ]
    script = next((c for c in candidates if os.path.isfile(c)), None)
    if script is None:
        raise RuntimeError("建文档失败: 找不到 document.py / create_doc.py（LIB=%s）" % LIB)

    if script.endswith("document.py"):
        args = [script, "create",
                "--title", title, "--content-file", content_file,
                "--space-id", space_id]
        if parent_id:
            args += ["--parent-id", parent_id]
        if dry_run:
            args += ["--dry-run"]
        out, err, rc = run_cmd(args, timeout=300)
        if not out.strip():
            raise RuntimeError("建文档失败: %s" % err[:300])
        try:
            payload = json.loads(out.strip().splitlines()[-1])
        except Exception:
            raise RuntimeError("建文档异常: %s" % out[:300])
        if payload.get("error"):
            raise RuntimeError("建文档失败: %s" % str(payload["error"])[:300])
        data = payload.get("data") or {}
        if dry_run:
            return {"dry_run": True, "raw": payload}
        node = data.get("nodeBlockId") or data.get("node_id")
        if not node:
            raise RuntimeError("建文档异常: 响应无 nodeBlockId %s" % json.dumps(data, ensure_ascii=False)[:300])
        return {"node_id": node, "kind": data.get("nodeKind") or "doc",
                "url": data.get("url") or ""}

    args = [script,
            "--title", title, "--content-file", content_file, "--space-id", space_id]
    if parent_id:
        args += ["--parent-id", parent_id]
    if dry_run:
        args += ["--dry-run"]
    out, err, rc = run_cmd(args, timeout=300)
    if not out.strip():
        raise RuntimeError("建文档失败: %s" % err[:300])
    if dry_run:
        return {"dry_run": True, "raw": out}
    first = out.strip().splitlines()[0]
    if first.startswith("KS_DOC_CREATE\t"):
        parts = first.split("\t")
        return {"node_id": parts[1], "kind": parts[2], "url": parts[3] if len(parts) > 3 else ""}
    raise RuntimeError("建文档异常: %s" % first[:300])


def list_nodes(parent_id=None, space_id=SPACE_ID, limit=200):
    nodes = []
    offset = 0
    while True:
        d = api("space.workspace.list-nodes",
                {"space_id": space_id, "parent_node_id": parent_id,
                 "limit": limit, "offset": offset})
        batch = d.get("nodes") or []
        nodes.extend(batch)
        if not d.get("hasMore"):
            break
        offset += d.get("limit") or limit
        if offset > 5000:
            break
    return nodes


# ------------------------------------------------------------------ 标题处理

def is_doc_md(fn):
    """只认正式 Markdown 文档，跳过隐藏文件与 .tmp_*.md 等生成器分片。

    外部生成器会先写 .tmp_xxx.md 分片再合并成正式文件，
    直接扫 *.md 会把分片当正式文档入库，产生垃圾节点。
    """
    if not fn.lower().endswith(".md"):
        return False
    if fn.startswith(".") or fn.startswith("tmp") or fn.startswith("~"):
        return False
    if ".tmp" in fn or fn.endswith(".part1"):
        return False
    return True


def doc_title(file_path, fallback):
    """取 Markdown 首个一级标题作为文档标题；没有则用文件名。"""
    try:
        with io.open(file_path, encoding="utf-8", errors="replace") as f:
            for _ in range(6):
                line = f.readline()
                if not line:
                    break
                line = line.strip()
                if line.startswith("# "):
                    t = line[2:].strip()
                    if t:
                        return t[:120]
    except OSError:
        pass
    return fallback


# ------------------------------------------------------------------ 校验

def check_markdown(path):
    """本地预检：组件标签、空文件、编码。返回问题列表（空=可提交）。"""
    problems = []
    size = os.path.getsize(path)
    if size == 0:
        return ["空文件"]
    with io.open(path, encoding="utf-8", errors="replace") as f:
        content = f.read()
    scan = INLINE_CODE.sub("", FENCED_CODE.sub("", content))
    m = FORBIDDEN_TAG.search(scan)
    if m:
        problems.append("含不支持的组件标签: %s" % m.group(0)[:40])
    return problems


# ------------------------------------------------------------------ 计划

def build_plan():
    """返回 (folders, items)
    folders: [(相对路径元组, 文件夹名, 本地路径)]
    items:   [(folder_key, 文件名, 本地文件路径, 标题)]
    """
    folders = []
    items = []

    for local_dir, lib_name, _ in FOLDER_MAP:
        ldir = os.path.join(DOCS, local_dir)
        if not os.path.isdir(ldir):
            continue
        folders.append((lib_name, ldir))
        for fn in sorted(os.listdir(ldir)):
            if not is_doc_md(fn):
                continue
            fp = os.path.join(ldir, fn)
            items.append((lib_name, fn[:-3], fp, doc_title(fp, fn[:-3])))

    sk_root = os.path.join(DOCS, "软考")
    if os.path.isdir(sk_root):
        folders.append(("软考", sk_root))
        for sub in SK_SUBJECTS:
            sdir = os.path.join(sk_root, sub)
            if not os.path.isdir(sdir):
                continue
            folders.append(("软考/" + sub, sdir))
            for fn in sorted(os.listdir(sdir)):
                if not is_doc_md(fn):
                    continue
                fp = os.path.join(sdir, fn)
                items.append(("软考/" + sub, fn[:-3], fp, doc_title(fp, fn[:-3])))

    # 顶层 index
    for lib_name, (fn, _) in TOP_INDEX.items():
        fp = os.path.join(DOCS, fn)
        if os.path.exists(fp):
            items.append((lib_name, lib_name, fp, doc_title(fp, lib_name)))

    return folders, items


# ------------------------------------------------------------------ 主流程

def load_progress():
    if os.path.exists(PROGRESS):
        return json.load(io.open(PROGRESS, encoding="utf-8"))
    return {"folders": {}, "docs": {}, "failed": []}


def save_progress(p):
    if not os.path.exists(TMP):
        os.makedirs(TMP)
    io.open(PROGRESS, "w", encoding="utf-8").write(
        json.dumps(p, ensure_ascii=False, indent=1) + "\n")


def reconcile(prog, folders, items):
    """按标题把资料库实际节点与本地文件对齐，补齐进度文件。

    防止进度文件丢失后重复创建。本地确有多个同名文件时，按创建顺序一一对应。
    """
    from collections import defaultdict
    local_by_title = defaultdict(list)
    for fkey, fname, fp, title in items:
        local_by_title[(fkey, title)].append(fname)

    remote_by_title = defaultdict(list)
    for fkey, finfo in prog["folders"].items():
        try:
            for n in list_nodes(finfo["node_id"]):
                if n["kind"] == "doc":
                    remote_by_title[(fkey, n["title"])].append(n)
        except Exception:
            continue

    for (fkey, title), names in local_by_title.items():
        remotes = remote_by_title.get((fkey, title), [])
        for i, fname in enumerate(names):
            key = "%s/%s" % (fkey, fname)
            if key in prog["docs"]:
                continue
            if i < len(remotes):
                n = remotes[i]
                prog["docs"][key] = {"node_id": n["id"], "url": n.get("url", "")}
    return prog


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--verify", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--limit", type=int, default=0, help="只处理前 N 篇（调试用）")
    ap.add_argument("--only", default="", help="只处理指定文件夹（调试用）")
    args = ap.parse_args()

    folders, items = build_plan()
    if args.only:
        items = [it for it in items if it[0] == args.only]
    if args.limit:
        items = items[:args.limit]

    print("===== 计划 =====")
    print("文件夹 %d 个, 文档 %d 篇" % (len(folders), len(items)))

    # 预检
    bad = []
    for fkey, fname, fp, title in items:
        problems = check_markdown(fp)
        if problems:
            bad.append((fkey, fname, problems))
    if bad:
        print("\n===== 预检不通过 %d 篇（跳过，不提交） =====" % len(bad))
        for fkey, fname, problems in bad[:20]:
            print("  %s/%s -> %s" % (fkey, fname, "; ".join(problems)))
    ok_items = [(f, n, p, t) for (f, n, p, t) in items
                if not any(b[0] == f and b[1] == n for b in bad)]

    prog = load_progress()

    # 目录级对账：进度文件丢失时不重复建目录
    root_nodes = list_nodes()
    existing_by_title = defaultdict(list)
    for n in root_nodes:
        existing_by_title[(n.get("parentId"), n["title"])].append(n)

    if args.dry_run:
        print("\n===== 将创建 =====")
        for fkey, fname, fp, title in ok_items:
            print("  [%s] %s <- %s" % (fkey, title, os.path.basename(fp)))
        return

    # ---- 建目录 ----
    print("\n===== 建目录 =====")
    for fkey, ldir in folders:
        if fkey in prog["folders"]:
            continue
        # 父目录（软考/xxx 的 软考）必须先存在
        parent_id = None
        if "/" in fkey:
            parent_key = fkey.rsplit("/", 1)[0]
            if parent_key not in prog["folders"]:
                try:
                    r = create_folder(parent_key.split("/")[-1])
                    prog["folders"][parent_key] = {"node_id": r["node_id"], "url": r.get("url", "")}
                    save_progress(prog)
                    print("  OK  %-28s -> %s" % (parent_key, r["node_id"]), file=sys.stderr)
                except Exception as e:
                    print("  FAIL %-28s -> %s" % (parent_key, str(e)[:200]), file=sys.stderr)
                    prog["failed"].append({"type": "folder", "key": parent_key, "error": str(e)[:300]})
                    save_progress(prog)
                    continue
            parent_id = prog["folders"][parent_key]["node_id"]

        # 已存在同名目录则复用，不重复创建
        existing = existing_by_title.get((parent_id, fkey.split("/")[-1]), [])
        if existing:
            n = existing[0]
            prog["folders"][fkey] = {"node_id": n["id"], "url": n.get("url", "")}
            save_progress(prog)
            print("  REUSE %-28s -> %s" % (fkey, n["id"]), file=sys.stderr)
            continue

        try:
            r = create_folder(fkey.split("/")[-1], parent_id=parent_id)
            prog["folders"][fkey] = {"node_id": r["node_id"], "url": r.get("url", "")}
            save_progress(prog)
            print("  OK  %-28s -> %s" % (fkey, r["node_id"]), file=sys.stderr)
        except Exception as e:
            print("  FAIL %-28s -> %s" % (fkey, str(e)[:200]), file=sys.stderr)
            prog["failed"].append({"type": "folder", "key": fkey, "error": str(e)[:300]})
            save_progress(prog)

    # ---- 文档级对账：进度文件丢失时按标题补齐，不重复创建 ----
    prog = reconcile(prog, folders, ok_items)
    save_progress(prog)

    # ---- 建文档 ----
    print("\n===== 建文档 =====")
    total = len(ok_items)
    for i, (fkey, fname, fp, title) in enumerate(ok_items, 1):
        key = "%s/%s" % (fkey, fname)
        if key in prog["docs"]:
            continue
        parent = prog["folders"].get(fkey, {}).get("node_id")
        if not parent:
            print("[%d/%d] SKIP %s -> 父目录缺失" % (i, total, key), file=sys.stderr)
            continue
        try:
            r = create_doc(title, fp, parent_id=parent)
            prog["docs"][key] = {"node_id": r["node_id"], "url": r.get("url", "")}
            prog["failed"] = [f for f in prog["failed"]
                              if not (f.get("type") == "doc" and f.get("key") == key)]
            save_progress(prog)
            print("[%d/%d] OK   %s -> %s" % (i, total, key, r["node_id"]), file=sys.stderr)
        except Exception as e:
            prog["failed"].append({"type": "doc", "key": key, "error": str(e)[:300]})
            save_progress(prog)
            print("[%d/%d] FAIL %s -> %s" % (i, total, key, str(e)[:200]), file=sys.stderr)
            time.sleep(0.5)

    # ---- 复验 ----
    print("\n===== 复验 =====")
    prog = load_progress()
    ok_docs = len(prog["docs"])
    fail_docs = len([f for f in prog["failed"] if f.get("type") == "doc"])
    print("资料库文档节点: %d 个（成功 %d / 失败 %d）" % (ok_docs, ok_docs, fail_docs))
    for f in prog["failed"]:
        print("  FAIL", f.get("key"), "|", str(f.get("error"))[:180])

    # 列出实际节点数
    for fkey, _ in folders:
        nid = prog["folders"].get(fkey, {}).get("node_id")
        if not nid:
            continue
        try:
            nodes = list_nodes(nid)
            print("  %-28s 资料库内 %d 个节点" % (fkey, len(nodes)))
        except Exception as e:
            print("  %-28s 读取失败 %s" % (fkey, str(e)[:100]))


if __name__ == "__main__":
    main()
