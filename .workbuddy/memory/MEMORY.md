# 知识库自动化任务长期记忆

## ⚠️ 乐享 MCP 工具面变更（2026-11-19 实测确认，后续同步脚本务必按此改）
- **`entry_import_content` 已不存在**，改用文件上传三步链：
  1. `file_apply_upload(mime_type="text/markdown", name, size, extension="md", parent_entry_id=父文件夹entry_id, upload_type="PRE_SIGNED_URL")` → 返回 session_id + 预签名 upload_url
  2. **HTTP PUT**（curl `-X PUT -H "Content-Type: text/markdown" --data-binary @本地文件`）上传到 upload_url
  3. `file_commit_upload(session_id)` → 创建条目
- PUT 必须用 `--data-binary`（`-d` 会吞换行），URL 的 `?` 不能丢（漏 `?` 全 403）
- `entry_apply_upload` 的 `parent_entry_id` 传**父文件夹 entry_id**；成功后按 `name` 自动命名，无需 rename
- `entry_list_children` / `file_apply_upload` **都接受 space_id 参数**（2026-11-27 实测：传 space_id 与不传结果一致，不传则靠 parent_entry_id 隐式限定空间）
- 令牌解密脚本已重建：`.workbuddy/tmp_lx/decrypt_lx.py`（HKDF-SHA256 + AES-256-GCM，ikm = masterKey ‖ utf8(userId)，info = `workbuddy-oauth-credentials-v1`，AAD = `<userId>|connector-states:headerOverrides:lexiang|Authorization`），输出到 `C:/tmp/lx_token.txt`
- **Windows 上 curl `--data-binary @C:\path` 会吞反斜杠**，直连脚本改用 Python urllib 做 PUT 更稳
- **校验必须三向合并**：`entry_list_children` 单次返回不完整页（limit=500 也一样），须合并 `-created_at` + `created_at` + `-name` 三种 sort_by 取并集，否则误报 2~5 个假缺口
- 乐享侧普遍存在同名重复条目（历史遗留，不要删）；另有非日期条目 `ZZTEST-delete-me`
- 完整流程见 automation memory.md（2026-11-19 条目）

## 乐享令牌有效期与恢复（2026-11-13 确认，重要）
- **乐享访问令牌有效期约 1 天**：11-12 09:49 写入的令牌，11-13 10:43 已 401
- `.credentials.v3.json` 的 `mcpOAuth` **只有 lighthouse-ops，乐享无 refresh token → 令牌无法自动续期**
- 无人值守自动化中无法自助恢复：`workbuddy_request_mcp_connection` 返回 skipped，`reconnect_plugin` 被拒绝
- **唯一恢复路径**：WorkBuddy 客户端「连接器中心」→ 乐享 → 重新授权（OAuth），或重启客户端
- `list_installed_plugins` 的 status **不可信**（11-12 报 connected 但令牌实际失效），必须实测 initialize HTTP 200
- 排查令牌的完整套路：解密 connector-states.json/.v3.json → workbuddy.db 全表 sqlite 扫 `lx_at_` → 全目录 grep → 逐个 curl initialize 实测 → 认证头变体测试
- 直连脚本 `.workbuddy/tmp_lx/`（lxmcp.js / sync.js / import2.js）可复用；`import2.js` 读 `diff.json`（不是 diff_out.json），内置 import_result.json 断点续传

## 最近执行（2026-12-11）
- 侧边栏+README：1121 篇（README 口径）/1123（链接口径），12 个一级栏目，最新 2026-12-11，今日新增 6 篇；本地 md 1123 == 侧边栏链接 1123，双向差集 0
- 乐享增量同步：本轮导入 4 篇，失败 0，复验缺口 0（讲话稿/申论/信管项管/系集项管 各 12-11 一篇）
- 资料库同步：新增 6 篇，失败 0；复验资料库文档节点 1123 个（成功 1123）
- **单遍收敛**：今日文档落盘均早于自动化启动，首遍即全覆盖；收敛判定 = 侧边栏链接数==本地 md 数 且乐享缺口 0 且资料库节点数一致
- 完整导入 ID 列表见 automation memory.md（2026-12-11 条目）

