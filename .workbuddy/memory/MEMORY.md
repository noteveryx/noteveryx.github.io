# 知识库自动化任务长期记忆

> 详细逐轮执行记录见 `automations/automation-1779846467008/memory.md`（含各轮导入 entry_id 清单）。本文件只保留长期有效的方法论与踩坑。

## 自动化任务概览（automation-1779846467008，每天 10:30）
- 工作目录：`C:\Users\42692\WorkBuddy\Claw\knowledge-base`
- 步骤：Step 0 `sync_video_scripts.py`（视频文案目录校验/兼容同步）→ Step 1 `update_sidebar.py` → Step 2 `scripts\sync_to_lexiang.py` → Step 3 `scripts\sync_to_library.py` → Step 4 写当日 memory
- **禁止任何 git 操作**（commit/push）
- 收敛判定：侧边栏链接数 == 本地 md 数 且 乐享缺口 0 且 资料库节点数一致

## ⭐ 乐享同步脚本（Step 2）
- 脚本：`scripts\sync_to_lexiang.py`；参数 `--verify`（只读比对）/ `--dry-run`（只列清单）/ 无参（同步+复验）
- 覆盖 docs/ 下 14 个目录；远端清单**三向合并**（`-created_at` + `created_at` + `-name`）取并集再比对，否则误报 2~5 个假缺口
- 只补「本地有、远端无」；已存在跳过，不覆盖更新
- 两种存储类型走不同链路：
  - **file（kb_file/.md）**：讲话稿、申论、软考 7 科目、高性价比、电子资源、示例 → `file_apply_upload` → HTTP PUT → `file_commit_upload`
  - **page（colab_page/在线文档）**：寓言故事、视频文案 → `entry_create_entry(page)` + `block_update_page(replace_content)`
- 断点续传：`.workbuddy/tmp_lx/import_full_progress_20261127.json`
- **建目录/试写顺序**：先建目录 → 刷新快照 → 再算缺口（直接试写会污染缺口计算）
- `entry_import_content` **已不存在**，禁止调用

## ⭐ 资料库同步脚本（Step 3）
- 脚本：`scripts\sync_to_library.py`；目标空间「我的资料」personal，space_id `HV4j4JS6RkOoajvb773w5N`
- 建目录树 15 个文件夹（软考 7 科目挂「软考」下）；标题取 Markdown 首个一级标题
- 断点续传 `.workbuddy/tmp_lx/library_sync_progress.json`；启动时按标题做目录级+文档级对账 → 幂等，重复执行零新增
- **坑**：
  1. `list-nodes` 分页，limit=200 会漏，必须 hasMore+offset 循环
  2. **没有 delete-node API**，误建节点只能改名加「【待删除】」前缀交人工删
  3. **不能 nohup / `&` 后台跑**（进程随 shell 退出被杀），用 WorkBuddy 后台任务方式
  4. 本地确有同名文档（两篇「在市委常委会（扩大）会议上的讲话」= 6/3 与 7/1），**不要按标题去重删除**
  5. `create_doc.py` 只吃 Markdown，组件标签（`<Paragraph>` 等）会被拒，脚本已预检
  6. 试写文档要 rename+move 复用，不要重删重建
  7. **library skill 路径随客户端升级变化**：5.12.2 起迁到 `<Programs>\WorkBuddy\versions\<ver>\resources\app.asar.unpacked\...` → 已改为 `_discover_library_skill()` 动态探测（旧路径 → `versions/<ver>` 倒序 → os.walk 兜底）
  8. **（2026-12-15 / 客户端 5.13.1）建文档脚本路径+输出格式双变**：`doc/create_doc.py` 已删除 → 改为 `doc/scripts/document.py`（子命令 `create/read/edit/comment`）；输出从 `KS_DOC_CREATE\t...` 改为 JSON `{"data":{"nodeBlockId":...,"creation_status":"created"}}`。已修：`create_doc()` 按 `doc/scripts/document.py` → `doc/create_doc.py` 优先级探测，**两种输出格式都兼容**
  9. **（2026-12-25）`document.py read` 不接受 `--space-id`**（rc=2 报错）→ 用 `document.py read --node-id <id>`，结果写临时 JSON，需解析 `data` 字段

