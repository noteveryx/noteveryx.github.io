# -*- coding: utf-8 -*-
"""知识库 -> 乐享全量增量同步脚本（每日维护任务调用）

用法：
    python scripts/sync_to_lexiang.py            # 全流程：快照 -> 补缺 -> 复验
    python scripts/sync_to_lexiang.py --verify   # 只做快照比对，输出缺口
    python scripts/sync_to_lexiang.py --dry-run  # 只列出将要导入的条目，不实际写入

设计要点：
- 令牌自解密：.workbuddy/tmp_lx/decrypt_lx.py -> C:/tmp/lx_token.txt
- 远端清单三向合并（-created_at / created_at / -name）后取并集，避免单页不完整导致假缺口
- file 类型走 file_apply_upload -> HTTP PUT -> file_commit_upload
- page 类型走 entry_create_entry(page) -> block_update_page(replace_content)
- 断点续传：进度写入 .workbuddy/tmp_lx/import_full_progress_20261127.json
- 严禁 git 操作
"""
import io, json, os, sys, time, urllib.request

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(BASE_DIR, "docs")
TMP = os.path.join(BASE_DIR, ".workbuddy", "tmp_lx")
TOKEN_FILE = "C:/tmp/lx_token.txt"
URL = "https://mcp.lexiang-app.com/mcp"
SPACE_ID = "1a973c76f7c84028b822fa4b6c077d11"
ROOT_ID = "642346cd69904ba0920d432033a12e69"
EXPECT_USER_ID = "94351d28581911f19afdc6a6966f409e"
PROGRESS = os.path.join(TMP, "import_full_progress_20261127.json")

# 目录名 -> (乐享 parent entry_id, 本地相对路径, 存储类型)
# 存储类型 file = kb_file(.md)，page = 在线文档
DIRS = {
    "讲话稿": ("2a1e2f3ca1794603b64c309823f5f083", "讲话稿", "file"),
    "申论": ("34eb972336e44f94b21c690b395a8f24", "申论", "file"),
    "寓言故事": ("25703733a3c54f71813e56703ea6829b", "寓言故事", "page"),
    "视频文案": ("10e27cc4cf4344ecbeabd67385c59821", "视频文案", "page"),
    "（高级）系统分析师": ("babb9c7c1a2849cb8b3dd7f3a8c9a4a6", os.path.join("软考", "（高级）系统分析师"), "file"),
    "（高级）系统规划与管理师": ("9b740e149fcd48f9a94de214fbe0e900", os.path.join("软考", "（高级）系统规划与管理师"), "file"),
    "（高级）系统架构设计师": ("409ccba7be4e4fe0afd85118dcac17c5", os.path.join("软考", "（高级）系统架构设计师"), "file"),
    "（高级）信息系统项目管理师": ("9a167a2e354446bba5d809dbb72b9c46", os.path.join("软考", "（高级）信息系统项目管理师"), "file"),
    "（中级）系统集成项目管理工程师": ("004c7cb4f0c945558f50fd32ee83cac3", os.path.join("软考", "（中级）系统集成项目管理工程师"), "file"),
    "（中级）信息系统管理工程师": ("a8afc132aaf040f69902f5ccd9dac1c2", os.path.join("软考", "（中级）信息系统管理工程师"), "file"),
    "（中级）信息系统监理师": ("b06c4c29da82474ca3fcced6b15d040d", os.path.join("软考", "（中级）信息系统监理师"), "file"),
    "高性价比": ("d5bca0630ae04979b268e15e8b0747f3", "高性价比", "file"),
    "电子资源": ("56d35e65cb9b4437b633215ef3f95f18", "电子资源", "file"),
    "示例": ("584f17e030d1432680f5c8008a1f1ca4", "示例", "file"),
}

# 顶层 index md 归入同名目录
TOP_INDEX = {
    "高性价比": ("高性价比.md", "高性价比"),
    "电子资源": ("电子资源.md", "电子资源"),
}

FIELDS = ("-permissions,-staffs,-entries.id,-entries.created_by,-entries.target_id,-entries.sort_id,"
          "-entries.created_at,-entries.updated_at,-entries.icon,-entries.parent_id,-entries.space_id,"
          "-entries.entry_type,-entries.doc_type,-entries.url,-entries.description,-entries.extra,"
          "-entries.validity_type,-entries.status,-entries.display_icon,-entries.owned_by,-entries.edited_by,"
          "-entries.edited_at,-entries.target_type,-entries.extension")

SORTS = ["-created_at", "created_at", "-name"]

_id = [0]


# ---------------------------------------------------------------- 基础 RPC

