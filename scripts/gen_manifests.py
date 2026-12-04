#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
PWA manifest 统一管理（单份方案）。

背景：
    以前给每个页面生成一份 manifest（46 份），各自 start_url 指向自己，
    这样「添加到主屏幕」能从当前页启动。但 46 份文件是重复劳动 ——
    name / icons / shortcuts 几乎全一样，只有 start_url 和短名不同。

    查证后发现**不需要**每页一份：

    1) W3C 规范（WD 2026-12-01 §1.10 start_url 处理算法）：
           1. Set manifest["start_url"] to document URL.
           2. If json["start_url"] doesn't exist or is not a string, return.
       —— **省略 start_url 时，浏览器默认用「引用这份 manifest 的那个页面」的 URL**。

    2) Chromium 源码（manifest_parser.cc ParseStartURL）：
           if (start_url.IsEmpty())
             return std::make_pair(document_url, ParseStartUrlResult::kDefaultDocumentUrl);
       —— 实现与规范一致。

    3) Chromium 安装性判定（components/webapps/browser/installable/
       installable_evaluator.cc HasValidStartUrl）：
           case kValidManifestWithIcons:
           case kValidManifestIgnoreDisplay:
             return manifest && manifest->has_valid_specified_start_url();
           case kImplicitManifestFieldsHTML:
             return manifest || metadata.application_url.is_valid();
       —— 「安装横幅」严格路径要求显式 start_url；
          「添加到主屏幕」菜单（universal install）走宽松路径，只要有 manifest 就通过。

    4) iOS Safari：完全忽略 start_url，始终用当前页面 URL；动态改写 manifest 无效。

    所以：**单份 manifest + 省略 start_url = 各页从自己启动**，正好满足需求。

    ⚠️ 但必须显式写 `id`！
       省略 id 时，浏览器用 start_url 推导应用身份（规范 §1.11 第 1 步：
       "Set manifest["id"] to manifest["start_url"]"）。
       而 start_url = 当前页 URL —— 于是从不同页面安装会得到**不同的 app id**，
       等于装出 46 个独立应用。显式写死 id 后，无论从哪页安装都是同一个应用。

用法：
    python scripts\\gen_manifests.py           # 同步页面引用 + 校验 manifest
    python scripts\\gen_manifests.py --check   # 只校验，不改文件
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HTML_DIR = os.path.join(ROOT, 'html')

# 唯一那份 manifest，放在站点根 —— 相对路径统一相对站点根解析，
# 与「哪个页面引用它」无关，换域名/子路径部署都不会失效
MANIFEST = 'manifest.json'

# 各页面 <link rel="manifest"> 该写的 href：
#   根目录页面 → ./manifest.json
#   html/ 下   → ../manifest.json
HREF_ROOT = './manifest.json'
HREF_HTML = '../manifest.json'

# 用来切短名的分隔符（取第一个分隔符之前的部分）
SEPS = ['·', '|', '｜', ' - ', ' — ', '－']


def page_list():
    """所有需要同步 manifest 引用的页面：根目录的 index.html / x.html + html/ 下全部"""
    out = []
    for name in ('index.html', 'x.html'):
        p = os.path.join(ROOT, name)
        if os.path.isfile(p):
            out.append(p)
    for fn in sorted(os.listdir(HTML_DIR)):
        if fn.endswith('.html'):
            out.append(os.path.join(HTML_DIR, fn))
    return out


def parse_page(path):
    """取页面的 title"""
    s = open(path, encoding='utf-8').read()
    title = '(未命名)'
    m = re.search(r'<title>(.*?)</title>', s, re.S)
    if m:
        title = re.sub(r'\s+', ' ', m.group(1)).strip()
    return title


def short_name(title):
    """从完整标题里取短名（iOS 主屏 12 字符上限）。"""
    s = title
    for sep in SEPS:
        if sep in s:
            s = s.split(sep)[0]
            break
    s = s.strip()
    if not s:
        s = title.strip()
    if len(s) > 12:
        s = s[:12]
    return s


def manifest_href(html_path):
    """页面里 <link rel="manifest"> 该写的相对路径。

    注意是相对**页面自己所在目录**，不是相对站点根。
    html/tool-paint.html 与根目录的 manifest.json 不同目录，
    所以要写 ../manifest.json；
    写成 manifest.json 会被解析成 html/manifest.json → 404。
    """
    rel = os.path.relpath(html_path, ROOT).replace('\\', '/')
    depth = rel.count('/')
    return HREF_ROOT if depth == 0 else HREF_HTML