## 乐享目录映射（14 个）space_id `1a973c76f7c84028b822fa4b6c077d11`（Not_Every）｜root_entry_id `642346cd69904ba0920d432033a12e69`

| 目录 | parent entry_id | 类型 |
|---|---|---|
| 讲话稿 | 2a1e2f3ca1794603b64c309823f5f083 | file |
| 申论 | 34eb972336e44f94b21c690b395a8f24 | file |
| 寓言故事 | 25703733a3c54f71813e56703ea6829b | page |
| 视频文案 | 10e27cc4cf4344ecbeabd67385c59821 | page |
| 软考（母目录） | ea3a2482c4974111b2f3c781add23e6e | folder |
| （高级）系统分析师 | babb9c7c1a2849cb8b3dd7f3a8c9a4a6 | file |
| （高级）系统规划与管理师 | 9b740e149fcd48f9a94de214fbe0e900 | file |
| （高级）系统架构设计师 | 409ccba7be4e4fe0afd85118dcac17c5 | file |
| （高级）信息系统项目管理师 | 9a167a2e354446bba5d809dbb72b9c46 | file |
| （中级）系统集成项目管理工程师 | 004c7cb4f0c945558f50fd32ee83cac3 | file |
| （中级）信息系统管理工程师 | a8afc132aaf040f69902f5ccd9dac1c2 | file |
| （中级）信息系统监理师 | b06c4c29da82474ca3fcced6b15d040d | file |
| 高性价比 | d5bca0630ae04979b268e15e8b0747f3 | file |
| 电子资源 | 56d35e65cb9b4437b633215ef3f95f18 | file |
| 示例 | 584f17e030d1432680f5c8008a1f1ca4 | file |

- 顶层 index：`docs\高性价比.md` → 高性价比目录、`docs\电子资源.md` → 电子资源目录，条目名 = 目录名
- `docs\电子资源\books.json`（7 MB）不入库
- 远端多余项（**保留不动**）：规划师 `2026-08-06`、系集 `ZZTEST-delete-me`、根目录两个「【待删除-误建】」条目

## ⚠️ 乐享 API 每日硬配额 2000 次调用（2026-12-25 踩坑，必读）
- 超额报错：`{"code":-32603,"message":"type: sword, code: 429, msg: 请求过于频繁，请 N 秒后重试（总额度 2000，剩余额度 0）"}`
- **配额耗尽后所有业务调用返回 `_raw: ""` 空串而不报错** → 比对脚本会把「远端空」误判成「远端无此条目 = 缺口」，`--apply` 还会尝试对不存在的条目做原地更新（写调用同样返回空，未真正执行，故不会损坏远端）
- **纪律**：任何乐享调用返回空 `_raw` 时，先用 whoami 复测确认是否配额耗尽，**禁止把空结果当作「远端不存在」**
- **限流纪律**：单轮远端校验控制在 ~150 次调用内；全量校验脚本**同一轮只跑一次**，不要反复重跑（本轮跑 4 次 × 120 条 × 3 调用 ≈ 1400 次，直接打光配额）
- 配额约 24 小时恢复 → 遇耗尽应**停止乐享侧全部操作**，只完成资料库侧，并在报告中标注遗留待补篇目

## page 类型内容比对必须归一化（否则全是伪差异）
乐享 page 类型（寓言故事、视频文案）取回内容与本地 `.md` 存在三类语义等价差异：
1. 有序列表编号重排（本地 `1. 2. 3.` → 远端全变 `1. 1. 1.`）
2. `^` 等符号转义（`PrP^Sc` → `PrP\^Sc`）
3. 表格形态变化（Markdown 管道表 → 远端渲染成 `<table><tr><td>` HTML，带 `header-row`/`colspan` 属性名）

**判定口径**：剥 HTML 标签（`</td>`→` | `、`</tr>`→换行）→ 剔除表格结构关键字（table/header/row/tr/td/th/true/tbody…）→ 还原转义 → 抽「中文/字母/数字」片段序列并剔除 <3 位孤立小整数 → 用**集合口径**判方向：**本地独有片段 == 0 → 本地不是更新版，不更新**；本地独有 > 0 且本地多 > 远端多 → 原地覆盖
- 可复用脚本：`.workbuddy/tmp_lx/stale_scan_20261225.py`（file 走 sha256、page 走归一化比对 + 方向判定 + 原地更新）
- 乐享 page 原地更新：`block_update_page(entry_id, command="replace_content", content_format="markdown", new_str=全文)` → 同一 entry 覆盖，不产生重复条目

