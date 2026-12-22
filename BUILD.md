# 知识库搭建与维护说明

> 写给「半年后想改东西、但忘了当时怎么想的」的自己：怎么搭的、用什么、菜单含义、怎么维护。全站纯静态，改完记得硬刷（7.6）。

---

## 1. 项目性质

`C:\Users\42692\WorkBuddy\Claw\knowledge-base` 是**纯静态**个人知识库，托管 GitHub Pages（`noteveryx/noteveryx.github.io`），无后端、无数据库、不依赖付费服务。主站由 markdown + docsify 自动渲染；另有 **45 个不经过 docsify 的独立页面**（工具 / 视觉 / 游戏 / 阅读 / 检索），统一从 `x.html` 进入，逐页说明见 7.7。

---

## 2. 技术栈

| 类别 | 用了什么 | 备注 |
| --- | --- | --- |
| 静态站点引擎 | **docsify**（`assets/js/docsify.min.js`） | 客户端渲染 markdown，无构建步骤 |
| 主题样式 | **docsify-vue** 主题（`assets/css/vue.css`）+ `index.html` 内 `<style>` 兜底 | |
| 客户端能力 | 纯 JS 插件 | docsify 钩子 `window.$docsify.plugins.push(fn)` |
| 侧栏维护脚本 | **Python 3**（`update_sidebar.py`） | stdlib-only，无第三方依赖 |
| 工作流自动化 | **workbuddy**（`.workbuddy/`，每天 10:30 跑维护脚本 + 同步乐享 / WorkBuddy 资料库） | 由 Claw 项目托管；自动化任务禁止任何 git 操作（见 6.1） |
| 搜索引擎 | 自定义 docsify 插件 `ebook-search.js`（电子资源）、`living-better-search.js`（高性价比）；全站检索独立成页 `html/search.html`（自建索引） | docsify 全局搜索已停用：语料约 20MB（现 1159 篇 md）→ 索引约 13MB，超 localStorage 10MB 配额，且每次开首页重抓 900+ 篇 |
| 数据集 | `assets/json/books.json`（24,071 条电子书，7.45 MB）、`assets/json/living-better.json`（34 章元数据，~20 KB） | 静态查询，无需服务器；体积与压缩见 7.9 |
| 独立页面 | 原生 HTML + CSS + JS，`html/` 下 45 个页面 + `x.html` 导航 | 不经过 docsify；共享能力在 `assets/css/*-kit.css` + `assets/js/*-kit.js`（见 7.7.5） |
| 页面翻译 | **translate.js**（由 `assets/js/translate-kit.js` 封装） | 三源串行回退加载；Edge 直连通道，无需 API Key（见 7.8.1） |
| 移动端工具坞 | **dock-kit.js**（自研） | 窄屏把悬浮按钮收进可折叠坞，桌面端自动还原（见 7.8.2） |

---

## 3. 目录结构

```
knowledge-base/
├── BUILD.md                   # 本说明
├── index.html                 # docsify 入口；自定义 <style> + 插件 <script> 都在此
├── README.md                  # docsify 首页（自动维护：今日新增 + 统计 + 地址）
├── _sidebar.md                # 左侧导航（自动维护）
├── update_sidebar.py          # 侧栏 + README 维护脚本
├── sync_video_scripts.py      # 视频文案目录兼容同步 + 命名校验（2026-11-23 迁移后可留可弃；未跟踪、被 .gitignore 忽略）
├── x.html                     # 独立页面导航（6 个板块，自带主题与检索）
├── manifest.json              # PWA 清单（根目录单份，全站共用）—— 见 7.10.4
├── sw.js                      # Service Worker（离线 + 缓存策略）—— 见 7.10
├── .nojekyll                  # 空文件，阻止 GitHub Pages 走 Jekyll 构建
├── .gitignore                 # 忽略 .workbuddy/、__pycache__/、sync_video_scripts.py 等
├── outputs/                   # 视频文案旧输出目录（现已空；见 4.7）
├── __pycache__/               # Python 字节码缓存（忽略）
├── .workbuddy/                # 自动化任务与日志（42 个文件已入库；被 .gitignore 写入但仍跟踪）—— 见 6.1
│   ├── automations/automation-1779846467008/memory.md   # 逐轮详细执行记录
│   ├── memory/MEMORY.md       # 长期约定（四步流程、禁 git、收敛判据）
│   ├── memory/<YYYY-MM-DD>.md # 每日执行日志
│   ├── cache/                 # 任务缓存
│   └── tmp_lx/                # 临时脚本与进度文件（decrypt_lx.py 等）
├── scripts/                   # 9 个维护/校验脚本（说明见下）
│   ├── gen_manifests.py       # 同步各页 manifest 引用 + 校验（幂等，支持 --check）
│   ├── make_pwa_icons.py      # 从 logo.png 生成 192/512 图标（纯标准库）
│   ├── restore_backlinks.py   # 恢复高性价比章节回链
│   ├── round_favicon.py       # favicon 切圆角（PIL，路径为旧版 assets/favicon.*）
│   ├── ruankao_coverage.py    # 软考（中项）考纲覆盖度（18 章）
│   ├── ruankao_wrongbook.py   # 软考（中项）错题本 + 五类错因 + 回炉调度
│   ├── sync_to_lexiang.py     # 知识库 → 乐享 全量/增量（支持 --verify）
│   ├── sync_to_library.py     # docs/ → WorkBuddy 资料库（支持 --verify / --dry-run）
│   └── verify_choices.py      # 选择题质量校验
├── html/                      # 独立页面（45 个，不走 docsify）—— 见 7.7
│   ├── search.html            # 全站文档检索（索引存 IndexedDB）
│   ├── guwen-shijian.html     # 阅读页（古文十篇，全文注音 + 译文，自带宣纸主题）
│   ├── tool-*.html   ×15      # 工具页（toolbox 骨架）
│   ├── visual-*.html ×15      # 视觉页（全屏 canvas + 调色盘）
│   ├── game-hub.html          # 游戏中心
│   └── game-*.html   ×12      # 游戏页（game-kit 骨架）
├── assets/
│   ├── css/                   # vue.css / themes.css / theme-kit.css / toolbox.css
│   │                          # game-kit.css / game-theme.css / palette-kit.css
│   │                          # text-kit.css / tools-slot.css
│   ├── js/                    # docsify.min.js / sidebar-collapse.min.js / docsify-copy-code.min.js / zoom-image.min.js
│   │                          # ebook-search.js / living-better-search.js
│   │                          # theme-kit.js / toolbox.js / game-kit.js / palette-kit.js
│   │                          # fs-kit.js / save-kit.js / text-kit.js / quotes-data.js / qrcode.js
│   │                          # nav-kit.js / dock-kit.js / translate-kit.js / pwa-kit.js
│   │                          # hls.min.js / panel-kit.js
│   ├── fonts/                 # 本地 woff2（Source Sans Pro ×3 + Roboto Mono，~56 KB）
│   ├── image/                 # favicon-round.png / logo.png / pwa-192x192.png / pwa-512x512.png
│   │                          # qr-alipay.png / qr-wechat.png
│   └── json/                  # books.json / living-better.json
└── docs/                      # 全部 markdown 内容（子目录 = 栏目）
    ├── 电子资源.md            # 单页入口（ebook-search.js 渲染）
    ├── 电子资源/              # 仅 books.json（无 .md，不进侧栏）
    ├── 高性价比.md            # 单页入口（living-better-search.js 渲染）
    ├── 高性价比/              # 34 章（01-不要早死.md … 34-家里的常备药别吃出事.md）
    ├── 寓言故事/              # 52 个 *.md
    ├── 申论/                  # 117 个 *.md（2026-XX-XX.md）
    ├── 讲话稿/                # 120 个 *.md
    ├── 视频文案/              # 75 个 *.md（2026-XX-XX.md）
    ├── 软考/                  # 758 个 *.md；当前磁盘仅 7 个科目子目录（97~130 篇/科）
    │   ├── （中级）系统集成项目管理工程师/   # 130
    │   ├── （高级）信息系统项目管理师/       # 125
    │   ├── （中级）信息系统监理师/           # 99
    │   ├── （中级）信息系统管理工程师/       # 101
    │   ├── （高级）系统分析师/               # 102
    │   ├── （高级）系统架构设计师/           # 104
    │   └── （高级）系统规划与管理师/         # 97
    └── 示例/                  # 1 个使用指南
```

---

## 4. 每个菜单都是干什么的

侧栏从上到下：

### 4.1 首页（`* [首页](/)`）
回到 `README.md`：今日新增 + 总文章数 + 最后更新日期 + 仓库地址。

### 4.2 电子资源（`docs/电子资源.md`）
单页入口：全库搜索框（24,071 本电子书，标题/作者/分类）+ 「热门分类」chips（top 30，按数量降序）。UI 由 `ebook-search.js` 在 `doneEach` 钩子渲染，数据 `assets/json/books.json`。**已锁定**（第 6 节）。页面自带 `#ebook-categories` 容器（L23）；若被误删，`renderCategories()` 会静默 return，分类 chips 不显示（见 7.9）。