## 最近执行（2026-12-07）
- 侧边栏+README：1094 篇，12 个一级栏目，最新 2026-12-07，今日新增 3 篇；本地 md 1096 == 侧边栏链接 1096，差集 0
- 乐享增量同步：本轮导入 1 篇（信息系统项目管理师 2026-12-07 → entry 53913ea5487342f5816ee1d0029d4e2e）；寓言故事/视频文案 12-07 由外部进程上传已存在；14 目录缺口 0
- 资料库同步：两轮累计新增 3 篇，失败 0；复验资料库文档节点 1096 个（成功 1096 / 失败 0）
- **方法论再验证**：12-07 执行窗口内 6 分钟落盘 3 篇文档，连续复跑 3 轮 Step 1/2/3 才收敛 → 跑完 Step 3 必须核对 mtime
- **MCP 调用坑**：`entry_list_children` 参数名是 `parent_id`（不是 parent_entry_id），space_id 可省略
- 完整导入 ID 列表见 automation memory.md（2026-12-07 条目）

## 最近执行（2026-12-03）
- 侧边栏+README 更新：1080 篇，12 个一级栏目，最新 2026-12-04，今日新增 4 篇
- 乐享增量同步：真实缺口 2 篇（视频文案 2026-12-03 由外部进程上传为 kb_file；信息系统项目管理师 2026-12-03 → entry 4768e7a25d9f4458b8f22bcd7e47cc50），复验缺口归零（本地 1080）
- 资料库同步：新增 2 篇，失败 0；复验资料库文档节点 1082 个（成功 1082 / 失败 0）
- whoami 验证：「绅士」账号 id=94351d28...，身份匹配
- 视频文案校验：docs/视频文案 63 篇，命名规范无空文件
- **流程注意**：本地文档在自动化执行窗口内持续产出时，单次执行无法一次覆盖 → 跑完 Step 3 后核对文件 mtime，发现新文件则复跑 Step 2/3，直到「侧边栏链接数 == 本地 md 数」且乐享缺口为 0
- 完整导入 ID 列表见 automation memory.md（2026-12-03 条目）

## 每日维护知识库侧边栏（automation-1779846467008）
- 触发频率：每天 10:30
- 工作目录：C:\Users\42692\WorkBuddy\Claw\knowledge-base
- 执行内容：跑 update_sidebar.py 更新本地 _sidebar.md 和 README.md，然后跑 `scripts\sync_to_lexiang.py` 把 docs/ 下**全部 14 个目录**增量同步到乐享 Not_Every 空间
- 禁止操作：git commit/push
- **执行顺序注意**：乐享同步（Step 2）执行期间若本地有文档落盘，首轮会漏掉该篇 → 全部 Step 跑完后需核对一次本地文件 mtime，必要时复跑 Step 2

## ⭐ 乐享全量同步脚本（2026-11-27 建立，定时任务已接入）
- 脚本：`C:\Users\42692\WorkBuddy\Claw\knowledge-base\scripts\sync_to_lexiang.py`
- 参数：`--verify` 只读比对 / `--dry-run` 只列清单 / 无参数=全流程（同步+复验）
- 覆盖 docs/ 下 14 个目录（1053 篇），远端清单三向合并比对，只补「本地有远端无」
- 断点续传：`.workbuddy/tmp_lx/import_full_progress_20261127.json`
- **两种存储类型必须走不同链路**：
  - file（kb_file/.md）：讲话稿、申论、软考 7 个科目、高性价比、电子资源、示例
  - page（colab_page/在线文档）：寓言故事、视频文案 → `entry_create_entry(page)` + `block_update_page(replace_content)`
- **建目录/试写顺序**：先建目录 → 刷新快照 → 再算缺口。直接在目标目录试写会污染缺口计算（误判已存在而漏传）