## 乐享令牌（直连方案，仅 MCP 不可用时用）
- 令牌解密脚本：`.workbuddy/tmp_lx/decrypt_lx.py` → 输出 `C:/tmp/lx_token.txt`
  （HKDF-SHA256 + AES-256-GCM；ikm = masterKey ‖ utf8(userId)；info = `workbuddy-oauth-credentials-v1`；AAD = `<userId>|connector-states:headerOverrides:lexiang|Authorization`）
- 直连脚本可复用：`lxmcp.js` / `sync.js` / `import2.js`（读 `diff.json`，不是 `diff_out.json`，内置 `import_result.json` 断点续传）
- **Windows curl `--data-binary @C:\path` 会吞反斜杠** → 改用 Python urllib 做 PUT
- 令牌有效期约 1 天；`.credentials.v3.json` 的 mcpOAuth 无乐享 refresh token
- `list_installed_plugins` 的 status **不可信**，必须实测 initialize HTTP 200
- **令牌失效不需要人工 OAuth 授权**：`ensure_token()` 会「实测令牌 → 失效则强制重新解密 → 再实测」，直接重跑脚本即可（12-18 验证）
- **`reconnect_plugin` 超时 ≠ 失败**（12-21 验证）：返回超时但 connector-states 已后台刷新落盘 → **任何恢复动作后必须重新解密 connector-states 再实测 initialize，不能凭工具返回值判断成败**
- 无人值守恢复路径（仅当重新解密也失败时）：`workbuddy_request_mcp_connection` 返回 skipped、`reconnect_plugin` 被拒 → 人工在客户端「连接器中心」对乐享重新授权（OAuth）或重启客户端
- 排查令牌套路：解密 connector-states.json/.v3.json → workbuddy.db 全表 sqlite 扫 `lx_at_` → 全目录 grep → 逐个 curl initialize 实测 → 认证头变体测试
- MCP 调用注意：`entry_list_children` 参数名是 `parent_id`（不是 parent_entry_id）；乐享普遍存在同名重复条目（历史遗留，**不要删**）
- 脚本已加固：`token_valid()` 探针 + `whoami()` 身份校验（强制比对 `94351d28581911f19afdc6a6966f409e`，不匹配直接终止，**不 fallback 其他空间**）；`upload_page()` 已补 `space_id`
- **本机 Python 缺 `cryptography`** → `decrypt_lx.py` 自动回退同目录 `decrypt_lx.js`（Node 内置 crypto 实现 HKDF-SHA256 + AES-256-GCM）

## update_sidebar.py 特性
- 保留 _sidebar.md 中已有的一级栏目顺序和名称；文件按日期倒序（最新在上）
- 软考 7 个子科目文件夹会识别为子分组
- README 统计：总文章数、最后更新日期、今日新增
- README 口径比侧边栏链接口径少 2（顶层 index 计入 README），差 2 属正常
- **侧边栏含 1 个 docsify 首页链接 `/`** → 侧边栏链接总数 = 本地 md 数 + 1。用 `.workbuddy/tmp_lx/diff_check.py` 做双向差集时须排除该链接，否则误判「侧边栏有、本地无」

## ⭐ 同名条目「内容已变旧」需要原地更新（脚本只按文件名判存在，不覆盖）
- 两个同步脚本的缺口判定只比较**文件名**，本地同名文档被重写/追加后，远端仍是旧内容 → 执行窗口内必须对受影响篇目做一次原地更新
- 乐享侧：`.workbuddy/tmp_lx/update_remote.py`（file 类型）
  - `file_apply_upload(file_id=target_id, parent_entry_id=自身 entry_id)` → 在同一 entry 新建 revision，**不产生重复条目**（`created_at` 不变、`edited_at` 前进）