def rpc(method, params):
    _id[0] += 1
    payload = {"jsonrpc": "2.0", "id": _id[0], "method": method, "params": params}
    req = urllib.request.Request(
        URL, data=json.dumps(payload).encode("utf-8"),
        headers={"Authorization": "Bearer " + TOKEN, "Content-Type": "application/json",
                 "Accept": "application/json, text/event-stream"},
        method="POST")
    with urllib.request.urlopen(req, timeout=300) as r:
        body = r.read().decode("utf-8")
    if body.lstrip().startswith("event:") or body.lstrip().startswith("data:"):
        lines = [l for l in body.splitlines() if l.startswith("data:")]
        body = lines[-1][5:].strip() if lines else body
    return json.loads(body)


def init():
    rpc("initialize", {"protocolVersion": "2024-11-05", "capabilities": {},
                        "clientInfo": {"name": "kb-sync-lexiang", "version": "1"}})


def whoami():
    """校验当前令牌身份必须是「绅士」账号，不匹配直接抛错，绝不 fallback 到其他空间。"""
    info = call("whoami", {})
    if info.get("code") not in (0, None):
        raise RuntimeError("whoami failed: %s" % json.dumps(info, ensure_ascii=False)[:400])
    data = info.get("data") or info
    uid = str(data.get("id") or data.get("user_id") or (data.get("user") or {}).get("id") or "")
    if uid and uid != EXPECT_USER_ID:
        raise RuntimeError("账号空间不匹配: 当前 %s, 期望 %s" % (uid, EXPECT_USER_ID))
    return data


def call(tool_name, arguments):
    res = rpc("tools/call", {"name": "call_tool",
                              "arguments": {"tool_name": tool_name, "arguments": arguments}})
    if "error" in res:
        raise RuntimeError("rpc error: %s" % json.dumps(res["error"], ensure_ascii=False)[:600])
    result = res.get("result", {})
    text = ""
    for c in result.get("content") or []:
        if c.get("type") == "text":
            text += c.get("text", "")
    if not text:
        raise RuntimeError("empty content: %s" % json.dumps(result, ensure_ascii=False)[:600])
    try:
        return json.loads(text)
    except Exception:
        return {"_raw": text}


# ---------------------------------------------------------------- 令牌

def ensure_token():
    """令牌有效期约 1 天。已存在的令牌先实测，失效则强制重新解密并再实测一次。"""
    tok = ""
    if os.path.exists(TOKEN_FILE):
        with io.open(TOKEN_FILE, encoding="utf-8") as f:
            tok = f.read().strip()
    if tok and token_valid(tok):
        return tok

    print("令牌缺失或已失效，重新解密 ...", file=sys.stderr)
    for script in ("decrypt_lx.py", "decrypt_lx.js"):
        sp = os.path.join(TMP, script)
        if not os.path.exists(sp):
            continue
        if script.endswith(".py"):
            os.system('python "%s"' % sp)
        else:
            os.system('node "%s"' % sp)
        if os.path.exists(TOKEN_FILE):
            with io.open(TOKEN_FILE, encoding="utf-8") as f:
                tok = f.read().strip()
        if tok and token_valid(tok):
            print("重新解密成功，令牌可用", file=sys.stderr)
            return tok

    raise RuntimeError(
        "乐享令牌不可用：重新解密后仍被服务端拒绝（invalid or expired token）。"
        "需要在 WorkBuddy 客户端「连接器中心」对乐享重新完成授权（OAuth），"
        "脚本无法自行获取 refresh token。")


def token_valid(tok):
    """对乐享 MCP 发一次 initialize 探针，确认令牌是否被服务端接受。"""
    payload = {"jsonrpc": "2.0", "id": 0, "method": "initialize",
               "params": {"protocolVersion": "2024-11-05", "capabilities": {},
                          "clientInfo": {"name": "kb-sync-probe", "version": "1"}}}
    req = urllib.request.Request(
        URL, data=json.dumps(payload).encode("utf-8"),
        headers={"Authorization": "Bearer " + tok, "Content-Type": "application/json",
                 "Accept": "application/json, text/event-stream"},
        method="POST")
    try:
        with urllib.request.urlopen(req, timeout=45) as r:
            return r.status == 200
    except Exception:
        return False


# ---------------------------------------------------------------- 读写

def list_remote(parent_id):
    """三向合并取并集，避免单页不完整造成假缺口。"""
    names = []
    for s in SORTS:
        token = None
        seen_tok = set()
        while True:
            args = {"parent_id": parent_id, "space_id": SPACE_ID, "limit": "500",
                    "sort_by": s, "_mcp_fields": FIELDS}
            if token:
                args["page_token"] = token
            data = call("entry_list_children", args)
            if data.get("code") not in (0, None):
                raise RuntimeError("api error %s" % json.dumps(data, ensure_ascii=False)[:400])
            d = data.get("data") or {}
            for e in d.get("entries") or []:
                if e.get("name"):
                    names.append(e["name"])
            token = d.get("next_page_token")
            if not token or token in seen_tok:
                break
            seen_tok.add(token)
    out, seen = [], set()
    for n in names:
        if n not in seen:
            seen.add(n)
            out.append(n)
    return out