### 4.3 高性价比（`高性价比` + 34 章）
单页入口 + 34 章节目录：搜索框（标题/摘要过滤）+ 34 张卡片。UI 由 `living-better-search.js` 渲染，数据 `assets/json/living-better.json`。**章节按编号正序**（阅读顺序有意义）。**已锁定**。

### 4.4 寓言故事
寓言/故事类笔记，目前 **52** 篇，侧栏按栏目整体列出，无单页入口。

### 4.5 申论
公考笔记，`docs/申论/2026-XX-XX.md`，侧栏日期**倒序**，目前 **117** 篇。

### 4.6 讲话稿
领导讲话/致辞，按日期倒序，目前 **120** 篇。

### 4.7 视频文案
`docs/视频文案/<YYYY-MM-DD>.md`，侧栏日期倒序，目前 **75** 篇。2026-11-23 由 `outputs/视频文案/` 迁到 `docs/视频文案/`；根目录 `sync_video_scripts.py` 保留两个职能：旧目录有残留时同步变更进 `docs/视频文案/`；校验命名规范与空文件（支持 `--dry-run`）。

### 4.8 软考
按级别/科目分目录，顺序由 `update_sidebar.py` 的 `SOFT_EXAM_ORDER` 控制：

```
（中级）系统集成项目管理工程师 → （高级）信息系统项目管理师 → （中级）信息系统监理师
→ （中级）信息系统管理工程师 → （高级）系统分析师 → （高级）系统架构设计师 → （高级）系统规划与管理师
```

共 **758** 篇。`SOFT_EXAM_MIDDLE_ORDER` 是 `SOFT_EXAM_ORDER` 的兼容别名（历史上只管中级 3 科）。加新科目改 `SOFT_EXAM_ORDER`。`HIDDEN_SIDEBAR_DIRS = {'（高级）网络规划设计师'}` 中的目录**隐藏不删盘**：不进侧栏、手动删 `_sidebar.md` 无效（脚本会重算），但 README 统计照常计算（只有 `build_directory_map()` 跳过）；当前 `docs/软考/` 只有上面 7 个子目录，无该隐藏目录。

### 4.9 示例
给新人/未来的自己的一份使用指南，仅 1 个 md。

### 4.10 独立页面入口（`x.html`）
站点根路径的 `x.html`（不在 docsify 侧栏）。6 个 section：

| section | 数量 | 内容 |
| --- | --- | --- |
| `sec-common` 常用工具 | 13 | 全站搜索、古文十篇、翻译工具、外部工具导航、文本工具箱、文本对比、二维码、快捷复制、句子收藏、素材库、番茄钟、待机展示、护航社 |
| `sec-create` 创作 | 8 | 图片处理台、画板、手写板、取色器、渐变配色、曼陀罗、句子海报、像素头像 |
| `sec-ambient` 氛围屏 | 6 | 极光、星空漫游、雨夜玻璃、实时天光、雪落、噪声壁纸 |
| `sec-inter` 交互视觉 | 5 | 波浪点阵、分形缩放、粒子引力场、文字形变、粒子文字 |
| `sec-games` 小游戏 | 13 | 游戏中心 + 12 个游戏 |
| `sec-nav` 快捷导航 | 30 | 外部站点直达（8 个 `nav-group`） |

共 **45 张 `.sp-card`**（13/8/6/5/13 + 30 个 `nav-link`，8 个 `nav-group`）；目录按 `.sp-section` 动态生成，改 section id 不用动代码。页面自带：主题切换（7 套，存 `tk_theme`，自绘面板 + 内联 7 套变量，**未引 `theme-kit.js`/`themes.css`**）、页面翻译（`kb_translate_lang`）、悬浮目录（6 板块 + 回顶，锚点 `#sec-common`…`#sec-nav`）、图标徽章、滚动入场、时间 + 两地天气。**不引 `nav-kit.js`**。手机端由 `dock-kit` 收进折叠坞（见 7.8.2）。

---

## 5. 内容是如何维护的

### 5.1 写一篇新内容

| 栏目 | 文件路径 |
| --- | --- |
| 寓言故事 | `docs/寓言故事/<名字>.md` |
| 申论 | `docs/申论/<YYYY-MM-DD>.md` |
| 讲话稿 | `docs/讲话稿/<YYYY-MM-DD>.md` |
| 视频文案 | `docs/视频文案/<YYYY-MM-DD>.md` |
| 软考 中级 | `docs/软考/（中级）<科目名>/<YYYY-MM-DD>.md` |
| 软考 高级 | `docs/软考/（高级）<科目名>/<YYYY-MM-DD>.md` |
| 示例 | `docs/示例/<名字>.md` |
| 高性价比章节 | `docs/高性价比/<NN-章节标题>.md` |

- **日期流栏目**（申论/讲话稿/视频文案/软考）：文件名 = 日期，否则可能不进当日「今日新增」。
- **章节流**（高性价比）：`NN-标题.md` 必须两位数编号，否则 `smart_sort_files` 会按字母序排。
- 文章首行可写副标题，不强求。

### 5.2 写完之后
`docs/` 下新建 `.md` **不会**自动进侧栏，要等每日 10:30 自动跑，或手动 `python update_sidebar.py`。

---

## 6. 侧栏 / 首页是如何更新的

### 6.1 自动化
workbuddy（`C:\Users\42692\WorkBuddy`）每天 **10:30** 跑，顺序四步 + 收尾日志：

```
0. python sync_video_scripts.py          # 视频文案目录校验/兼容同步（旧目录不存在则跳过）
1. python update_sidebar.py              # 重建 _sidebar.md 与 README.md 统计
2. python scripts\sync_to_lexiang.py     # 知识库 → 乐享（支持 --verify）
3. python scripts\sync_to_library.py     # docs/ → WorkBuddy 资料库（支持 --verify / --dry-run）
4. 写日志 .workbuddy/memory/<YYYY-MM-DD>.md；逐轮详录 automation-1779846467008/memory.md
```

- **自动化任务禁止任何 git 操作（commit/push）**；无“先备份”步骤，`_sidebar.md`/`README.md` 被改坏直接重跑脚本即自动恢复。
- **收敛判据**：侧栏链接数 == 本地正式 md 数 == 资料库节点数，且乐享缺口为 0；执行窗口内 `docs/` 持续产出，需核对文件 mtime 复跑，直至「连续 150 秒 `docs/` 无写入」。
- 同步要点见 `.workbuddy/memory/MEMORY.md`：乐享空间 `1a973c76f7c84028b822fa4b6c077d11`（14 目录映射、file/page 两类链路、三向合并）；资料库「我的资料」`HV4j4JS6RkOoajvb773w5N`（15 文件夹、断点续传）。同名条目内容变旧时原地更新。

### 6.2 手动跑

```powershell
cd C:\Users\42692\WorkBuddy\Claw\knowledge-base
python update_sidebar.py --dry-run   # 只预览，不写文件
python update_sidebar.py
```

`update_sidebar.py` 做的事：

1. **解析** `_sidebar.md` 为 `SIDEBAR_ENTRIES`（`home` / `manual` / `section`）。
2. **扫描** `docs/` 构造 `dir_map`：
   - 软考按 `SOFT_EXAM_ORDER`（全 7 科，`SOFT_EXAM_MIDDLE_ORDER` 为兼容别名）排序；
   - `HIDDEN_SIDEBAR_DIRS`（`{'（高级）网络规划设计师'}`）跳过，不进侧栏、不删盘（README 统计仍计入）；
   - 其他按 `natural_sort_key`；文件用 `smart_sort_files`（数字前缀升序、日期前缀降序）。
3. **生成** `_sidebar.md`：按 `SIDEBAR_ENTRIES` 渲染，再由 `reorder_global_sections()` 按
   `SIDEBAR_GLOBAL_ORDER = ['申论', '讲话稿', '电子资源', '高性价比', '寓言故事', '视频文案']` 全局重排（手改顺序会被纠正）；兜底补回 `LOCKED_ENTRIES`（首页/电子资源/高性价比）；末尾追加新目录。
4. **生成** `README.md`「今日新增」：顺序按 `HOME_TOP_LEVEL_ORDER` + `SOFT_EXAM_ORDER`（与侧栏一致）；`总文章数` 只统计 `docs/` 子目录内的 md（现 1157，比侧栏 md 链接数 1159 少顶层 `电子资源.md`、`高性价比.md` 两个单页入口）。

### 6.3 加新菜单 / 改菜单

| 我想 | 操作 |
| --- | --- |
| 加有 `.md` 的栏目 | `docs/外语笔记/` 放 `2026-XX-XX.md`，下次跑脚本自动出现在侧栏末尾 |
| 加单页入口菜单 | 1) 写 `docs/工具箱.md`；2) `_sidebar.md` 顶部加 `* [工具箱](docs/工具箱.md)`；3) 要永久保留就在 `LOCKED_ENTRIES` 加一条 |
| 调侧栏栏目顺序 | 改 `update_sidebar.py` 的 `SIDEBAR_GLOBAL_ORDER`（直接拖动 `_sidebar.md` 不保留） |
| 调「今日新增」科目顺序 | 改 `SOFT_EXAM_ORDER` 或 `HOME_TOP_LEVEL_ORDER` |
| 删某栏目（连目录） | 删 `docs/<栏目名>/`，下次跑脚本无痕消失 |
| 临时隐藏但留盘 | 把目录名加进 `HIDDEN_SIDEBAR_DIRS` |
| 删「电子资源」/「高性价比」 | 不能删——已锁定；真要删去 `LOCKED_ENTRIES` 删对应 entry |