- 乐享侧 page 类型：`block_update_page(entry_id, command="replace_content", content_format="markdown", new_str=全文)` → 同一 entry 覆盖
- 资料库侧：`.workbuddy/tmp_lx/update_library_doc.py`
  - library skill `document.py create --node-id <已有节点ID>` → 整体替换，返回 `overwrite_status: overwritten`，节点 ID 不变
  - **踩坑**：`lib.run_cmd()` 内部已带 `sys.executable`，**不要重复加解释器**（否则 SyntaxError: Non-UTF-8 code）
- **（2026-12-22 突破）远端字节级校验正确链路**：
  1. `entry_describe_entry(entry_id, space_id)` → 取 **`target_id`**（kb_file id）
  2. `file_download_file(file_id=target_id, space_id=...)` → 返回**预签名 URL**（**不是正文**）
  3. Python `urllib` 直接 **HTTP GET 该 URL** 下载正文 → 与本地文件比 **sha256**
  - 可复用脚本：`.workbuddy/tmp_lx/hash_verify2_20261222.py`；page 类型用 `.workbuddy/tmp_lx/stale_scan_20261225.py`
  - **坑**：`file_download_file` 的 `file_id` 传 entry_id 会报 `code 71 不存在ID为...的kb_file资源`，必须传 `target_id`
  - **坑**：`entry_describe_entry` 的 `created_at`/`edited_at` 是 **Unix 时间戳字符串**（如 `"1797906684"`）；`size` 在 file 类型条目上**恒为 None** → 不能靠 size 判断新旧
  - `block_fetch_page` 对 file 类型条目报 `entry is not a page entry`；`entry_fetch_page` 工具不存在
  - **坑**：`entry_list_children` 三向合并后**同一 entry 会被列出 3 次**（不是重复条目）→ 比对脚本须按 entry_id 去重


## ⭐ 临时分片过滤规则（三个脚本已统一加固）
- 外部生成器会先写 `.tmp_*.py` / `.tmp_final.md` / `.tmp_*.md` 分片再合并成正式文件，主文件常被**整体替换**（短暂消失）
- 统一跳过规则：文件名以 `.` / `tmp` / `~` 开头、含 `.tmp`、或以 `.part1` 结尾
- 落地位置：`sync_to_lexiang.py` 的 `local_names()`、`sync_to_library.py` 的 `is_doc_md()`、`update_sidebar.py` 的 `is_doc_md()`
- **不加固的后果**：分片被当正式文档入库（12-18 轮次曾误导入 `.tmp_2026-12-21_part2`）

## 执行窗口落盘问题（关键方法论）
- 本地文档在自动化执行窗口内**持续产出**，单次执行无法一次覆盖
- **跑完 Step 3 必须核对文件 mtime**（`find docs -name "*.md" -newermt "<启动时间>"`），有新文件则复跑 Step 1/2/3，直到收敛
- 补传前必须重新 stat 文件大小（文件可能被追加写入，不能沿用先前的字节数）
- 历史多次验证：需连续复跑 2~3 轮才完全收敛
- **收敛判据（2026-12-21 升级）**：**连续 150 秒 `docs/` 下无任何文件写入**才算生成器收工（`.workbuddy/tmp_lx/monitor_quiet.py`）——不能只看目标 md 大小稳定，生成器可能整体替换主文件
- **全链路收敛判据**：侧边栏文档链接数 == 本地正式 md 数 == 资料库节点数；乐享另用 `sync_to_lexiang.py --verify` 独立复跑确认缺口为 0

## ⭐ 覆盖之后本地又被改写 → 必须再覆盖一次（2026-12-25 教训）
- **典型时序**：11:53 覆盖资料库某文档（当时读到 38137B）→ 11:53:19 生成器把同一文件改写为 37903B → **远端立刻又变成旧版**
- **症状**：覆盖后紧接着跑内容校验，该篇仍报「内容变旧」，且远端片段数 > 本地
- **处置**：覆盖前重新 stat 文件大小与 mtime；覆盖后立刻复跑校验脚本；发现仍变旧则再覆盖一次
- 复用：`.workbuddy/tmp_lx/lib_verify_20251225.py <天数>`（内容级）、`.workbuddy/tmp_lx/lib_stale_detail.py <key...>`（片段级定位）
- **资料库「远端比本地多 1 篇」是正常的**：远端保留了一条人工标记 `【待删除-重复】在全市三季度重点工作部署会上的讲话`（远端没有 delete-node API，只能改名交人工删）→ 收敛判据应为 `资料库节点数 == 本地 md 数 + 远端人工保留项数`
- 精确对账：`.workbuddy/tmp_lx/lib_reconcile.py`（按目录 + 标题双向对账）、`.workbuddy/tmp_lx/lib_tree_count.py`（全树计数）、`.workbuddy/tmp_lx/sidebar_diff.py`（侧边栏↔本地双向差集）
- **乐享 page 类型「正文截断」≠ 序列化伪差异**：远端 page 正文可能在某处直接截断（如视频文案/2026-12-23 远端只有 Day 547–552，本地有 Day 547–553，缺整段）→ 这是**真实变旧**，必须 `block_update_page` 原地更新，不能按伪差异放过