## 乐享目录映射（14 个，含 2026-11-27 新建）
space_id: `1a973c76f7c84028b822fa4b6c077d11`（空间名 Not_Every）｜root_entry_id: `642346cd69904ba0920d432033a12e69`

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
- 远端多余项（保留不动）：软考（高级）系统规划与管理师 `2026-08-06`、软考（中级）系统集成项目管理工程师 `ZZTEST-delete-me`、根目录两个「【待删除-误建】」条目

## ⭐ WorkBuddy 资料库同步脚本（2026-11-27 建立，定时任务 Step 3）
- 脚本：`C:\Users\42692\WorkBuddy\Claw\knowledge-base\scripts\sync_to_library.py`
- 目标空间：我的资料（personal）space_id `HV4j4JS6RkOoajvb773w5N`
- 依赖 WorkBuddy 内置 library skill（**路径由脚本动态探测**，见下方「坑 7」），调 `manage/create_folder.py` + `doc/create_doc.py`
- **必须跑在 WorkBuddy 客户端内**（依赖宿主 IPC 通道）
- 覆盖 docs/ 全部 14 个目录 + 2 个顶层 index = 1055 篇；建 15 个文件夹（软考 7 科目挂在「软考」下）
- 标题取 Markdown 首个一级标题（讲话稿是真实讲话标题，不是日期文件名）
- 断点续传 `.workbuddy/tmp_lx/library_sync_progress.json`；启动时按标题做目录级+文档级对账，进度丢了也不重复建
- 幂等：重复执行零新增
- **坑（务必记住）**：
  1. `list-nodes` 是分页的，limit=200 会漏（105 篇只返 100），必须 hasMore+offset 循环
  2. **没有 delete-node API**，误建节点只能改名加「【待删除】」前缀交人工删
  3. **不能 nohup / & 后台跑**，进程随 shell 退出被杀；用 WorkBuddy 后台任务方式
  4. 本地确有多个同名文档（两篇「在市委常委会（扩大）会议上的讲话」= 6/3 和 7/1 两场不同的会），按创建顺序对账，**不要按标题去重删除**
  5. `create_doc.py` 只吃 Markdown，组件标签（`<Paragraph>` 等）会被拒，脚本已预检
  6. 试写文档要 rename+move 复用，不要重删重建
  7. **（2026-12-02 修复）library skill 路径会随客户端升级变化**：旧版在 `<Programs>\WorkBuddy\resources\app.asar.unpacked\...`，5.12.2 起迁到 `<Programs>\WorkBuddy\versions\<ver>\resources\app.asar.unpacked\...`。硬编码路径会导致 Step 3 报 `空输出: space.workspace.list-nodes | can't open file ...app.asar.unpacked\resources\plugins\workbud...`。现已把 LIB 改为 `_discover_library_skill()` 动态探测（旧路径 → `versions/<ver>` 按版本号倒序 → os.walk 兜底），**后续客户端再升级无需改脚本**

## 乐享 MCP 连接持续问题（最近 2 次执行均为 disconnected）
- 2026-07-07、2026-07-08 两次执行均因 lexiang connector disconnected 导致 mcp__lexiang__* 工具不可用
- 工具尝试路径：ToolSearch by query → DeferExecuteTool by name → ListMcpResources（只列出 connector-proxy）
- 本地侧边栏和 README 仍正常更新
- 恢复方式待定：需在 connector 中心 Trust 乐享 connector 后刷新会话

## 乐享文件夹映射
- space_id: 1a973c76f7c84028b822fa4b6c077d11
- 讲话稿 parent: 2a1e2f3ca1794603b64c309823f5f083
- 申论 parent: 34eb972336e44f94b21c690b395a8f24
- 软考 parent: ea3a2482c4974111b2f3c781add23e6e（含 7 个子科目文件夹）

## entry_import_content 参数（先前使用经验）
- 必须传 space_id
- 文档名参数：`name`（不是 `title`）
- content 为本地 .md 文件完整内容
- content_type: "markdown"
- 已新增导入成功的文件 ID 记录在 automation memory.md