### 6.4 锁定菜单

```python
LOCKED_ENTRIES = [
    {'kind': 'manual',  'line': '* [电子资源](docs/电子资源.md)', 'name': '电子资源'},
    {'kind': 'section', 'title': '高性价比', 'link': 'docs/高性价比.md', 'name': '高性价比'},
]
LOCKED_ENTRIES_AFTER_HIGHBILITY = []   # 历史机制，2026-11-23 起已并入 SIDEBAR_GLOBAL_ORDER
```

无论 `_sidebar.md` 怎么变，脚本保证**首页 + 电子资源 + 高性价比**存在且原位；缺失会重建并打印 `[lock] auto-restored: ...`。实测把 `_sidebar.md` 删到只剩首页，重跑后电子资源/高性价比自动恢复。

---

## 7. 自定义插件速查

### 7.1 `assets/js/ebook-search.js`
- 当前 hash 含「电子资源」时初始化；数据 `assets/json/books.json`（fallback `../assets/json/books.json` / `/assets/json/books.json`）。
- 渲染：搜索框 + 状态行 + 热门分类 chips（top 30，按数量降序）+ 结果列表（卡片 100 条上限）。
- 本地看：`python -m http.server 8765`，访问 `/#/docs/电子资源`。

### 7.2 `assets/js/living-better-search.js`
- 当前 hash 含「高性价比」时初始化；数据 `assets/json/living-better.json`。
- 渲染：搜索框 + 34 张章节卡片（编号升序）。

### 7.3 `index.html` 里的 `<style>`
- 一级菜单常驻加粗；子级细体 13px。
- 一级 `<a>` 和 `<p>` hover 时 `cursor:pointer` + 下划线；用 `:not(:has(ul))` 排除含子项的 `<p>`，避免下划线继承到子项。

### 7.4 `html/search.html`：全站文档检索

**为什么不用 docsify 自带搜索**：语料约 20MB（现 1159 篇）→ 索引约 13MB，超过 localStorage 10MB 配额；插件先写 `expires` 再写 `index`，index 失败后下次读到 `null` 抛 `TypeError`，表现为「第二次打开首页全局搜索彻底失效」。且每次开首页要重抓近千篇 md（约 20MB）。现已把搜索搬到独立页，首页零开销。

**工作方式**：读 `_sidebar.md` 拿全站清单（现 1159 个 md）→ 8 路并发抓取 + 本地 Markdown→纯文本 → 索引 gzip 压缩成一条记录存 IndexedDB → 再次打开先读缓存立即可搜，同时后台 `If-Modified-Since` 条件请求静默同步，只替换变更文件。

**实测（2026-11，882 篇口径；现 1159 篇，请求数与耗时约 +30%）**：首页 md 请求 **2 个**（README + _sidebar，移除搜索前 883 个）；首次建索引 882 篇/4.6MB 正文，**1.9~4.2 秒**可搜；二次打开 **285~750ms**，后台 882 个请求全命中 **304**。

**坑（改前先看）**：
- 正则行首/行尾空白只用 `[ \t]`，禁用 `\s`（含换行会跨行回溯，白吃 100+ 秒）。
- `pickTitle()` 按行扫、优先取 Markdown 标题（36 篇首行是回链），纯链接行在 fallback 时跳过。
- Markdown→纯文本 12 条正则同理用 `[ \t]`。
- 进度条刷 DOM 节流到约 8 次/秒。
- 抓文件一律 `cache: 'no-cache'`，否则 Windows 落盘+扫描拖到 2 分钟。
- 并发池每个请求独立结算 + 独立兜底（`runPool()`），不能让 promise 链推进进度（早期永远卡 875/882）。
- `window.__perf` 先 `window.__perf = window.__perf || {}`，否则严格模式下写属性抛错被 `try/catch` 吞掉。

### 7.5 工具箱布局规范（`assets/css/toolbox.css`）

1. **归一盒模型**：`.tb-page, .tb-page *, ::before, ::after { box-sizing: border-box; }`，否则 `width:100%` 的输入框溢出（文本对比曾各自溢出 26px）。
2. **移动端输入框字号 ≥ 16px**（`max-width:640px` 下 `.tb-ta/.tb-in/.tb-sel` 提到 16px），防 iOS Safari 聚焦放大；`checkbox/radio/file` 不在此列。
3. `input[type="range"]` 清掉 UA 的 `margin: 2px`，否则横向溢出 2px。
4. 卡片标题栏 `.tb-card-title`：`line-height:1.4; margin-bottom:16px; position:relative; z-index:1`，避免文字贴住下方边框显得被切。
5. `textarea` 设 `display:block`，去 UA 的基线间隙。
6. 窄屏 tab 用 `flex-wrap: wrap`，否则 390px 下最后一个被切掉一半。
7. 图片处理页 `buildPanel(panel, { paint, run })` 必须拆开：`paint` 纯绘制（`PREVIEW_MAX=1400`，实时预览）、`run` 才编码（`MAX_EDGE=4096`，`toBlob`）。参数区事件委托触发 `refreshPreview()`，一个 rAF 画一次。像素值（字号/坐标）乘 `workCanvas()` 的 `scale`；按钮类参数在回调里手动 `ui.refresh()`。

**验证方式**：Playwright（或 DevTools）扫 **320/360/390/414/480/640/768/1024/1280/1920 十档宽度 × 7 套主题**，查横向溢出、标题被压（间距 < 6px）、移动端输入框字号 < 16px。历史脚本 `layout-regress` 未入库，修复前 178 个问题、修复后 **0 个**。

### 7.6 修改自定义后
**`Ctrl+Shift+R` 硬刷**绕开缓存；改动大时 DevTools → Application → Clear storage 也清一下。

---

### 7.7 独立页面（`html/` 与 `x.html`）

`html/` 下 **45 个原生 HTML 页面**，不经过 docsify。改样式/加按钮先看 7.7.5。

#### 7.7.1 页面总览

| 分类 | 数量 | 文件 | 统一骨架 | 入口 |
| --- | --- | --- | --- | --- |
| 工具 | 15 | `tool-*.html` | `toolbox.css/js` + `theme-kit`（部分例外） | `x.html` → 常用工具 / 创作 |
| 视觉 | 15 | `visual-*.html` | 全屏 canvas + `palette-kit`（3 个例外见 7.7.3） | `x.html` → 创作 / 氛围屏 / 交互视觉 |
| 游戏 | 12 + 中心 | `game-*.html` | `game-kit.css/js` | `x.html` → 小游戏 / `game-hub.html` |
| 检索 | 1 | `search.html` | `toolbox.css`（只引 CSS，不引 `toolbox.js`） | `x.html` → 常用工具 |
| 阅读 | 1 | `guwen-shijian.html` | 自带宣纸主题（不引 `themes.css`/`theme-kit`），返回键 + `nav/translate/dock/pwa-kit` | `x.html` → 常用工具 |
| 导航 | 1 | `x.html` | 独立样式（顶栏 + 卡片网格） | 站点根路径 |

`<head>` 引用顺序固定：`viewport` → `theme-color` → favicon → `themes.css`（游戏页改用 `game-theme.css`；`tool-standby.html` 自带变量不引）→ 套件 CSS → **主题 boot 内联脚本** → `defer` 引各套件 JS（含 `nav-kit.js`）。boot 必须在 CSS 之后、`theme-kit.js` 之前，否则首屏闪默认色。例外：`tool-standby.html` 唯一故意不引 `nav-kit.js`（7.7.8）；`tool-delta-escort.html` 无主题引用、`guwen-shijian.html` 自带宣纸配色不引；`tool-web-nav.html` 不引 `fs-kit`/`toolbox`/`panel-kit`；`search.html` 不引 `fs-kit`/`pwa-kit`/`toolbox.js`。

#### 7.7.2 工具页（15 个）

| 文件 | 标题 | 做什么 / 关键依赖 |
| --- | --- | --- |
| `tool-qrcode.html` | 二维码生成 | 文本/链接→二维码，可下载；`qrcode.js`（本地无外链） |
| `tool-textbox.html` | 文本工具箱 | 字数统计、大小写、去重等 tab；`toolbox` |
| `tool-diff.html` | 文本对比 | 逐行差异；`toolbox` |
| `tool-image.html` | 图片处理台 | 压缩/旋转/水印/格式转换/切圆角；`paint`+`run` 双回调；`toolbox` |
| `tool-materials.html` | 素材库 | m3u8/图片链接卡片与网格，存 localStorage；跨域下载失败 `window.open` 兜底并提示；`toolbox` + `hls.min.js` |
| `tool-pomodoro.html` | 专注番茄钟 | 计时循环，记录存 localStorage；`toolbox` |
| `tool-eyedropper.html` | 取色器 · 对比度检测 | 屏幕取色、配色方案、WCAG 对比度；`palette-kit.js`（未引 `palette-kit.css`）+ `toolbox.css/js` |
| `tool-paint.html` | 画板 | 画笔/橡皮/填充/取色/撤销重做；`palette-kit` + `fs-kit`（不引 `theme-kit`） |
| `tool-handwriting.html` | 手写板 | 手写/描红；`palette-kit` + `fs-kit`（不引 `theme-kit`） |
| `tool-quote-copy.html` | 快捷复制 | 10 条常用文案一键复制；`theme-kit` + `fs-kit` |
| `tool-quotes.html` | 句子收藏 | 收藏/管理/导出；`save-kit` |
| `tool-standby.html` | 待机展示 | 时钟/日历/天气待机屏；**故意不引 `nav-kit.js`**，返回键手写并固定左上角；`theme-kit` + `fs-kit` |
| `tool-translate.html` | 翻译工具 | 自动检测源语种、内置 28 语互译（`LANGS` 28 条）、历史/互换；`toolbox` + `translate-kit` |
| `tool-web-nav.html` | 外部工具导航 · 工具哇 + 菜鸟工具 | 聚合 toolwa.com + jyshare.com（内联 `CATS`，1105 个工具）；`theme-kit` + `nav/translate/dock/pwa-kit`（无 `toolbox`/`fs-kit`/`panel-kit`） |
| `tool-delta-escort.html` | 护航社 | 独立活动页，5 套独立风格体系；`fs-kit` |