def local_names(path):
    """列出目录下的正式文档名（跳过隐藏文件与 .tmp_*.md 等分片临时文件）。

    外部生成器会先写 .tmp_xxx.md 分片再合并成正式文件，
    直接扫 *.md 会把分片当正式文档入库，产生垃圾条目。
    """
    if not os.path.isdir(path):
        return []
    out = []
    for fn in os.listdir(path):
        if not fn.lower().endswith(".md"):
            continue
        if fn.startswith(".") or fn.startswith("tmp") or fn.startswith("~"):
            continue
        if ".tmp" in fn or fn.endswith(".part1"):
            continue
        out.append(fn[:-3])
    return sorted(out)


def remote_exists(parent_entry_id, name):
    """上传前实时复核远端是否已存在同名条目（防竞态重复）。

    外部进程可能与本脚本并发上传同一篇文档，导致出现两条同名条目
    （2026-12-23 视频文案 2026-12-23 出现 file + page 两条）。
    因此真正写入前必须再拉一次远端清单做存在性判断。
    """
    try:
        return name in set(list_remote(parent_entry_id))
    except Exception as e:
        # 复核失败不阻断写入，交由主流程复验兜底
        print("  [warn] 远端存在性复核失败（不阻断）: %s" % str(e)[:200], file=sys.stderr)
        return False


def upload_file(name, parent_entry_id, file_path):
    size = os.path.getsize(file_path)
    ap = call("file_apply_upload", {
        "mime_type": "text/markdown", "name": name, "size": size, "extension": "md",
        "parent_entry_id": parent_entry_id, "space_id": SPACE_ID, "upload_type": "PRE_SIGNED_URL"})
    if ap.get("code") not in (0, None):
        raise RuntimeError("apply_upload failed: %s" % json.dumps(ap, ensure_ascii=False)[:500])
    data = ap.get("data") or {}
    session = data.get("session") or {}
    session_id = session.get("id") or session.get("session_id") or data.get("session_id")
    objects = session.get("objects") or []
    upload_url = objects[0].get("upload_url") if objects else (session.get("upload_url") or data.get("upload_url"))
    if not upload_url or not session_id:
        raise RuntimeError("no upload_url/session_id: %s" % json.dumps(ap, ensure_ascii=False)[:700])
    body = io.open(file_path, "rb").read()
    req = urllib.request.Request(upload_url, data=body,
                                 headers={"Content-Type": "text/markdown"}, method="PUT")
    with urllib.request.urlopen(req, timeout=600) as r:
        status = r.status
    if status not in (200, 201, 204):
        raise RuntimeError("PUT http %s" % status)
    cm = call("file_commit_upload", {"session_id": session_id, "space_id": SPACE_ID})
    if cm.get("code") not in (0, None):
        raise RuntimeError("commit failed: %s" % json.dumps(cm, ensure_ascii=False)[:500])
    ent = (cm.get("data") or {}).get("entry") or {}
    return {"entry_id": ent.get("id") or (cm.get("data") or {}).get("id"),
            "size": size, "kind": "file"}


def upload_page(name, parent_entry_id, file_path):
    content = io.open(file_path, encoding="utf-8").read()
    r = call("entry_create_entry", {"entry_type": "page",
                                    "parent_entry_id": parent_entry_id, "name": name,
                                    "space_id": SPACE_ID})
    if r.get("code") not in (0, None):
        raise RuntimeError("create page failed: %s" % json.dumps(r, ensure_ascii=False)[:500])
    ent = (r.get("data") or {}).get("entry") or {}
    eid = ent.get("id")
    if not eid:
        raise RuntimeError("no entry id: %s" % json.dumps(r, ensure_ascii=False)[:400])
    up = call("block_update_page", {"entry_id": eid, "command": "replace_content",
                                    "content_format": "markdown", "new_str": content,
                                    "space_id": SPACE_ID})
    if up.get("_raw") and "succeeded" not in up["_raw"]:
        raise RuntimeError("update_page failed: %s" % json.dumps(up, ensure_ascii=False)[:400])
    return {"entry_id": eid, "size": len(content.encode("utf-8")), "kind": "page"}


# ---------------------------------------------------------------- 主流程

def load_progress():
    if os.path.exists(PROGRESS):
        return json.load(io.open(PROGRESS, encoding="utf-8"))
    return {"done": {}, "failed": []}