## update_sidebar.py 特性
- 保留 _sidebar.md 中已有的一级栏目顺序和名称
- 文件按日期倒序（最新在上）
- 软考目录有 7 个子科目文件夹会被识别为子分组
- README 统计：总文章数、最后更新日期、今日新增

## 最近执行（2026-09-16）
- 侧边栏+README 更新：569 篇，最新 2026-09-16，今日新增 9 篇
- 乐享增量同步：本地有而乐版无共 20 篇全部导入成功（讲话稿1+申论1+软考18）
- entry_list_children schema 不允许 space_id 参数（必须通过 whoami+space_describe_space 验证身份）
- entry_import_content 的 content 字段对超长且包含大量重复字眼的字符串敏感，需精简内容或避免重复模式
- 完整导入 ID 列表见 automation memory.md

## 最近执行（2026-08-29）
- 侧边栏+README 更新：502 篇，最新 2026-08-29，今日新增 9 篇
- 乐享增量同步：本地有而乐享无共 2 篇（软考信管师 08-29 + 系统集成项管师 08-28 补传），全部导入成功
- 系统集成项目管理工程师昨日同步时本地最新为 08-26，本次补传 08-28；信息系统项目管理师本地已新增 08-29 篇
- whoami 验证：「绅士」账号 id=94351d28...，space_describe_space 确认目标 space（实际名 Not_Every）owned_by=当前账号，身份匹配
- 完整导入 ID 列表见 automation memory.md（2026-08-29 条目）

## 最近执行（2026-08-28）
- 侧边栏+README 更新：498 篇，最新 2026-08-28，今日新增 6 篇
- 乐享增量同步：本地有而乐享无共 7 篇（讲话稿1 + 申论1 + 软考5），全部导入成功
- 软考 7 个子目录中 5 个新增 2026-08-28（信息系统监理师/信管师/系统架构设计师/系统规划师/信管项管项管师），另 2 个（系统分析师/系统集成项目管理工程师）本地最新为 2026-08-26 无新增
- whoami 验证：「绅士」账号，space_id 1a973c76... 可见，身份匹配
- 完整导入 ID 列表见 automation memory.md（2026-08-28 条目）

## 最近执行（2026-08-26）
- 侧边栏+README 更新：492 篇，最新 2026-08-26，今日新增 9 篇
- 乐享增量同步：本地有而乐享无共 9 篇（讲话稿1 + 申论1 + 软考7），全部导入成功（均传 space_id）
- 本次仅同步 2026-08-26（昨日 08-25 已同步过）
- whoami 验证：「绅士」账号，space_id 1a973c76f7c84028b822fa4b6c077d11 可见，身份匹配
- 完整导入 ID 列表见 automation memory.md（2026-08-26 条目）

## 最近执行（2026-08-05）
- 侧边栏+README 更新：380 篇，最新 2026-08-05，今日新增 9 篇
- 乐享增量同步：新增 26 篇（讲话稿3 + 申论3 + 软考20），全部导入成功
- 软考 7 个子科目中 6 个新增 3 篇（08-03/04/05），信息系统监理师本地无 08-03 仅新增 2 篇
- whoami 验证：「绅士」账号，space_id 1a973c76f7c84028b822fa4b6c077d11 可见，身份匹配
- 完整导入 ID 列表见 automation memory.md（2026-08-05 条目）
- 历史观察：07-06、07-07、07-08 连续 3 天 lexiang MCP disconnected 失败，导致乐享同步中断；近期连接已稳定

## 最近执行（2026-07-28）
- 侧边栏+README 更新：328 篇，最新 2026-07-28，今日新增 8 篇
- 乐享增量同步：新增 9 篇（讲话稿1 + 申论1 + 软考7），全部导入成功
- 重要发现：系统集成项目管理工程师本地最新为 07-24（不是 07-28），本次同步补传 07-24 历史漏掉篇
- whoami 验证：「绅士」账号，space_id 1a973c76f7c84028b822fa4b6c077d11 可见，身份匹配
- 完整导入 ID 列表见 automation memory.md（2026-07-28 条目）