#### 7.7.3 视觉页（15 个）

| 文件 | 标题 / 做什么 |
| --- | --- |
| `visual-aurora.html` | 极光（可保存图片） |
| `visual-starfield.html` | 星空漫游 |
| `visual-rain.html` | 雨夜玻璃 |
| `visual-snow.html` | 雪落 |
| `visual-sky.html` | 实时天光（按时间/天气） |
| `visual-wave-grid.html` | 波浪点阵（属全屏页，但引了 `theme-kit`） |
| `visual-fractal.html` | 分形缩放 |
| `visual-constellation.html` | 粒子引力场 |
| `visual-text-warp.html` | 文字形变（`text-kit` 取词） |
| `visual-particle-text.html` | 粒子文字（`text-kit`） |
| `visual-poster.html` | 句子海报（`text-kit`，可下载） |
| `visual-mandala.html` | 曼陀罗 |
| `visual-gradient.html` | 渐变配色（复制 CSS） |
| `visual-noise.html` | 噪声壁纸 |
| `visual-pixel-avatar.html` | 像素头像 |

**12 个全屏视觉页**（aurora / constellation / fractal / mandala / noise / particle-text / rain / sky / snow / starfield / text-warp / wave-grid）统一为全屏 canvas + `body.idle` 闲置淡出 UI（触摸/移动唤醒，`.ui` 淡到 15%，触屏 45%），调色盘走 `palette-kit`，保存走 `save-kit`。**例外 3 页** `visual-gradient`、`visual-pixel-avatar`、`visual-poster` 是带 `theme-kit` 的普通主题页（无 coarse/touchstart/idle）。`save-kit` 仅 aurora / rain / sky / snow / starfield。

#### 7.7.4 游戏页（12 个 + 游戏中心）

2048 / 打砖块 / Flappy / 五子棋 / 连连看 / 记忆翻牌 / 扫雷 / Pong / 数字滑块 / 贪吃蛇 / 俄罗斯方块 / 中文接龙；另有 `game-hub.html`（卡片索引）。

`game-kit.js` 提供：HUD（分数/最高分）、右上工具列（调色盘/音效/暂停）、手机端方向键 D-pad、返回键、最高分存 localStorage。**2026-12-11 兼容修复**：
- `.gk-rotate` 横屏遮罩：`ROTATE_MQ = (orientation: landscape) and (max-height: 520px) and (pointer: coarse)`，`z-index: 45`（不盖 `.gk-back`）；`rotPaused` 暂停循环，遮罩期间拦 `document` keydown；退出横屏仅在 `rotPaused` 时恢复，不覆盖手动暂停。
- 窄屏（`@media (max-width:420px)`）`.gk-dpad` 44×44，body 加 `gk-has-dpad`；`.tip` 窄屏换行，`body.gk-has-dpad .tip` 让位。
- `game-tetris.html` 支持上滑 `hardDrop()`；`game-2048.html` / `game-snake.html` 的 `.tip` 不写死 `bottom`。

返回键按来源跳转：从游戏中心进来 → 回 `game-hub.html`；否则回 `../x.html`。

#### 7.7.5 共享套件速查

| 文件 | 作用 | 谁在用 | 约定 / API |
| --- | --- | --- | --- |
| `themes.css` | 7 套主题变量（青瓷绿/夜航蓝/琥珀橙/墨玉青/藕荷紫/石墨灰/胭脂红，浅深浅深浅深浅交替） | **16 个 html 页** `<link>` 引入；13 个游戏页改用 `game-theme.css`；`tool-standby.html` 自带变量不引、`tool-delta-escort.html`、`guwen-shijian.html` 无主题（后者自带宣纸配色）；`x.html` 自绘内联 7 套未引 | `data-theme`：`emerald/midnight/sunset/ink/violet/stone/crimson`（**id 是 localStorage 键，换色可以换 id 不行**）；增改主题同步五处：本文件、`theme-kit.js` 的 `THEMES`、**30 个 html 页防闪脚本 id 数组**、`x.html` 内联变量与色点、`tool-standby.html` 自带 7 套；**面板顺序三处一致**（本文件块顺序=`THEMES`=`x.html` 按钮顺序） |
| `theme-kit.css/js` | 主题切换按钮 + 面板 | 30 个 html 页（12 工具 + 13 游戏 + 4 视觉 + `search.html`；`tool-delta-escort`、`tool-paint`、`tool-handwriting` 不用） | 自动挂页头；主题存 `localStorage['tk_theme']` |
| `game-theme.css` | 游戏页深色主题变体 | 13 个 `game-*.html`（含 hub） | 跟随 `tk_theme` |
| `toolbox.css/js` | 工具箱骨架 | `toolbox.css` 9 个（`search.html` + 8 工具页）；`toolbox.js` 8 工具页 | `ToolBox.mount(root, {title, sub, storageKey, tabs})`；`ToolBox.el/toast/copy` |
| `tools-slot.css` | 统一悬浮按钮槽位 | **46 个文件（45 html + `x.html`）** | **必须 `<link>` 静态引入**，不要 `defer` 注入，否则首屏按钮跳动 |
| `game-kit.css/js` | 游戏页骨架 | 12 个游戏（hub 不用） | `GameKit.create(opts)` |
| `palette-kit.css/js` | 调色盘悬浮球 + 面板 | `palette-kit.css` 30 个 html、`palette-kit.js` 31 个（多出 `tool-eyedropper.html`，只引 JS 不引 CSS） | 触发球挂页面 `.pk`；颜色跟随主题 |
| `fs-kit.js` | 全屏按钮 | **34 个 html + `x.html`**；缺 `search.html`、`guwen-shijian.html`、`tool-diff`、`tool-eyedropper`、`tool-image`、`tool-materials`、`tool-pomodoro`、`tool-qrcode`、`tool-textbox`、`tool-translate`、`tool-web-nav`（工具页由 `ToolBox` 自带） | 自动避让右下角固定 UI；已有 `#btnFull` 不重复挂 |
| `nav-kit.js` | 返回按钮显隐 | **44 个 html 页**（唯一不引 `tool-standby.html`；`x.html` 未引） | 仅站内跳转显示返回，见 7.7.8 |
| `save-kit.js` | 保存/导出 | 6 页（句子收藏 + `visual-aurora/rain/sky/snow/starfield`） | canvas→图片/文本导出 |
| `text-kit.css/js` + `quotes-data.js` | 句子条组件 | 3 页（粒子文字/海报/文字形变） | `TextKit.mountBar(host, {layout, limit, value, onChange})`；`collapsible:true` 时默认收起（`folded:false` 可改初始展开） |
| `panel-kit.js` | 面板互斥广播接收 | 7 页（`visual-particle-text`、`tool-paint`、`tool-handwriting`、`game-wordchain`、`tool-standby`、`tool-translate`、`tool-delta-escort`） | 页面自绘浮层接入 `kb:panel-open` |
| `qrcode.js` | 二维码 | 二维码页 | 本地实现 |
| `hls.min.js` | m3u8 播放 | 素材库 | hls.js 1.5.13，本地约 413 KB；Safari 原生可播时优先原生 |
| `translate-kit.js` | 页面翻译 | **45 html + `x.html`** | 见 7.8.1 |
| `dock-kit.js` | 手机端工具坞 | **45 html + `x.html`** | 见 7.8.2 |
| `pwa-kit.js` | 注册 SW + 新版本提示 | **46 页**（45 个 html 中除 `search.html` 外的 44 个 + `x.html` + `index.html`） | 见 7.10 |

**强调色上的文字色**：用 `var(--on-accent, #fff)`（屏保页 `var(--on-brand, #fff)`），不要写死 `#fff`。浅色四套强调色够深；深色三套（夜航蓝/墨玉青/石墨灰）强调色亮，需要 `--on-accent` 发深色字。

