#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""生成 html/dashboard.html 的数据（docs/ 文档 + 藏书 + 独立页面）。

用法：
    python scripts/gen_dashboard_data.py

产出：
    html/_dash_data.json   （聚合 + 逐篇明细 + 藏书抽样 + 页面描述）
    并把紧凑 JSON 内联替换回 html/dashboard.html 的 `const DATA = ...;` 行。
"""
import calendar
import json
import os
import re
import sys
from collections import Counter, OrderedDict
from datetime import date, timedelta
from html.parser import HTMLParser
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
DOCS = BASE / 'docs'
HTML = BASE / 'html'
OUT_JSON = HTML / '_dash_data.json'
DASH = HTML / 'dashboard.html'
BOOKS = DOCS / '电子资源' / 'books.json'

CAT_ORDER = ['软考', '高性价比', '讲话稿', '申论', '寓言故事', '视频文案', '其他']
SOFT_ORDER = ['信息系统项目管理师', '系统集成项目管理工程师', '系统架构设计师',
              '系统分析师', '信息系统管理工程师', '信息系统监理师', '系统规划与管理师']
PAGE_GROUPS = ['工具', '视觉', '游戏', '其他']

RE_H1 = re.compile(r'^#\s+(.+)$')
RE_SOFT_TOPIC = re.compile(r'^###\s+(?:\d+[\.、．]\s*)?(.+)$')
RE_DATE = re.compile(r'^(\d{4}-\d{2}-\d{2})')


def clean(s):
    s = re.sub(r'^#+\s*', '', s).strip()
    s = s.replace('**', '').replace('`', '')
    s = re.sub(r'\s+', ' ', s)
    return s.strip(' #')


def nonblank_lines(text, limit=None):
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    return lines[:limit] if limit else lines


def first_h1(lines):
    for l in lines[:12]:
        m = RE_H1.match(l)
        if m:
            return clean(m.group(1))
    return ''


def category_of(rel):
    if rel == '电子资源.md' or rel == '高性价比.md' or rel.startswith('示例/'):
        return '其他'
    top = rel.split('/')[0]
    return top if top in CAT_ORDER else '其他'


def extract_title(cat, rel, stem, text):
    lines = nonblank_lines(text, 120)
    if cat == '软考':
        for l in lines[:80]:
            m = RE_SOFT_TOPIC.match(l)
            if m:
                return clean(m.group(1))
        h = first_h1(lines)
        return h or stem
    if cat == '寓言故事':
        h = first_h1(lines)
        if '·' in h:
            return h.split('·', 1)[1].strip()
        return h or stem
    if cat == '申论':
        h = first_h1(lines)
        m = re.search(r'(\d{1,2})月(\d{1,2})日', h)
        if m:
            return '申论每日一练 · %d月%d日' % (int(m.group(1)), int(m.group(2)))
        return h or stem
    if cat == '讲话稿':
        return first_h1(lines) or stem
    if cat == '视频文案':
        m = re.search(r'「([^」]+)」', text)
        if m:
            return re.sub(r'\s+', ' ', m.group(1)).strip()
        return first_h1(lines) or stem
    # 高性价比 / 其他
    return first_h1(lines) or stem


def scan_docs():
    docs = []  # {cat, date, title, rel, full, chars, subj}
    for root, _dirs, files in os.walk(DOCS):
        for fn in files:
            if not fn.endswith('.md'):
                continue
            p = Path(root) / fn
            rel = p.relative_to(DOCS).as_posix()
            cat = category_of(rel)
            text = p.read_text(encoding='utf-8', errors='ignore')
            chars = len(re.sub(r'\s', '', text))
            m = RE_DATE.match(fn)
            dt = m.group(1) if m else ''
            stem = fn[:-3]
            title = extract_title(cat, rel, stem, text)
            full = rel[:-3]  # 去掉 .md
            rel_in_cat = full if cat == '其他' else full[len(cat) + 1:]
            subj = ''
            if cat == '软考':
                d = rel_in_cat.split('/')[0]
                subj = re.sub(r'^（[高中]级）', '', d)
            docs.append({
                'cat': cat, 'date': dt, 'title': title, 'rel': rel_in_cat,
                'full': full, 'chars': chars, 'subj': subj,
            })
    return docs


def parse_head(path):
    class P(HTMLParser):
        def __init__(self):
            super().__init__()
            self.title = ''
            self.desc = ''
            self._t = False

        def handle_starttag(self, tag, attrs):
            if tag == 'title':
                self._t = True
            elif tag == 'meta':
                d = dict(attrs)
                if d.get('name') == 'description':
                    self.desc = d.get('content', '')

        def handle_endtag(self, tag):
            if tag == 'title':
                self._t = False

        def handle_data(self, data):
            if self._t:
                self.title += data

    p = P()
    p.feed(path.read_text(encoding='utf-8', errors='ignore'))
    return p.title.strip(), p.desc.strip()


def scan_htmls():
    items = []
    for f in sorted(os.listdir(HTML)):
        if not f.endswith('.html') or f == 'dashboard.html':
            continue
        if f.startswith('game-'):
            g = '游戏'
        elif f.startswith('tool-'):
            g = '工具'
        elif f.startswith('visual-'):
            g = '视觉'
        else:
            g = '其他'
        title, desc = parse_head(HTML / f)
        items.append({'f': f, 't': title or f[:-5], 'g': g, 'd': desc})
    # 与原数据一致的排序：按文件名（game -> guwen/search -> tool -> visual）
    return items


def scan_books():
    raw = json.loads(BOOKS.read_text(encoding='utf-8'))
    cat_cnt = Counter(b.get('category', '未分类') for b in raw)
    author_cnt = Counter(b.get('author', '佚名') for b in raw)

    cat_buckets = {}
    author_buckets = {}
    for b in raw:
        c = b.get('category', '未分类')
        a = b.get('author', '佚名')
        if c not in cat_buckets:
            cat_buckets[c] = []
        if len(cat_buckets[c]) < 12:
            cat_buckets[c].append([b.get('title', ''), a, b.get('link', '')])
        if a not in author_buckets:
            author_buckets[a] = []
        if len(author_buckets[a]) < 5:
            author_buckets[a].append([b.get('title', ''), a, b.get('link', '')])

    top_cats = cat_cnt.most_common(12)
    top_authors = author_cnt.most_common(10)
    return {
        'total': len(raw),
        'authors': len(author_cnt),
        'cats': len(cat_cnt),
        'top': [{'name': n, 'v': v} for n, v in top_cats],
        'catList': [{'n': n, 'v': v, 'b': cat_buckets[n]} for n, v in top_cats],
        'authorList': [{'n': n, 'v': v, 'b': author_buckets[n]} for n, v in top_authors],
    }


def month_range(d0, d1):
    y, m = d0.year, d0.month
    out = []
    while (y, m) <= (d1.year, d1.month):
        out.append((y, m))
        m += 1
        if m > 12:
            m = 1
            y += 1
    return out


def main():
    docs = scan_docs()
    cat_counts = Counter(d['cat'] for d in docs)
    cat_chars = Counter()
    for d in docs:
        cat_chars[d['cat']] += d['chars']

    cats = []
    for name in CAT_ORDER:
        c = cat_counts.get(name, 0)
        ch = cat_chars.get(name, 0)
        cats.append({'n': name, 'c': c, 'w': round(ch / 10000.0, 1), 'chars': ch})

    # 逐篇明细（按分类分组，组内按日期倒序，无日期排最后）
    detail = {}
    for name in CAT_ORDER:
        rows = [[d['date'], d['title'], d['full'], d['chars']] for d in docs if d['cat'] == name]
        rows.sort(key=lambda r: r[2])
        rows.sort(key=lambda r: r[0], reverse=True)
        detail[name] = rows

    dated = [d for d in docs if d['date']]
    date_counts = Counter(d['date'] for d in dated)
    dated_total = len(dated)

    # 月度
    all_dates = sorted(date_counts)
    dmin = date.fromisoformat(all_dates[0])
    dmax = date.fromisoformat(all_dates[-1])
    monthly = []
    for y, m in month_range(dmin, dmax):
        key = '%04d-%02d' % (y, m)
        monthly.append({'m': '%02d' % m, 'v': sum(v for k, v in date_counts.items() if k.startswith(key))})
    if all_dates[0][:7] != all_dates[-1][:7] and len(all_dates) > 0:
        # 跨年时 m 字段需要年份；当前数据为单年，保留 m
        pass

    # 日历热力图：覆盖首月 1 日至末月月末
    cal_start = dmin.replace(day=1)
    last_day = calendar.monthrange(dmax.year, dmax.month)[1]
    cal_end = dmax.replace(day=last_day)
    total_days = (cal_end - cal_start).days + 1
    daily = []
    for i in range(total_days):
        k = (cal_start + timedelta(days=i)).isoformat()
        daily.append(date_counts.get(k, 0))

    # 连续记录
    active = len(date_counts)
    span = (dmax - dmin).days + 1
    best = cur = run = 0
    day = dmin
    while day <= dmax:
        if day.isoformat() in date_counts:
            run += 1
            if run > best:
                best = run
        else:
            run = 0
        day += timedelta(days=1)
    day = dmax
    while day.isoformat() in date_counts:
        cur += 1
        day -= timedelta(days=1)

    # 软考科目
    soft_subs = []
    for name in SOFT_ORDER:
        sel = [d for d in docs if d['cat'] == '软考' and d['subj'] == name]
        soft_subs.append({'n': name, 'c': len(sel), 'w': round(sum(x['chars'] for x in sel) / 10000.0, 1)})
    soft_total_chars = sum(x['chars'] for x in docs if x['cat'] == '软考')

    # 最近更新：按日期倒序取 12 篇
    cat_idx = {n: i for i, n in enumerate(CAT_ORDER)}
    recent_src = sorted(dated, key=lambda d: (d['date'], -cat_idx.get(d['cat'], 99), d['full']), reverse=True)
    recent = []
    for d in recent_src[:12]:
        recent.append({'d': d['date'][5:], 'cat': d['cat'], 't': d['title'], 'date': d['date'], 'full': d['full']})

    today_items = [{'cat': d['cat'], 't': d['title']} for d in recent_src if d['date'] == dmax.isoformat()]

    htmls = scan_htmls()
    html_groups = Counter(p['g'] for p in htmls)

    books = scan_books()

    chars_total = sum(d['chars'] for d in docs)
    data = OrderedDict()
    data['updated'] = dmax.isoformat()
    data['docs'] = {
        'total': len(docs),
        'dated': dated_total,
        'chars': chars_total,
        'charsWan': round(chars_total / 10000.0, 1),
        'cats': cats,
        'detail': detail,
    }
    data['monthly'] = monthly
    data['daily'] = daily
    data['dailyStart'] = cal_start.isoformat()
    data['dailyEnd'] = cal_end.isoformat()
    data['streak'] = {
        'best': best,
        'cur': cur,
        'active': active,
        'span': span,
        'avg': round(dated_total / span, 2),
    }
    data['soft'] = {
        'total': sum(s['c'] for s in soft_subs),
        'charsWan': round(soft_total_chars / 10000.0, 1),
        'subs': soft_subs,
    }
    data['books'] = books
    data['htmls'] = {
        'total': len(htmls),
        'groups': {g: html_groups.get(g, 0) for g in PAGE_GROUPS},
        'items': htmls,
    }
    data['recent'] = recent
    data['today'] = {'date': dmax.isoformat(), 'count': len(today_items), 'items': today_items}

    OUT_JSON.write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')

    # 内联回 dashboard.html
    html = DASH.read_text(encoding='utf-8')
    new_line = 'const DATA = ' + json.dumps(data, ensure_ascii=False, separators=(',', ':')) + ';'
    html2, n = re.subn(r'^const DATA = .*;[ \t]*$', lambda m: new_line, html, count=1, flags=re.M)
    if n != 1:
        print('ERROR: 未找到 const DATA 行，未写回 dashboard.html', file=sys.stderr)
        sys.exit(1)
    desc = ('知识库数据大屏：%d 篇文档、%.1f 万字、2.4 万册电子书与 %d 个独立页面的实时可视化总览。'
            % (len(docs), chars_total / 10000.0, len(htmls)))
    html2, m = re.subn(r'(<meta name="description" content=")[^"]*(">)',
                       lambda x: x.group(1) + desc + x.group(2), html2, count=1)
    if m != 1:
        print('WARN: 未找到 meta description，未更新描述', file=sys.stderr)
    DASH.write_text(html2, encoding='utf-8')

    print('docs: %d (dated %d) chars %d (%.1f 万字)' % (len(docs), dated_total, chars_total, chars_total / 10000.0))
    print('cats:', ', '.join('%s=%d' % (c['n'], c['c']) for c in cats))
    print('soft:', ', '.join('%s=%d' % (s['n'], s['c']) for s in soft_subs))
    print('streak:', data['streak'], '| daily max', max(daily), '| monthly max', max(x['v'] for x in monthly))
    print('recent:', len(recent), 'today:', data['today']['count'], '| htmls:', len(htmls), dict(html_groups))
    print('books:', books['total'], 'cats', books['cats'], 'authors', books['authors'])
    print('json bytes:', OUT_JSON.stat().st_size, '| dashboard bytes:', DASH.stat().st_size)


if __name__ == '__main__':
    main()