def patch_html(html_path):
    """更新页面里的 manifest 引用 + apple 主屏标题。

    ⚠️ 脚本要能**重复执行**（幂等），且不能破坏页面：
    做法是「先把所有 PWA 相关的行整行删掉，再按固定模板整体插入」。
    早期版本用正则定位插入点，匹配到的是标签开头而不是整行，
    插入时把 <meta ...> 从中间劈开了，页面直接损坏。
    """
    s = open(html_path, encoding='utf-8').read()
    orig = s

    # 1) 整行删除所有 PWA 相关标签
    s = re.sub(r'[ \t]*<link\s+rel=["\']manifest["\'][^>]*>[ \t]*\r?\n?', '', s)
    s = re.sub(r'[ \t]*<meta\s+name=["\']apple-mobile-web-app-capable["\'][^>]*>[ \t]*\r?\n?', '', s)
    s = re.sub(r'[ \t]*<meta\s+name=["\']apple-mobile-web-app-status-bar-style["\'][^>]*>[ \t]*\r?\n?', '', s)
    s = re.sub(r'[ \t]*<meta\s+name=["\']apple-mobile-web-app-title["\'][^>]*>[ \t]*\r?\n?', '', s)

    # 1.5) 清早期版本把标签劈开后留下的尾巴（如 `... content="yes">` 挂在行尾）
    s = re.sub(r'[ \t]*content=["\']yes["\']>[ \t]*\r?\n?', '', s)

    # 1.6) 清旧版插入的注释（新版会自带一行，避免注释重复堆积）
    s = re.sub(r'[ \t]*<!--\s*iOS 全屏[^\n]*-->[ \t]*\r?\n?', '', s)

    # 2) 整体插入 PWA 块 —— 放在 <title> 之后（head 里的合法位置）
    href = manifest_href(html_path)
    short = short_name(parse_page(html_path))
    block = (
        '  <link rel="manifest" href="%s">\n'
        '  <!-- iOS 全屏：加到主屏幕后按 standalone 运行 -->\n'
        '  <meta name="apple-mobile-web-app-capable" content="yes">\n'
        '  <meta name="apple-mobile-web-app-status-bar-style" content="default">\n'
        '  <meta name="apple-mobile-web-app-title" content="%s">\n'
    ) % (href, short)

    anchor = re.search(r'[ \t]*<title>.*?</title>[ \t]*\r?\n', s, re.S)
    if anchor:
        s = s[:anchor.end()] + block + s[anchor.end():]
    else:
        anchor = re.search(r'<head[^>]*>', s)
        if anchor:
            s = s[:anchor.end()] + '\n' + block + s[anchor.end():]

    if s != orig:
        open(html_path, 'w', encoding='utf-8').write(s)
        return True
    return False


def check_manifest():
    """校验唯一那份 manifest 的关键字段"""
    mp = os.path.join(ROOT, MANIFEST)
    if not os.path.isfile(mp):
        return ['%s 不存在' % MANIFEST]

    problems = []
    try:
        d = json.load(open(mp, encoding='utf-8'))
    except Exception as e:
        return ['%s 不是合法 JSON：%s' % (MANIFEST, e)]

    # ⚠️ 关键：不能有 start_url —— 有了它启动路径就固定了，
    #    「从当前页启动」的效果就没了
    if 'start_url' in d:
        problems.append('manifest.json 不应包含 start_url'
                        '（省略它浏览器才会用「当前页 URL」）')

    # 必须有 id —— 否则应用身份跟着 start_url 变，
    # 从不同页面安装会得到不同应用
    if 'id' not in d:
        problems.append('manifest.json 缺少 id'
                        '（省略 id 时身份 = start_url = 当前页，会装出多个应用）')

    # scope 要覆盖全站，否则从子页安装后跳回首页会「离开应用」
    scope = d.get('scope', '')
    if scope not in ('./', '/'):
        problems.append('scope 应为 "./" 或 "/"，当前是 %r' % scope)

    # 必需字段
    if not (d.get('name') or d.get('short_name')):
        problems.append('缺少 name / short_name')
    if d.get('display') not in ('standalone', 'fullscreen', 'minimal-ui'):
        problems.append('display 应为 standalone / fullscreen / minimal-ui')
    sizes = {i.get('sizes') for i in d.get('icons', [])}
    for need in ('192x192', '512x512'):
        if need not in sizes:
            problems.append('icons 缺少 %s' % need)

    return problems


def check_pages(pages):
    """校验各页面引用的 manifest 路径是否正确"""
    problems = []
    for html_path in pages:
        s = open(html_path, encoding='utf-8').read()
        want = manifest_href(html_path)
        rel = os.path.relpath(html_path, ROOT).replace('\\', '/')
        m = re.search(r'<link\s+rel=["\']manifest["\']\s+href=["\']([^"\']+)["\']', s)
        if not m:
            problems.append('%s 没有 <link rel="manifest">' % rel)
        elif m.group(1) != want:
            problems.append('%s manifest 引用应为 %s，当前 %s' % (rel, want, m.group(1)))
        # iOS 主屏名必须与页面标题短名一致
        short = short_name(parse_page(html_path))
        mt = re.search(r'<meta\s+name=["\']apple-mobile-web-app-title["\']\s+content=["\']([^"\']*)["\']', s)
        if not mt:
            problems.append('%s 缺少 apple-mobile-web-app-title' % rel)
        elif mt.group(1) != short:
            problems.append('%s 主屏名应为 %r，当前 %r' % (rel, short, mt.group(1)))
    return problems


def check_redundancy():
    """检查是否还残留多份 manifest"""
    leftovers = []
    for fn in os.listdir(ROOT):
        if fn.endswith('.manifest.json'):
            leftovers.append(fn)
    if os.path.isdir(HTML_DIR):
        for fn in os.listdir(HTML_DIR):
            if fn.endswith('.manifest.json'):
                leftovers.append('html/' + fn)
    return leftovers


def main():
    check_only = '--check' in sys.argv
    pages = page_list()

    if not check_only:
        for html_path in pages:
            patch_html(html_path)

    problems = check_manifest()
    problems += check_pages(pages)
    for f in check_redundancy():
        problems.append('残留冗余 manifest：%s（应删除）' % f)

    if problems:
        print('✗ 发现 %d 个问题：' % len(problems))
        for p in problems[:25]:
            print('    %s' % p)
        if len(problems) > 25:
            print('    …还有 %d 条' % (len(problems) - 25))
        if not check_only:
            print('  → 修完再执行一次：python scripts\\gen_manifests.py')
        return 1

    if check_only:
        print('✓ manifest 方案一致（1 份 manifest + %d 个页面引用）' % len(pages))
    else:
        print('✓ 已同步 %d 个页面，manifest 单份方案生效' % len(pages))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