**套件按钮跟随主题色**（`theme-kit`/`translate-kit`/`fs-kit`）：只有页面有主题变量块时才加类（`.tk-themed` / `.tk-t-themed` / `.fsk-themed`）。判据是遍历 `document.styleSheets` 找含 `[data-theme` 的规则（`hasThemeVars()`）；**不能只看 `html[data-theme]`**（theme-kit 自己也会写）；**不能无条件 `var(--card, 兜底)`**（`text-kit.css` 在 `:root` 写过浅色 `--card` 会污染深色屏）；变量兜底串：卡片 `--card`→`--panel`→兜底，文字 `--text`，边框 `--line`，主色 `--accent`→`--brand`，悬停 `--ghost-active`→`--brand-soft`；页面可用 `--tk-bg/--tk-fg/--tk-line/--tk-panel-bg` 覆盖。

#### 7.7.6 新增一个页面的标准流程

1. **复制最接近的页**：工具抄 `tool-textbox.html`，视觉抄 `visual-noise.html`，游戏抄 `game-snake.html`。
2. **`<head>` 顺序**：`themes.css` → 套件 CSS → 主题 boot 内联脚本 → `theme-kit.js` / 套件 JS / **`nav-kit.js`** / `translate-kit.js` / `dock-kit.js`（全部 `defer`）。
3. **工具页骨架**：`<body class="tb-page">` + `<div id="tbRoot"></div>` + `ToolBox.mount(...)`，改 `<meta name="theme-color">`。
4. **注册导航**：`x.html` 加 `.sp-card` 并在 `CARD_ICONS` 加 emoji；游戏另加进 `game-hub.html`。
5. **同步文案数量**：`x.html` 搜索卡“检索全部近千篇文档，索引建在本地浏览器里，首页不受任何影响。”、`meta description`“45 个独立工具页入口”、游戏卡“12 款小游戏一个页面逛完，按类型筛选，最高分纪录一目了然。”；本文档篇数口径也要跟着改。
6. **新增悬浮按钮**：放进 `.ui.tools` / `.ui.side` / `.ui.palette` / `.ui.panel` 或调 `DockKit.add(node)`；**底部工具条用 `.ui.bar`**（不进坞，贴底通栏+横向滚动）。

#### 7.7.7 `x.html` 滚动入场动效

1. 延迟按同批进入视口元素的**批内序号** `k * 60`，最多错开 12 个，不能全局索引取模。
2. IntersectionObserver 的 `entries` 顺序不作数，按 `__rank`（文档序）排后播放。
3. `<head>` 的 `data-reveal` 预隐藏，后加 `.reveal`（过渡）→ `.in`（播放）→ `.done`（定住）；无 JS / 减少动效 / 报错时移除 `data-reveal` 降级可见。
4. **必须保留 `sweep()`**：`scroll`/`resize` 时补上元素底边已在视口上方（`bottom <= 0`）的项，防止跳过元素永远透明。
5. 验证：Playwright 记录每个目标元素 opacity 首次 ≥0.9 的时间戳单调递增；跳到页底全部可见（`hidden` 0）。目标 = `.top-widgets > *` + 45 张 `.sp-card` + 8 个 `.nav-group`。

#### 7.7.8 返回按钮与卡片打开方式

**返回按钮（45 页全覆盖）**：

| 来源 | 类名 | 说明 |
| --- | --- | --- |
| `toolbox.js` | `.tb-back` | 自动生成，`opts.back` 可指定 |
| `game-kit.js` | `.gk-back` | 自动生成；从 `game-hub.html` 回游戏中心，否则回首页（靠 referrer） |
| `search.html` | `.tb-back` | 自带 |
| 视觉页 / 手写 / 画板 | `.ui.back` / `.back` | 自带（`visual-gradient/pixel-avatar/poster` 是 `class="back"`） |
| 句子收藏 / 快捷复制 / 待机展示 / 护航社 / 外部工具导航 / 古文十篇 | `.back-btn` | 无页头骨架，手写（待机页固定左上角） |

新增页必须自带返回入口；巡检要判：存在 → 可见（尺寸/opacity 非 0）→ 指向 `x.html` 或 `game-hub.html`。

**显示规则**（`nav-kit.js`，44 个 html 页都要引（`guwen-shijian.html` 已引）；唯一例外 `tool-standby.html` 故意不引——屏保页常被直接打开，且 nav-kit 加 `no-back` 会让 dock-kit `makeBack()` 直接 return，坞内没返回键；`x.html` 不适用）：站内来源（含刷新、从游戏中心进游戏）显示；直接打开/收藏夹/复制链接/站外来源不显示。判定：referrer 同源且非本页 → 给 `<html>` 加 `.no-back`，CSS 隐藏 `a.tb-back / a.gk-back / a.ui.back / a.back / a.back-btn`（用 CSS 是因为返回键部分运行时插入）。

**卡片打开方式**：`x.html` 45 张站内 `.sp-card` **当前标签页打开**（不写 `target="_blank"`）；30 个 `.nav-link` 外链保持新标签页。⚠️ 去掉 `target="_blank"` 时必须同时去掉 `rel="noopener noreferrer"`，否则 referrer 被清空，游戏返回判断失效。

#### 7.7.9 主题跟随与画布尺寸

- **主题键统一 `tk_theme`**：`x.html` 与 30 个有主题机制的独立页共用；阅读页 `guwen-shijian.html` 自带宣纸配色、不参与主题切换；旧键 `kb-theme` 读取时迁移并清除；`x.html` 首次无记录按系统深浅选 `emerald`/`midnight` 并立刻落盘。
- **有主题机制 30 个 html 页**：12 工具（除 paint/handwriting/delta-escort）+ 13 游戏（含 hub，另引 `game-theme.css`）+ 4 视觉（`gradient/pixel-avatar/poster/wave-grid`）+ `search.html`；其余 11 个全屏视觉页与画板/手写板固定配色；`tool-delta-escort` 5 套独立风格。
- `theme-kit.js` 监听 `storage` 事件实现跨标签页同步。
- **面板互斥**：`kb:panel-open` 广播（`detail.id` = `theme/translate/palette/x-theme`），其它面板收到即收起；已接入 `theme-kit`/`translate-kit`/`palette-kit`/`x.html` 自绘主题。**新增浮层必须接入**。选中项后主动收起（`toggle(false)` / `closePanel()`），因为点击面板内部不触发「点外部收起」。
- **静态工具槽**：四全局钮（主题/语言/全屏/调色盘）落点三种：`.gk-tools` 竖列 / 页头横排 `.hd-tools` / 沉浸式右上 `.kb-col`。页面直接写 `<div class="kb-tools" data-kb-tools>`，各 kit 挂入，CSS `order` 定序，首帧即终态；`alignGlobalTools()` 见到 `[data-kb-tools]` 直接 return。`tools-slot.css` 必须 `<link>` 静态引入（运行时注入会先画一帧默认坐标导致跳动）。覆盖 45 页；`x.html` 槽在 `.topbar-right`，主题钮 `.theme-wrap` 留在槽外最前，顺序主题→语言→全屏；配套 `.topbar-right{display:flex}`、清槽 `margin-left:auto`、`:empty` 隐藏。
- **页面自绘浮层用 `panel-kit.js`**：

```html
<script src="../assets/js/panel-kit.js"></script>
```

```js
PanelKit.claim('ptext-type', closePanel);   // 别人打开时我收起自己
PanelKit.announce('ptext-type');            // 我打开时通知别人
```

  `claim` 与 `announce` id 一致；同页多个浮层用不同 id（如手写板格线/描红互斥）；`claim` 注册的是**关闭函数**不是开关。已接入 7 页（见 7.7.5）。
- **画板 / 手写板：边界就是屏幕**：`.canvas-wrap`（铺满视口 overflow:hidden）→ `.stage`（100%×100%，**必须 `position:relative` 不能 `fixed`**，否则层叠上下文压不过 `.ui` z-index 5）→ canvas。无平移/缩放/拖拽把手，尺寸不记 localStorage（`paint-stage-size`/`hw-stage-size` 废弃），坐标 1:1。两层结构：显示层 `cv` 与内容层 `contentCv`/`inkCv` 同尺寸 1:1，撤销/取色/填充/导出用内容层。**iOS Safari 单 canvas 超约 16.7M 像素创建失败**：`maxSide()` 按 DPR 反推（`sqrt(8e6/DPR²)`），画板 DPR≤1.5 → 1885，手写板 DPR≤2 → 1414。画板撤销快照存画布副本（`drawImage`）不用 `ImageData`；手写板格线可用区按「舞台底边→工具栏顶边」；舞台随视口/旋转变化。

#### 打赏（页脚收款码）

页脚「请我喝杯咖啡」弹层，支付宝/微信切换（`assets/image/qr-alipay.png`、`qr-wechat.png`），二维码底色固定纯白；面板互斥广播 id `x-reward`，点外/ESC 收起，手机端底部抽屉。

- 不能用 `loading="lazy"`（弹层 `display:none` 不会加载，`decode()` 永不返回）：`src` 留空、`data-src` 备份，打开面板时才填 src。
- 存图别只靠 `decode()`：监听 `load/error` + 4 秒超时，resolve 后查 `naturalWidth`，否则拿到 0×0。
- canvas 存图同源限制；`file://` 直开会被污染抛 SecurityError，整段 try/catch，失败退回「请长按保存」（iOS Safari 不支持 `<a download>`，提示语保留长按+下载两条路）。

---

### 7.8 页面翻译与手机端工具坞