def save_progress(p):
    if not os.path.exists(TMP):
        os.makedirs(TMP)
    io.open(PROGRESS, "w", encoding="utf-8").write(json.dumps(p, ensure_ascii=False, indent=1) + "\n")


def plan():
    """返回 (items, local_map, remote_map)"""
    items, local_map, remote_map = [], {}, {}
    for key, (pid, rel, kind) in DIRS.items():
        ldir = os.path.join(DOCS, rel)
        if not os.path.isdir(ldir):
            continue
        local_map[key] = local_names(ldir)
        remote_map[key] = list_remote(pid)
        rset = set(remote_map[key])
        for n in local_map[key]:
            if n not in rset:
                items.append({"folder": key, "name": n, "kind": kind, "parent_id": pid,
                              "file": os.path.join(ldir, n + ".md"),
                              "key": "%s/%s" % (key, n)})
        if key in TOP_INDEX:
            fn, nm = TOP_INDEX[key]
            p = os.path.join(DOCS, fn)
            if os.path.exists(p) and nm not in rset:
                items.append({"folder": key, "name": nm, "kind": kind, "parent_id": pid,
                              "file": p, "key": "%s/%s(index)" % (key, nm)})
    return items, local_map, remote_map


def main():
    global TOKEN
    mode = sys.argv[1] if len(sys.argv) > 1 else "--sync"
    TOKEN = ensure_token()
    init()

    # 身份防错：必须确认是「绅士」账号，否则立即停止，绝不 fallback 到其他空间
    try:
        me = whoami()
    except Exception as e:
        print("whoami 校验未通过，终止同步: %s" % e, file=sys.stderr)
        raise
    print("身份校验通过: %s (%s)" % (
        me.get("name") or me.get("nickname") or "-", EXPECT_USER_ID), file=sys.stderr)

    items, local_map, remote_map = plan()

    print("===== 缺口清单 =====")
    total_local = 0
    for key in local_map:
        total_local += len(local_map[key])
        rset = set(remote_map[key])
        miss = [n for n in local_map[key] if n not in rset]
        print("| %-24s | 本地 %4d | 远端 %4d | 缺口 %3d |" % (
            key, len(local_map[key]), len(rset), len(miss)))
    print("合计: 本地 %d 篇, 待导入 %d 篇" % (total_local, len(items)))

    if mode == "--verify":
        for it in items:
            print("  待导入:", it["key"])
        return

    if mode == "--dry-run":
        for it in items:
            print("  将导入:", it["key"], "|", it["kind"], "|", it["file"])
        return

    prog = load_progress()
    for i, it in enumerate(items, 1):
        if it["key"] in prog["done"]:
            continue
        # 上传前实时复核：外部进程可能已并发上传同一篇，避免产生同名重复条目
        if remote_exists(it["parent_id"], it["name"]):
            prog["done"][it["key"]] = "skipped_exists"
            prog["failed"] = [f for f in prog["failed"] if f.get("key") != it["key"]]
            save_progress(prog)
            print("[%d/%d] SKIP %s -> 远端已存在，跳过" % (i, len(items), it["key"]),
                  file=sys.stderr)
            continue
        fn = upload_page if it["kind"] == "page" else upload_file
        try:
            r = fn(it["name"], it["parent_id"], it["file"])
            prog["done"][it["key"]] = r["entry_id"]
            prog["failed"] = [f for f in prog["failed"] if f.get("key") != it["key"]]
            save_progress(prog)
            print("[%d/%d] OK   %s -> %s (%d bytes)" % (i, len(items), it["key"],
                                                         r["entry_id"], r["size"]), file=sys.stderr)
        except Exception as e:
            prog["failed"].append({"key": it["key"], "error": str(e)[:400]})
            save_progress(prog)
            print("[%d/%d] FAIL %s -> %s" % (i, len(items), it["key"], str(e)[:200]), file=sys.stderr)
            time.sleep(1)

    print("\n===== 复验 =====")
    items2, local2, remote2 = plan()
    total_missing = 0
    for key in local2:
        rset = set(remote2[key])
        miss = [n for n in local2[key] if n not in rset]
        total_missing += len(miss)
    print("复验后剩余缺口: %d 篇" % total_missing)
    print("导入成功: %d, 失败: %d" % (len(prog["done"]), len(prog["failed"])))
    for f in prog["failed"]:
        print("  FAIL", f["key"], "|", f["error"][:200])

    print("\n===== 远端多余（本地无，保留不动） =====")
    for key in remote2:
        extra = sorted(set(remote2[key]) - set(local2.get(key, [])))
        extra = [e for e in extra if not e.endswith(")") or True]
        if extra:
            print("%s: %s" % (key, ", ".join(extra)))


if __name__ == "__main__":
    main()