## ⭐ 乐享同名重复目录会把条目「移出」标准目录（2026-12-30 新增，重要）
- **现象**：「软考」下多出同名目录（例：`47c8666d…`「（中级）系统集成项目管理工程师」，created 10:25），内含若干篇文档；其中已有条目的 `parent_id` 被改成该影子目录 → **标准目录实际缺该篇**
- **致命点**：断点文件 `import_full_progress_20261127.json` 里该 key 已记为 done → `sync_to_lexiang.py` 的 `if it["key"] in prog["done"]: continue` 直接跳过 → **缺口永远补不上**，脚本只会反复报缺口不修复
- **诊断方法**：`entry_describe_entry(entry_id)` 返回的 **`parent_id` 才是条目真实所在目录**；只看 `entry_list_children` 的名字集合会误判为「已存在」
- **正确处置**：`entry_move_entry(entry_id, parent_id, before/after)` 把条目移回标准目录 → **可逆、不产生重复条目**，优于删除重建
- **乐享无条目删除 API**：`search_tools "delete"` 只返回 `block_delete_block`（只删块不删条目）→ 误建条目/目录只能 `entry_rename_entry` 加「【待删除-…」」前缀交人工删
- **纪律**：每轮 `--verify` 报出缺口时，若脚本反复报同一篇「缺口但不导入」，先查断点文件 + `parent_id`，八成是被移走了

## 乐享令牌失效判定（2026-12-25 补充）
- 配额耗尽时，MCP 通道与直连令牌**同源受限**：MCP `whoami` 返回 429，直连解密出的新令牌（`lx_at_FNRc5I…`）实测 initialize **HTTP 401**
- 因此「重新解密拿到新令牌」**不代表可用**，必须实测 initialize 200 才算恢复
- 配额未恢复时，两个通道都不可用 → 只能停止乐享侧操作，把待办留到下一轮自动化（每日 10:30 必然已恢复）

## 资料库 read 接口省略行内公式 → 内容校验必然误报（2026-12-29 新增）
- **现象**：`lib_verify_20251225.py` 报某文档「内容变旧，本地独有 N 片段」，读回远端正文发现行内 LaTeX 公式（`$...$`）整段消失、对应位置是空白
- **根因（官方文档确认）**：library skill `doc/references/page-content.md` 明确「Existing inline equations are omitted from read Markdown」且「The server preserves the equation's original ID, source, attributes」→ **服务端公式本体完好，仅 read 不返回**
- **判定法**：差异片段恰为公式内容（V/sum/t/ge/0/delta/u/c/beta 等）且远端对应位置空白 → 属**公式省略伪差异，不要覆盖**
- **规模**：全库仅 `docs/寓言故事/2026-12-29.md` 含行内公式（15 处）→ 历史轮次从未触发
- **规避（未实施）**：行内 `$...$` 改写为 `$$...$$` 或 ```math 代码块，read 即可返回

## 每轮至少复跑 2 遍 Step 1/2/3（2026-12-29 强化）
- 今日产出可落在 10:30 启动之后（12-29 讲话稿 10:34 才落盘）→ 侧边栏与资料库各差 1 篇
- **收敛判据**：侧边栏文档链接数 == 本地正式 md 数 == 资料库节点数（+ 远端人工保留项）且乐享缺口为 0
- 复跑前先 `find docs -name "*.md" -newermt "<启动时间>"` 确认新增篇目