`translate-kit.js` / `dock-kit.js` 全站注入：**45 个 `html/` 页 + `x.html`**，`</head>` 前 `defer` 引用。

#### 7.8.1 页面翻译 `translate-kit.js`

封装开源 translate.js，隐藏原生下拉，改用站点语言面板。

- **三源串行加载**（一次一个 `<script>`，报错或 10 秒超时换下一个；成功锁定）：① `res.zvo.cn/translate/translate.js` ② jsDelivr `xnx3/translate@4.0.0` ③ Gitee `mail_osc/translate`。换源前检查 `window.translate && window.translate.version`，避免慢源超时后仍生效导致重复加载。
- **按钮位置**：工具箱页并入 `.tb-head`、`x.html` 并入 `.topbar-inner`、游戏页并入 `.gk-tools`、其余左侧悬浮（手机端进坞）。
- **记忆**：`localStorage['kb_translate_lang']`；切回简体中文先 `reset()` 再还原。
- **通道**：首选 `client.edge`（浏览器直连 Edge），7 秒无响应切 `translate.service` 重试一次。
- **约定**：页面自实现翻译时，引入前设 `window.__TK_NO_PAGE_UI__ = true`，用 `TranslateKit.ready(fn)` 拿实例；单元素 `t.to = 语种; t.execute([节点])`，连续翻同节点先 `t.node.delete(节点)`；译入中文设 `t.language.translateLocal = true`；**页面自己拼动态文案**（如 standby 时钟日期按 `TranslateKit.current()` 拼，仅在文本变化时写，否则被翻译器覆盖/反复冲掉）。
- **关键坑**：
  - 英文下固定宽度 + `nowrap` 必炸（日历农历/节气小字溢出）：允许换行 `white-space:normal; overflow-wrap:anywhere`；英文下非初一不显示农历日。
  - **面板必须挂到 `body`**：`x.html` 顶栏 `backdrop-filter` 会成为 fixed 包含块（手机端看不到）；游戏 `.gk-tools` 是 fixed + z-index 层叠上下文，面板压不过 `.gk-overlay`。手机端点开时 append 到 body，桌面端也按按钮实际坐标 fixed 定位。
  - **展开方向**：页头右侧 buttons → 向左；左侧悬浮 → 向右；按 `r.left` 与 `innerWidth - r.right` 比较，resize 重算。
  - **垂直位置**：悬浮模式面板与按钮垂直居中，并 clamp 在视口内（`top+高 ≤ 视口高-8`、`top≥8`）；量高度前先 `panel.hidden=false`。
  - **语言钮全站 44×44 圆形**（`.tk-t-btn`），语言名用 `title`/`aria-label`，隐藏 `.tk-t-cur`/`.tk-t-caret`；不要用 `nowrap`+省略号截断语种名。
  - **列表 70+ 项**：`openPanel()` 调 `revealCurrent()` 把当前语种滚到中间；`selectLanguageTag.customUI` 注入时若 UI 已存在只更新状态不重建。
  - 面板根加 `ignore` 类避免被翻译；**不要手写 `localStorage['to']`**（translate.js 内部键）。
  - **上游语言表有坏数据**（语言名后多 `Name`、拼写错）：本地维护 `META` 表（id→[国旗, 正确语言名]）+ `cleanName()` 兜底；改 `META` 时对照 `translate.min.js` 的 `language:{json:[...]}`。
  - **字号/尺寸规则作用在按钮**（`.tk-t-round .tk-t-btn`）而非容器。
  - **翻译面板自身跟随主题**：面板挂在 body 下不在 `.tk-t` 内，后代选择器匹配不到；给面板自身加 `.tk-themed` 并补 `.tk-t-panel.tk-themed …` 规则；无主题系统的视觉页用 `detectLight()` 判底色加 `.tk-t-light`。

#### 7.8.2 手机端工具坞 `dock-kit.js`

- **触发**：`(max-width:600px)` 或 `(hover:none) and (pointer:coarse) and (max-width:920px)`；桌面不启用。
- **坞内顺序**：返回 · 主题 · 语言 · 全屏 · 页面工具（保存/下载等）。
- **两种模式**：有 `.gk-tools` 的游戏页**原地折叠**（列首插 `⋮` 开关，全屏钮/`.gk-back` 并入列）；其他页新建右下角 `.dk` 坞（`⋮` + `.dk-items`）。
- **来源**：返回 `a.gk-back / a.ui.back / a.back-btn / a.back / a.tb-back`（克隆统一圆钮，原按钮窄屏隐藏）；主题 `button.tk-btn` + `div.tk-panel` **一起搬**；语言 `div.tk-t`；全屏 `#fsKitBtn`（aurora/starfield/standby 自带全屏钮无此 id）；下载/保存留底部 `.ui.bar` 不进坞；**静态表单里的下载按钮不动**（gradient/poster/pixel-avatar、toolbox 内「下载 PNG」）。进坞的是 `.ui.tools`、`.ui.side`、`.ui.palette`、`.ui.panel`、`.pk.pk-float`、固定 `.tools`。
- **细节**：坞固定右下角；卡片式圆钮 44×44、右边距 18px、主题色跟随，无主题画布页回落深色玻璃；游戏 `.gk-tools` 保持 38px 紧凑；`.ui.bar` 不进坞且坞避让它；`__dkRank` 固定顺序 返回0→主题1→语言2→全屏3→调色盘5；被收节点 `.dk-item`（`position:relative` 解除 fixed/transform），移动前记录原父+相邻节点，切回桌面逆序还原；按钮多时 `.dk-items` 限高可滚动（`max-height` 动态），子项 `flex:0 0 auto`、无 padding、隐藏滚动条；坞被其它 fixed UI 挤压时逐级上移，`MutationObserver` 盯 body class/style/结构（120ms 防抖）重算；沉浸页带 `ui` 类随 idle 淡出，点开关清 `body.idle`；默认收起，点外或 Esc 收起，点坞内不收起；`DockKit.add(node)` 注册；异步节点启动后再扫几轮。
- **右侧悬浮件统一**：右边缘 `calc(18px + env(safe-area-inset-right))`，覆盖 `.fsk-btn/.tk-btn/.tk-panel/.pk-float/.gk-tools/.gk-dpad/.ui.tools/.ui.side/.ui.palette/.ui.clock`，与 `.dk`/目录钮对齐；**桌面端也要注入**（`injectStyle()` 无条件注入）。右侧圆钮统一 **44px**。
- **零散约 20 条坑（改前对照）**：
  - 开关必须 `setCollapsed(!isCollapsed())`（早期写反，点了没反应）。
  - `.dk-item` 要 `transform:none!important`（居中 transform 会让 fixed 面板塌陷）。
  - 避让检测排除坞自身节点（含主题/语言底部抽屉，否则坞一路顶到屏幕中间），但要区分坞内/坞外：页面固定浮层仍避让。
  - 展开动画（约 280ms）期间量不准，动画结束再测一次。
  - 坞里的返回按钮要跟随 `nav-kit` 的 `no-back` 判断。
  - 语言钮 inline `margin-left:auto` 进坞后复位。
  - 统一 `right` 后，复位 `.dk-item{right:auto!important}` 必须**排在统一 right 之后**且覆盖 `.gk-tools` 游戏列、游戏页同样带 `.dk-item`（否则偏 18px）；底部抽屉 `right` 保持 10px 写在复位后。
  - HTML 内联 style 优先级高于 CSS：`visual-constellation` burstBtn 内联 38px 要改源头或 `!important`。
  - 各 kit 注入先后导致 `.tk-t-round` 要 `!important` 压过后来的 38px。
  - `tool-handwriting` 全屏钮让位特例写 `body .fsk-btn` 提高特异性。
  - 宽屏悬浮件贴内容右缘：`--kb-float-right` 由 JS 量内容容器右缘写入 `:root`（排除宽度≥视口 90% 元素但**不能中断递归**；不用众数），按钮左缘 = 内容右缘 + 12，算出的间距 < 18px 则保持贴屏边；对齐逻辑放**无条件路径**（`setup()` 只在窄屏跑）；写 `documentElement.style` 要值不变就不写，防 MutationObserver 循环。
  - 页头三钮（主题→语言→全屏）归位页头右侧 `.hd-tools`：absolute + `position:relative` 页头；重排前比对顺序防死循环；排除游戏 `.gk-tools`；窄屏搬回 body 并用 `data-hd-moved`；主题面板改由 `theme-kit` JS 定位（`theme-kit.js` 里用 `document` 没有 `doc` 别名）；面板不能被 dock-kit 的 `!important` right 规则压过。
  - 待机页 `.tools` 让位用 `right:calc(var(--kb-float-right,18px) + 104px)`，不要写死 60px；工具条 `height:44px; align-items:center`。
  - 沉浸页语言钮 `alignLangFloat()` 排到主题钮左侧成对；无主题的画布页保持左侧中部；写 inline 去重（`lastLang`）。
  - 翻译面板定位：左侧悬浮→垂直居中，右上角→按钮下方。
  - `.hd-tools` 避让 `pickRow()` 找页头 flex 行，只避让真正控件（button/a/.pk，不算 `.htitle`），用实测坐标；不要改 static；垂直中心按内容区/那一行算 `headerFit()`（去 padding/border），高度 44。

#### 7.8.3 素材库与 m3u8 播放（`tool-materials.html`）

- `ToolBox.mount` 两个 tab（视频/图片），用户列表存 `localStorage['tb_materials']`；内置素材（12 图 + 1 视频，来自 basic_app）只读、不进 localStorage，图片区有「全部加入我的素材」。
- 内置视频改 `https://`（http 会被混合内容拦截）；远程下载走 `fetch` 会被无 CORS 源站挡掉，失败退回新窗口打开并提示；OSS 哈希文件名用 `nameOf()` 换成「图片 N」。
- **图片串行加载 + 总进度条**：`serialLoader()` 一次一张，每张间强制 `IMG_GAP=300ms`；⚠️ 间隔等待时**不要先 shift 取 job**（否则丢一半，隔一张显示一张、进度停在 6/12）；预算只算真实下载时间（`startedAt-gapWaited`）；单张 8 秒超时也收尾（标记超时占位，后续 `load` 仍可救回），队列整体 20 秒预算一次性放行；骨架屏要有底色；进度分子立即 `paint()`（不押 rAF），完成时 `shown=1`；`img.src` 轮到时才设；非队列分支才用 `loading="lazy"`；列表重建换新队列并各自抓进度条实例；两网格各自队列；失败藏 img 用 `::after` 占位；系统减少动效关流光/扫光/弹入。
- **m3u8**：本地 `hls.min.js` 不引 CDN；Safari `canPlayType('application/vnd.apple.mpegurl')` 优先原生；跨域需源站 `Access-Control-Allow-Origin`，失败提示「多半是源站跨域（CORS）不允许」并保留新窗口打开；播放器按需挂载（点 ▶ 才 `loadSource`+`attachMedia`）。
- 其它坑：添加链接增量 append，不要整表重建；`destroyHls()` 只销毁 media 不在 DOM 的实例；添加框带「类型」下拉（自动/视频/图片）应对无扩展名链接；图片懒加载时 `naturalWidth=0` 是正常现象。

---

### 7.9 全站体积、移动端与可访问性约定

- **`books.json` 保持对象数组，不要改结构**（当前 7.45 MB / 24,071 条）。曾试过紧凑二维数组（2.07 MB 上线后搜索不可用已回滚）：`books.json` 与 `ebook-search.js` 是两个独立缓存单元，静态托管刷新异步，无法保证旧 JS+新 JSON 同时生效（旧 JS 读 `ALL_BOOKS.length` 为 undefined → 永远搜不到）。要减体积就动传输层（gzip 实测 ≈883 KB；brotli 旧测 425 KB、未复测）或按分类分片。
- `docs/电子资源.md` 需保留 `<div id="ebook-categories">` 容器（现位于 L23）；若被误删，`renderCategories()` 找不到会静默 return，分类芯片不显示，补回该容器即可恢复。
- **移动端视口高度**：整屏页写 `min-height:100vh;min-height:100dvh;`（前一行兜老浏览器）。
- **刘海安全区**：引 `toolbox.css` 的页已统一 `padding-bottom: calc(48px + env(safe-area-inset-bottom))`；自写布局页（`x.html`、画板/手写板、氛围屏）自己补，尤其 fixed bottom 浮层。
- **焦点可见性**：用了 `outline:none` 的必须补：

```css
button:focus-visible,a:focus-visible,input:focus-visible,[tabindex]:focus-visible{
  outline:2px solid currentColor;outline-offset:2px;
}
```

- **`<meta name="description">`**：45 个 `html/` 独立页都有，新页照抄一句。
- **本地日期**：别用 `toISOString().slice(0,10)`（UTC，中国时区 0:00–8:00 得前一天）；用：

```js
new Date(Date.now() - new Date().getTimezoneOffset() * 6e4).toISOString().slice(0, 10)
```

- **后台停表**：`setInterval` 刷时钟/动画的配 `visibilitychange`（`visual-sky`、`x.html` 是范例；视觉页中 `mandala`/`noise`/`gradient`/`pixel-avatar`/`poster` 尚未接入，新增页请照抄范例）。
- **两件看似重复但不要动**：
  - `.back{}` 在 18 个页面各写一份（4 类设计：深色氛围屏、浅色工具页、跟随主题变量且 toolbar 内 flex、game-hub 38px 圆角方钮）；统一注入会破坏其中一类，且独立页要求单文件自包含。
  - 保存逻辑 9 个页面各写各的（`save-kit.js` 为氛围屏设计，强行 `mountButton` 会出现两个按钮；画板/手写板有纸色合成/透明底语义）；仅新页面用 `SaveKit`。

---

### 7.10 PWA 化与移动端细节（2026-12-03）

#### 7.10.1 新增文件

| 文件 | 作用 |
| --- | --- |
| `manifest.json` | **全站唯一一份** PWA 清单（站点根）—— 见 7.10.4 |
| `sw.js` | Service Worker：离线 + 资源缓存策略 |
| `assets/js/pwa-kit.js` | 注册 SW + 新版本提示条（**46 页**：45 个 html 中除 `search.html` 外的 44 个 + `x.html` + `index.html`） |
| `assets/image/pwa-192x192.png` / `pwa-512x512.png` | 安装图标 |
| `scripts/make_pwa_icons.py` | 从 `assets/image/logo.png` 生成上面两个尺寸 |
| `scripts/gen_manifests.py` | 同步各页 manifest 引用 + 校验单份 manifest（`--check`） |

图标用标准库 `zlib`+`struct` 手写 PNG 编解码（无 Pillow）：读源图→反滤波→双线性缩放→重编码；仅支持 8bit / 颜色类型 6(RGBA) / 非隔行。改 logo 后重跑：

```powershell
python scripts\make_pwa_icons.py
```

#### 7.10.2 缓存策略

**绝不预缓存 `docs/` 上千篇文档**（首装十几 MB，手机装不动）。

| 资源 | 策略 | 理由 |
| --- | --- | --- |
| app shell（HTML/CSS/JS/图标） | install 预缓存（`SHELL` 30 项去重 29 个，几百 KB） | |
| `.md` 文档 | 网络优先 + 缓存回退 | 在线保证新鲜，离线可用 |
| css/js/图片/字体 | 缓存优先 + 后台更新 | 极少变动，秒开 |
| 导航请求（HTML） | 网络优先 + 缓存回退 | 离线回退缓存，无则 503 |

- `sw.js` 顶部 `VERSION` 改动后下次打开自动清旧缓存；当前 **`kb-v5`**。
- 预缓存用逐个 `cache.add` 而非 `cache.addAll`（全成功或全失败，任一 404 整个安装失败）。
- 现状备注：`SHELL` 中 `zoom-image.min.js` 有重复项；`hls.min.js` 不在 `SHELL`，走运行时缓存。

#### 7.10.3 移动端细节修复

1. **触屏设备禁用 idle 淡出**：`@media (pointer:coarse){ body.idle .ui, body.idle .ui:hover, body.idle .ui:focus-within{opacity:1;} }`，wake 事件补 `touchstart`。范围：**12 个全屏视觉页**（aurora/constellation/fractal/mandala/noise/particle-text/rain/sky/snow/starfield/text-warp/wave-grid）均有 coarse/touchstart/idle；例外 `visual-gradient`、`visual-pixel-avatar`、`visual-poster` 带 `theme-kit`，无这套逻辑。`x.html` 也有 `visibilitychange` 停表。
2. **游戏套件兼容修复（2026-12-11）**：见 7.7.4（`.gk-rotate`、`rotPaused`、`gk-has-dpad`、窄屏 D-pad 44×44、`.tip` 换行/让位、Tetris 上滑 `hardDrop()`、2048/snake `.tip`）。
3. **输入框 16px 防 iOS 聚焦放大**：`tool-quotes.html`、`tool-delta-escort.html` 输入框字号 16px（见 7.5 第 2 条）。
4. **`tool-web-nav.html` 用 `100dvh`**：`100vh` 在前兜底、`100dvh` 在后覆盖；`html` 也补 `min-height`。
5. **`tool-materials.html` 跨域下载兜底**：`window.open` 在 `.catch()` 中已脱离手势会被移动端静默拦掉；先试 `window.open`，失败摆底部提示条放真实 `<a target="_blank">`。

#### 7.10.4 单份 manifest（「添加到主屏幕」从当前页启动）

- **全站一份根目录 `manifest.json`，故意不写 `start_url`**：规范规定缺 `start_url` 时用「引用 manifest 的页面 URL」作为启动地址（W3C §1.10；Chromium `manifest_parser.cc` 默认 `document_url`）。iOS Safari 本来忽略 `start_url`，始终用当前页 URL。因此从任意页安装都会回到那个页面。
- **必须显式写 `"id": "/knowledge-base"`**：省略 `id` 时身份由 `start_url` 推导，不同页会装出多个独立应用（46 个「知识库」）。`scope: "./"` 覆盖全站。实测（Chromium 158 CDP）：`index.html` / `tool-paint` / `game-gomoku` / `search` 的 startUrl 各自不同，`id` 一致 `/knowledge-base`，`scope` `/`。
- **实现差异**：Chromium 安装性严格路径（桌面地址栏安装图标 / Android 安装横幅）要求显式 `start_url`；宽松路径（⋮→添加到主屏幕 / iOS 分享菜单）有 manifest 即可。当前选择不写 `start_url`，保证「从当前页启动」；若要自动横幅需加 `"start_url": "./index.html"`（`gen_manifests.py --check` 会提示该字段不该存在）。
- **引用方式**：`index.html`/`x.html` → `./manifest.json`；`html/<page>.html` → `../manifest.json`。manifest 内 `icons`/`shortcuts` 写 `./`（相对站点根）。
- 维护脚本（幂等）：

```powershell
python scripts\gen_manifests.py           # 同步引用 + 校验
python scripts\gen_manifests.py --check   # 只校验
```

  校验项：不能有 `start_url`、必须有 `id`、`scope` 覆盖全站、`icons` 齐 192/512、引用路径正确、无残留额外 `.manifest.json`。
- **iOS 标题**：iOS Safari 不读 manifest `name`，只认 `<meta name="apple-mobile-web-app-title">`，脚本按页面标题同步短名（`short_name` 12 字符上限，按 `·`/`|`/` - ` 截断）。

#### 7.10.5 PWA 坑

- `file://` 不能注册 SW：`pwa-kit.js` 判断 `location.protocol === 'file:'` 跳过。
- iOS Safari 16.4 起才支持 SW 且有限制；主要靠 manifest 「添加到主屏幕」+ `apple-mobile-web-app-capable` 全屏。
- 相对路径相对页面所在目录：`html/` 页用 `../manifest.json`、`../assets/js/pwa-kit.js`；根页用 `./`。
- manifest 绝不能有 `start_url`（破坏当前页启动，`--check` 会拦）；必须有 `id`（否则多应用）。
- 安装横幅需显式 `start_url`（见 7.10.4）。
- SW 更新不偷偷来：提示条让用户点「立即更新」，不要直接 `skipWaiting`+reload。
- 改 manifest 内容要把 `sw.js` 的 `VERSION` 加一（缓存优先，否则旧 manifest 被复用）；当前 `kb-v5`。
- 批量改 head 的脚本必须幂等：先整行删掉所有 PWA 标签，再按模板整体插入（早期正则只匹配标签开头把 `<meta>` 劈坏）。

---

## 8. 故障排查

| 症状 | 原因 + 修复 |
| --- | --- |
| 侧栏没有刚加的栏目 | 没跑 `update_sidebar.py`；等 10:30 或手动跑 |
| 跑完脚本某栏目消失 | 不在锁定名单且目录被删；恢复目录或在 `LOCKED_ENTRIES` 加条 |
| 「今日新增」软考顺序乱 | `SOFT_EXAM_ORDER` 被改过（`SOFT_EXAM_MIDDLE_ORDER` 只是兼容别名）；恢复全 7 科顺序（4.8） |
| 浏览器侧栏 hover 没效果 | 硬刷；检查 `index.html` 内 `<style>`（7.3）是否被改；看 console 404 |
| hover 一级菜单子项跟着变 | 浏览器不支持 `:has(ul)`；给 `<p>` 子 `<ul>` 写 `text-decoration:none` reset |
| 电子资源搜索空白 / 分类 chips 不显示 | 查 `assets/json/books.json` 存在、Network 200、JSON 合法；chips 不显示查 `docs/电子资源.md` 是否误删 `#ebook-categories`（7.9） |
| 「高性价比」卡片 hover 整片手型 | 卡片由 `living-better-search.js` 的 `renderChapterCard()` 渲染为 `<a>`；确认引用的是该脚本 |
| 更新脚本跑完 `_sidebar.md` / `README.md` 被改坏 | 直接重跑 `python update_sidebar.py`（锁定项自动恢复；无备份/校验逻辑）；先 `python update_sidebar.py --dry-run` 预览；查 `.workbuddy/memory/<YYYY-MM-DD>.md` 日志与 `git diff` |
| 搜索页卡在「正在建立索引 x / total…」（total 动态，现约 1159） | 查 `search.html` 是否把行首空白写成 `\s`（见 7.4）；或 `_sidebar.md` 是否正常返回。早期 `x / 882` 是旧口径 |
| 搜索页 404 | 确认在 `html/search.html`，`x.html` 链接为 `html/search.html` |
| 搜不到新文档 | 未进 `_sidebar.md`；跑 `update_sidebar.py` 或点「重建索引」 |
| 首页首屏卡/字体不出来 | 查 `vue.css` 顶部 `@font-face` 指向 `../fonts/*.woff2` 且文件存在 |
| 搜索结果标题是「[← 回XX总目录]」 | `pickTitle()` 未优先取 Markdown 标题（见 7.4） |
| 搜索页二次打开变全量重建 | 上次 IndexedDB 写入未完成就关页，或点过「重建索引」 |
| 工具页输入框压框/超卡片 | `box-sizing` 未归一（7.5 第 1 条） |
| 手机点输入框整页放大 | 输入框字号 <16px（7.5 第 2 条） |
| 手机 tab 最后一个被切 | 窄屏 `flex-wrap:wrap`（7.5 第 6 条） |
| 卡片标题像被切半行 | flex + `line-height:1.6`（7.5 第 4 条） |
| 取色器色块全黑 | `rgb2hsl()` 返回 0~100，`harmony()` 按 0~1 截断；颜色转换统一单位 |
| 取色器点色块复制没反应/要点两次 | 用 `innerHTML=''` 重建 DOM 导致点击目标被换；列表类 DOM 就地更新 |
| 图片处理拖参数预览不更新 | `paint`+`run` 未拆（7.5 第 7 条） |
| 搜索框图标偏下 | `top:50%` 参照了「输入框+提示行」容器；给输入框单独包 `position:relative` |
| 某页没有翻译按钮 | 网络能否访问三源；console `[translate-kit] 组件加载失败`；是否引 `translate-kit.js`；是否设 `__TK_NO_PAGE_UI__`（翻译工具页故意隐藏） |
| 手机端点翻译看不到面板 | 面板被 `backdrop-filter`/transform 祖先困住；已挂 body（7.8.1），新页别搬走 |
| 手机端工具栏散落挡操作 | `dock-kit` 未生效：是否引入、宽度 ≤600、新钮是否放 `.ui.*` 或 `DockKit.add`（7.8.2） |
| 手机端坞飘到屏幕中央 | `overlapsFixed()` 没排除坞自身节点（保留 `if (dock.contains(x)) continue;`） |
| 工具条「示例/描红/保存」点不到 | `.ui.bar` 被收进坞；`collect()` 不要收集它 |
| 手机端点 `⋮` 没反应 | `setCollapsed` 取反写错（7.8.2） |
| 收起坞后又变回原样 | 页面移动端重建 DOM 使还原记录失效；刷新即可 |
| 翻译成外语后所有页都变外语 | 设计如此（`kb_translate_lang`）；删 `kb_translate_lang` 与 `to` 还原 |
| 翻译工具页中文译中文没反应 | 有意为之，大段中文+目标中文原样返回；换语种 |
| 翻译工具页一直「组件加载中…」 | 三源都没加载成功；查网络/console，或把可访问源移到 `SOURCES` 第一位 |

---

## 9. 本地预览

```powershell
cd C:\Users\42692\WorkBuddy\Claw\knowledge-base
python -m http.server 8765
```

**docsify 部分**
- `http://localhost:8765/` ← 首页
- `http://localhost:8765/#/docs/电子资源` ← 电子资源
- `http://localhost:8765/#/docs/高性价比` / `#/docs/高性价比/01-不要早死`
- `http://localhost:8765/#/docs/视频文案/2026-12-21`（示例日期以实际文件为准）

**独立页面**
- `http://localhost:8765/x.html` ← 导航（推荐入口）
- `http://localhost:8765/html/tool-translate.html` / `tool-web-nav.html`
- `http://localhost:8765/html/game-hub.html` / `visual-rain.html` / `guwen-shijian.html` / `search.html`

> 必须走 HTTP：`translate-kit` 远程组件、`search.html` IndexedDB、`books.json` fetch 在 `file://` 下都会被拦。

---

## 10. 一句话总结

- **搭**：docsify + 两个自定义搜索插件 + 一个 Python 维护脚本，丢 GitHub Pages
- **写**：`docs/<栏目>/` 放 markdown，文件名按栏目规范
- **更**：等 10:30 自动跑，或手动 `python update_sidebar.py`
- **稳**：首页 / 电子资源 / 高性价比 已锁定，不会乱动
- **独立页**：`html/` 下 45 个原生页面（15 工具 + 15 视觉 + 13 游戏含 `game-hub.html` + 1 阅读 + `search.html`）+ `x.html` 导航，共享十余个 `*-kit` 套件（7.7.5）；改样式看 7.7，加页面按 7.7.6
- **双端**：翻译（`translate-kit`）与手机工具坞（`dock-kit`）全站注入，PC/手机共用页面，靠媒体查询与运行时脚本适配

« 其他文件：README.md（docsify 首页）· _sidebar.md（侧栏）· update_sidebar.py（维护脚本）· sync_video_scripts.py（视频文案目录同步）· scripts/（9 个维护与校验脚本）· x.html（独立页面导航）· .workbuddy/memory/MEMORY.md（自动化约定） »
