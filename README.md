# Jingsen 学习中心 1.0

## 项目简介

多学科智能题目生成系统，支持英语、语文、数学三个学科。

当前主线是英语模块升级：

- `English Learning` 拆分为 `Word Palace` 和 `MAP Test`。
- `Word Palace` 包含 `Daily Word` 普通词库练习、`Word Matching` 看释义拼写单词，以及 `Vocabulary Skills` 按 Grade / Topic / Skill 的诊断练习。
- `Daily Word` 支持 `Cloze`、`Match`、`Passage Cloze` 三种题型；普通题和短文填空的干扰项优先使用所选词库中的其他词。
- `MAP Test` 当前包含 `Language Arts` 和 `Reading`。
- `MAP Language Arts` 已接入用户提供的 Skills 数据，支持按 `Grade -> Topic -> Skill` 出题，并按 `Detail` 做诊断报告。
- `MAP Reading` 已有 Skills 数据文件，但出题/评估/前端练习流程暂时 Pending。
- `Book Reading` 是独立于 MAP Reading 的引导式阅读：家长上传带文字层的 PDF、核对章节并发布；孩子选择刚读完的章节，用文字回答模型生成的开放问题；后台保留逐题问答与整体理解评估。
- 新增 `Daily Reports`，将 Daily Word、Vocabulary Skills 和 MAP Language Arts 的每日练习历史保存到统一 SQLite 数据库。
- Word Palace 的普通 Daily Word（`cloze` / `match`）和 Vocabulary Skills 已改为异步分批出题：创建任务后立即返回，首批 3 题生成后即可开始答题，后续题目在后台继续生成。
- Math 已加入因式分解专项：每轮固定 10 题（3 道基础 + 5 道进阶 + 2 道挑战，建议约 17 分钟），参考七年级《因式分解大赛（2）》覆盖十字相乘、负首项、多字母、分数配方、相反括号、整体换元与连续公式；原卷含 n 的指数题改用具体整数指数，提供点击式数学键盘、可选草稿、逐级提示、首次答案自动批改和刷新恢复。题目通过规则生成，支持 x、y、a、b、m 和数字分数，使用精确有理数多项式运算检查等价和分解完整性，不调用 AI。
- `/admin/learningcenter/math` 可查看数学训练历史、正确率、独立答对数、错题、首次答案、参考答案、推导草稿及提示次数。数学记录独立存入 `math_sessions` / `math_session_questions`，不接入英语 Daily Reports。

学习数据默认保存在 `data/learning-center.sqlite3`。旧 JSON/TXT 保留作首次导入和历史核对用。当前 Schema 版本、表数及字段以 [SQLite 数据库结构说明](SQLITE_DATABASE_SCHEMA.md) 为准。

重要功能里程碑、线上部署基线和故障恢复记录见 [`CHANGELOG.md`](CHANGELOG.md)。

---

## 当前阶段状态

### P0：English / MAP Test / Daily Reports 基础结构

状态：已完成并已验证。

已完成：

- `/english` 英语首页只显示模块入口。
- 点击 `Word Palace` 后进入独立子视图。
- 点击 `MAP Test` 后进入独立子视图。
- `MAP Test` 下展示 `Language Arts` / `Reading` 入口。
- `Daily Reports` 入口可查看本地历史报告。
- `Admin` 首页可选择 `词库管理` 或 `Skills 管理`。
- `/admin/skills` 可查看和维护 Skills 数据启用状态。
- 支持 `/learningcenter` 路径前缀。

验证结果：

- Python 编译通过。
- `static/english.html`、`static/admin.html`、`static/admin_skills.html` 内联 JS 语法通过。
- 关键路由已注册：
  - `/english`
  - `/admin`
  - `/admin/skills`
  - `/api/skills`
  - `/api/reports/history`

---

### P1：接入 MAP Language Arts Skills

状态：已完成并已验证。

原计划：

- 等用户提供 `MAP Language Arts` Skills 列表。
- 导入 Skills JSON。
- Language Arts 前端读取 Skills 树。
- 出题接口改为按 Skill 出题。
- Report 继续按 Skill / Detail 诊断。

实际完成：

- Skills 当前内容保存在 SQLite，`data/skills/` 保留旧版分模块导入文件。
- `MAP Language Arts` Skills 已导入：`data/skills/map_language_arts.json`。
- 当前数量：`342` 条 Language Arts Skills。
- 前端读取 Skills Tree：`Grade -> Topic -> Skill -> Detail`。
- 前端选择流程：
  - `Grade`
  - `Topic`
  - `Skill`
  - 不直接选择 `Detail`
- 出题逻辑：
  - 按 `Grade + Topic + Skill` 选中一组 Details。
  - AI 出题时自动覆盖该 Skill 下的多个 Detail。
  - 题目顶部显示可读 `Detail`，不是 type id。
  - 题目中 `<u>...</u>` 会安全渲染为下划线。
- Report 逻辑：
  - `Weak Knowledge Points` 显示可读 Detail。
  - `Recommended Next Practice` 显示可读 Detail。
  - 后端会把 AI 返回的 detail id 映射为真实 Detail 文本。
  - 评估结果会写入 SQLite 练习报告表。

P1 说明：

- 原计划里写过“按 `skill_id` 出题”。现在根据产品确认，实际采用的是更适合学生的方式：按 `Grade / Topic / Skill` 出题，不让学生选择单个 Detail；系统内部自动覆盖多个 Detail，并在报告中指出薄弱 Detail。

验证结果：

- `data/skills/map_language_arts.json` 可读取。
- Skills tree 可生成。
- `/api/map/language-arts/skills/tree` 可访问。
- `/api/map/language-arts/generate` 路由已注册。
- `/api/map/language-arts/evaluate` 路由已注册。
- 模拟 AI 验证通过：
  - 能按 `Grade 6 / Grammar and mechanics / Spelling` 生成题目。
  - detail id 会映射为真实 Detail。
  - Report 的 weak point 和 recommendation 都显示真实 Detail。

---

### P2：接入 MAP Reading Skills

状态：Pending。

已完成基础：

- `MAP Reading` Skills 数据已导入：`data/skills/map_reading.json`。
- 当前数量：`154` 条 Reading Skills。
- Skills 管理后台可以查看和启用/停用 Reading Details。

待完成：

1. 新增 Reading 后端服务：
   - `services/map_reading_service.py`
2. 新增 Reading API：
   - `GET /api/map/reading/skills`
   - `GET /api/map/reading/skills/tree`
   - `POST /api/map/reading/generate`
   - `POST /api/map/reading/evaluate`
3. Reading 前端接通：
   - `Grade -> Topic -> Skill` 选择。
   - 不直接选择 Detail。
   - 题目覆盖多个 Detail。
4. Reading 题型策略：
   - passage comprehension
   - inference
   - vocabulary in context
   - textual evidence
   - source-based reasoning
5. Reading Report：
   - 按 Skill / Detail 诊断。
   - Weak Knowledge Points 显示可读 Detail。
   - Recommended Next Practice 指向具体 Detail。
6. Daily Reports：
   - Reading 完成评估后写入 SQLite 练习报告表。
   - Daily Reports 前端增加 `MAP Reading` 模块过滤项。

注意：P2 当前保持 Pending，不在本轮继续实现。

---

### P3：接入 Word Palace Vocabulary Skills

状态：已完成并已验证。

已完成：

- `Word Palace Vocabulary Skills` 数据已导入：`data/skills/word_vocabulary_skills.json`。
- 当前数量：`139` 条 Vocabulary Skills。
- Skills 管理后台可以查看和启用/停用 Vocabulary Skills Details。
- Word Palace 前端已拆分二级入口：
  - `Daily Word`
  - `Vocabulary Skills`
- `Daily Word` 保留词库选择、题量、`cloze / match / passage_cloze`、批改和 Daily Reports；答题流程已改为先选择答案，再点击 `Submit Answer` 后显示结果。
- `Passage Cloze` 会先从所选词库选择 5 / 10 / 15 / 20 个单词，生成一段上下文通顺的短文，并让学生为每个空选择唯一正确答案。
- `Daily Reports` 的 Word Palace 历史卡片会直接展示错词，展开详情后可查看每题或每个空的学生答案、正确答案和解析。
- `Vocabulary Skills` 前端读取 Skills Tree，选择流程为：
  - `Grade`
  - `Topic`
  - `Skill`
  - 不让学生直接选择 Detail。
- 选择 Skill 后，页面会展示该 Skill 下启用的 Detail，方便确认练习覆盖范围。
- 新增后端服务：`services/vocabulary_skills_service.py`。
- 新增 API：`api/vocabulary_skills.py`。
- API 已同时注册根路径和 `/learningcenter` 前缀。
- 出题逻辑会根据 `Grade / Topic / Skill` 自动覆盖多个 Detail。
- 题目、评估报告和 Daily Reports 都显示真实 Detail 文本，不显示内部 detail id。
- 评估报告输出：
  - `score`
  - `total`
  - `correct_count`
  - `accuracy`
  - `question_results`
  - `weak_knowledge_points`
  - `recommended_next_practice`
- 评估完成后写入 SQLite 练习报告表：
  - `module`: `word_vocabulary_skills`
  - `module_label`: `Vocabulary Skills`
- Daily Reports 前端已支持筛选和展示 `Vocabulary Skills` 历史报告。

报告页一致性：

- Daily Word、Vocabulary Skills、MAP Language Arts 的结果页都提供：
  - `Practice Same Skill`
  - `Back to Selection`
  - 对应 Home 入口
- Vocabulary Skills 和 MAP Language Arts 的 Weak Knowledge Points 支持按弱项 Detail 单独再练。
- Vocabulary Skills 和 MAP Language Arts 的 Recommended Next Practice 会提升一个难度等级并可直接生成练习。

---

### P4：Word Palace 异步分批出题

状态：已完成并已验证。

- Daily Word 的 `cloze` / `match` 与 Vocabulary Skills 创建后台生成任务后立即返回 `job_id`，页面不再等待全部题目一次性生成。
- 首批固定生成 3 题；前端收到首批后立即进入答题，轮询期间会追加后续题目，并保留学生已经选择的答案。
- 学生答到尚未生成的位置时，只在当前题位等待，不阻塞已经可答的题目。
- `Passage Cloze` 需要一次生成完整短文及全部空位，继续使用同步完整生成流程。
- 任务状态保存在 SQLite `generation_jobs` 表中，支持 Gunicorn 多 worker 共享进度。
- 状态包括 `queued`、`generating`、`completed`、`partial_failed`、`failed` 和 `cancelled`。
- 后续批次失败时保留已经生成的题目；取消、超时和过期清理可避免页面无限 loading。
- 原有同步 `/generate` API 保留兼容。

验证结果：完整测试集 `33 passed`；SQLite 迁移幂等、完整性检查及外键检查通过。

---

## Skills 数据结构

Skills 统一存储在：

```text
data/skills/
├── index.json
├── map_language_arts.json
├── map_reading.json
└── word_vocabulary_skills.json
```

当前 Skills 数量：

| 文件 | 模块 | 数量 | 状态 |
|---|---|---:|---|
| `map_language_arts.json` | MAP Language Arts | 342 | P1 已接通 |
| `map_reading.json` | MAP Reading | 154 | P2 Pending |
| `word_vocabulary_skills.json` | Word Palace Vocabulary Skills | 139 | P3 已接通 |

每条 Skill 使用统一结构：

```text
Grade | Topic | Skill | Detail
```

例如：

```text
Grade 6 | Grammar and mechanics | Spelling | Learn to spell words with prefixes: ex-, in-, mid-
```

---

## 技术栈

- 后端框架：FastAPI
- AI 服务：OpenAI API
- 前端：静态 HTML + Tailwind CSS + 原生 JavaScript
- 数据持久化：SQLite（WAL 模式，统一数据库）
- Python：3.11+

---

## 本地持久化数据

以下为默认存储位置。使用自定义路径时，需另行核对和备份外置数据。

```text
data/learning-center.sqlite3   # 统一数据库：词库、Skills、报告、Todo、异步生成任务等
data/library_registry.json     # 旧词库元数据及迁移/部署备份来源
data/library_archive.json      # 旧归档词库数据及迁移/部署备份来源
data/*.txt                     # 旧活动词库内容及迁移来源
data/report_history.json       # 旧报告迁移来源
data/skills/*.json             # Skills 种子与旧数据迁移来源
data/learning-todo/            # 旧任务、积分迁移来源和 Todo 备份
data/model-settings.json       # 旧模型选择迁移来源
data/gallery-assets/*          # Gallery 上传的原始图片，由全量 data 快照保护
data/reading-books/<book-id>/  # Book Reading 的原始 PDF 与可选封面
```

应用启动和 `scripts/migrate_to_sqlite.py` 会检查数据库结构。单独导入 `main` 或路由模块不会触发旧文件迁移。主数据和 Todo 首次导入在同一个事务中完成。已经迁移过的库改换目录后沿用原标记，不会重新读取旧文件覆盖记录。

缺少标记的非空库会跳过旧数据导入并告警。历史上只完成一部分迁移的库，仅在原目录且缺失部分的目标为空时允许补导。不要删除标记来重跑迁移。部署前保护整个服务器 `data/`、`.env` 和运行日志，按[安全更新步骤](updateNew.md)核对迁移状态和学习记录。

---

## 页面入口

- `/`：Jingsen.cc 个人主页，包含 Learning Center、Gallery、Baseball 三个栏目入口
- `/learningcenter`：Learning Center 入口，继续跳转到现有学科门户
- `/portal`：兼容保留的学科门户地址
- `/gallery`：Gallery 公开瀑布流，展示从后台发布的拍摄内容
- `/baseball`：BaseballMaster 自主品牌介绍、棒球比赛记录大师下载与棒球训练助手预告；比赛表现、训练观察和球场手记标为建设中
- `/baseball/familymeeting/query`：棒球家庭会议；父母分别填写、双方提交后输入会议密码共同查看，记录阶段性方向与行动
- `/english`：英语模块首页
- `/english/reading`：孩子使用的 Book Reading 选书、选章节、问答与阅读总结
- `/admin`：统一 Admin 管理中枢与登录入口
- `/admin/index`：个人主页文字、荧光滚动条文案、栏目链接与主视觉管理
- `/admin/learningcenter`：Learning Center 管理首页，包含词库、Skills、Todo 与模型管理
- `/admin/learningcenter/new`：新增词库
- `/admin/learningcenter/merge`：合并英语词库，预览去重结果并分别设置原词库保留现状、停用或归档
- `/admin/learningcenter/library?id=<library_id>`：词库详情/编辑
- `/admin/learningcenter/word-matching`：新建、编辑和管理 Word Matching 配对词库
- `/admin/learningcenter/skills`：Skills 知识点查看和启用/停用维护
- `/admin/learningcenter/todo`：Learning Todo 管理
- `/admin/learningcenter/models`：全站 AI 模型管理
- `/admin/learningcenter/reading`：上传 PDF、核对章节、发布书籍及查看完整阅读记录
- `/admin/gallery`：Gallery 图片上传与内容资料管理
- `/admin/baseball`：Baseball 管理入口，包含家庭会议入口
- `/chinese`：语文练习
- `/math`：数学页面

> 从 `/learningcenter/portal` 进入 Admin 时仍会先验证现有后台密码，验证后跳转到统一的 `/admin` 地址。旧 `/learningcenter/admin*` 与上一版 `/admin/homepage`、`/admin/todo` 等页面地址会重定向到新的分层地址。

---

## 主要 API

### Word Palace / Daily Word

- `POST /api/english/generation-jobs`
  - `cloze` / `match` 的异步分批生成入口；创建后返回 `job_id`。
- `GET /api/english/generation-jobs/{job_id}`
  - 参数：`after`；返回游标后的新题和 `queued/generating/completed/partial_failed/failed/cancelled` 状态。
- `DELETE /api/english/generation-jobs/{job_id}`
  - 取消尚未完成的后台生成任务。
- `GET /api/english/generate`
  - 参数：`count`, `library`, `mode`（`cloze` / `match` / `passage_cloze`）
  - 保留兼容；`passage_cloze` 继续使用此完整生成接口，`count` 只支持 `5`, `10`, `15`, `20`。
- `GET /api/english/libraries`
- `GET /api/english/library/{library_name}`
- `POST /api/english/grade`
  - 批改完成后写入 SQLite 练习报告表。
  - `passage_cloze` 会按每个 blank 单独计分，并保存错词到历史报告。

### Word Palace / Word Matching

在后台词库列表或配对词库详情页可以启用、停用、归档和取消归档。新建时默认启用，也可以取消「创建后立即启用」。停用后仍可编辑。归档后只能查看，取消归档后仍为停用，需手动启用。学生只能选择已启用且未归档的词库开始练习，已开始的练习仍可在有效期内交卷。普通词库与同名配对词库的状态互相独立。

- 管理员通过 `GET /api/admin/word-matching/banks` 查询。默认包含停用项、隐藏归档项。`include_disabled` 和 `include_archived` 可分别控制这两种状态。
- 管理员通过 `PATCH /api/admin/word-matching/banks/{id}/status` 提交 `{"enabled": true}` 或 `false`，通过 `PATCH /api/admin/word-matching/banks/{id}/archive` 提交 `{"archived": true}` 或 `false`。编辑时省略 `enabled` 可保留当前状态。
- 学生端的 `GET /api/english/word-matching/banks` 和 `POST /api/english/word-matching/attempts` 均检查可用状态。以上接口也支持 `/learningcenter` 前缀。

### Word Palace / Vocabulary Skills

- `POST /api/word-palace/vocabulary-skills/generation-jobs`
- `GET /api/word-palace/vocabulary-skills/generation-jobs/{job_id}`
  - 参数：`after`；前端在首批 3 题后开始作答，并继续获取后续批次。
- `DELETE /api/word-palace/vocabulary-skills/generation-jobs/{job_id}`
- `GET /api/word-palace/vocabulary-skills/skills`
  - 参数：`grade`, `topic`, `skill`, `enabled_only`
- `GET /api/word-palace/vocabulary-skills/skills/tree`
  - 返回：`Grade -> Topic -> Skill -> Details`
- `POST /api/word-palace/vocabulary-skills/generate`
  - 当前请求重点字段：`grade_level`, `topic`, `skill`, `difficulty`, `question_count`, `option_count`, `include_explanation`, `detail_focus`。
- `POST /api/word-palace/vocabulary-skills/evaluate`
  - 评估完成后写入 SQLite 练习报告表，模块标识为 `word_vocabulary_skills`。

### MAP Language Arts

- `GET /api/map/language-arts/skills`
- `GET /api/map/language-arts/skills/tree`
- `POST /api/map/language-arts/generate`
  - 当前请求重点字段：`grade_level`, `topic`, `skill`, `difficulty`, `question_count`, `option_count`, `include_explanation`, `subskill_focus`。
- `POST /api/map/language-arts/evaluate`
  - 评估完成后写入 SQLite 练习报告表。

### Book Reading

- `GET /api/reading/books`：孩子端读取已发布书籍与章节。
- `POST /api/reading/sessions`：按所选章节生成 3、4 或 5 个引导问题并创建一次阅读记录；`question_focus` 可选择 `main_idea`、`detail` 或 `mixed`。
- `GET /api/reading/sessions/{session_id}`：使用该次阅读的随机访问凭证恢复进度。
- `POST /api/reading/sessions/{session_id}/answers`：提交文字答案；模型可追加一次有针对性的追问。
- `POST /api/reading/sessions/{session_id}/finish`：生成孩子可读总结和家长评估。
- `/api/admin/reading/*`：受 Admin 会话保护的 PDF/封面上传、书籍资料、章节、发布状态和完整报告接口。

PDF 上传限制默认 80MB。章节优先读取 PDF 书签目录，其次识别每页章节标题，再使用当前模型辅助判断；扫描图片型 PDF 暂不发布，需换用带可选择文字层的版本。普通章节问答隐藏参考答案、页内证据和家长备注；Shoe Dog 预习课逐题提交后开放该题的参考标答。提问和评估鼓励孩子用自己的总结与表达体现理解，不要求摘抄原文。语音输入因当前模型供应商不支持转写接口而暂时移除。

Reading 的最终总结以逐题理解结果和实际回答为依据，不把完成题目、持续尝试或提交占位文字当作理解优势。`test`、`asdf`、`skip` 等占位回答会得到一次不泄露答案的重试提示；如果整次阅读仍只有重复占位回答，系统会直接给出明确的 `needs_support` 总结，不再让模型生成泛化表扬，也不会为这类回答额外消耗评分与总结 Token。

### 英语词库合并

在 Admin → Learning Center → 词库操作中选择「合并英语词库」。选择至少两个未归档的英语词库（可包含已停用词库），填写新名称并设置新词库是否立即启用。可搜索、多选、批量或逐个设置原词库的处理方式：保留现状维持当前启用状态；停用保留在普通列表但停止出题；归档移入归档列表并停止出题，可随后恢复。原词条完整保留。

合并先去除词条首尾空格，再忽略大小写去重，按列表顺序保留首次出现的写法。页面展示原词条数、重复数、合并后数量、完整词条和各原词库的处理方式，预览确认后保存。

- `POST /api/admin/libraries/merge-preview`：请求为 `name`、`enabled`、`sources: [{library_id, action}]`，其中 `action` 为 `keep` / `disable` / `archive`，默认 `keep`；返回统计、词条和 `preview_token`，不写入数据。
- `POST /api/admin/libraries/merge`：提交相同设置及预览返回的 `preview_token`，返回新词库详情、`source_count` 和 `duplicate_count`。预览后原词库内容、状态或设置变化时，需重新预览。
- 两个接口均要求 Admin 会话，并支持 `/learningcenter` 前缀。新词库名称不得与现有或归档词库重名。创建新词库及更新原词库状态使用同一个 SQLite 事务，失败全部回滚；无需数据库迁移或新增依赖。

### Skills 管理

- `GET /api/skills`
  - 参数：`module`, `section`, `grade`, `topic`, `skill`, `enabled_only`
- `GET /api/skills/tree`
  - 参数：`module`, `section`, `enabled_only`
- `GET /api/skills/sections`
- `PATCH /api/skills/{skill_id}`
  - 当前主要用于启用/停用 Detail。

### Daily Reports

- `GET /api/reports/history`
  - 参数：`days`
  - 参数：`module`

### 语文

- `GET /api/chinese/generate`
- `GET /api/chinese/libraries`
- `POST /api/chinese/grade`

### 数学

- `GET /api/math/generate`

---

## `/learningcenter` 前缀兼容

当前后端路由同时注册根路径和 `/learningcenter` 前缀，例如：

- `/api/map/language-arts/generate`
- `/learningcenter/api/map/language-arts/generate`
- `/api/word-palace/vocabulary-skills/generate`
- `/learningcenter/api/word-palace/vocabulary-skills/generate`
- `/api/skills`
- `/learningcenter/api/skills`
- `/api/reports/history`
- `/learningcenter/api/reports/history`
- `/api/reading/books`
- `/learningcenter/api/reading/books`

前端页面会根据当前路径自动处理 `/learningcenter` 前缀。

---

## Codex 交接说明

迁移到 Codex 后建议先做以下检查：

```bash
python3 -m py_compile main.py api/reading.py models/reading_schemas.py services/reading_service.py database/sqlite.py
node -e "const fs=require('fs'); for (const f of ['static/english.html','static/reading.html','static/admin.html','static/admin_reading.html']) { const html=fs.readFileSync(f,'utf8'); const scripts=[...html.matchAll(/<script[^>]*>([\\s\\S]*?)<\\/script>/gi)].map(m=>m[1]); scripts.forEach(s=>new Function(s)); console.log(f+': ok'); }"
pytest -q
```

然后启动：

```bash
python3 -m uvicorn main:app --host 127.0.0.1 --port 8000
```

重点查看：

- `http://127.0.0.1:8000/english`
- `http://127.0.0.1:8000/english/reading`
- `http://127.0.0.1:8000/admin`
- `http://127.0.0.1:8000/admin/learningcenter/reading`

---

## 后续优先级

1. **P2：MAP Reading**
   - 保持 Pending。
   - 等 Vocabulary Skills 稳定后再做 Reading 出题和评估。
2. **Book Reading 后续**
   - Audio Book 与自由对话模式保持 Pending。
   - 当前版本要求 PDF 带文字层；扫描 PDF 的 OCR/Vision 识别暂未实现。

---

## 发布流程

所有新改动统一走：`codex/功能分支 → PR 到 deploy/tencent-learningcenter-path → GitHub 合并 → 部署合并后的提交`。

禁止直接推送、强推生产分支，或部署尚未合并的功能分支；`main` 暂不调整。PR 必须说明验证、数据/迁移影响与回退方案，并同步更新 `CHANGELOG.md`。提交 PR 不代表获得合并或部署授权。

历史 PR 补录与提交范围见 [`docs/pr-backfill-2026-10-22.md`](docs/pr-backfill-2026-10-22.md)。部署前置条件与安全操作见 [`updateNew.md`](updateNew.md)。这些仓库规范不等同于 GitHub 服务端分支保护；`update_safe.sh` 本身不会验证 PR 是否已合并。

## 服务器更新提醒

线上 app 目录：

```bash
/www/wwwroot/learningcenter/app
```

线上更新时请使用 `updateNew.md` 中的安全更新命令，确保：

- 先备份线上 `data/`
- 保留线上 `.env`
- 不覆盖线上词库和 Skills 数据
- 使用 `www` 用户执行 git，避免 `dubious ownership`
- 通过新版更新脚本运行 `scripts/migrate_to_sqlite.py --require-safe-import`，遇到保护状态先停下核查
- 运行 `scripts/validate_persistent_data.py` 并确认 SQLite 完整性
- 更新完成后重启或平滑重载 Gunicorn，再检查 `/health` 和异步 generation-jobs API

首次取消跟踪 `server.log` 时须在同步前停写，从已获准的合并提交提取新版 `update_safe.sh` 在仓库外执行。脚本会备份并核对原有日志。详见 [安全更新步骤](updateNew.md)。


### Shoe Dog：12 节课预习

- `/english/reading` 中选择 Shoe Dog，按老师大纲展示 12 节预习课；原始章节及历史学习记录保留。
- 每课展开老师 Note、原文讨论题及两道固定英文引导题；课程配置为 `services/curricula/shoedog-v1.json`，后续修订须变更版本。
- 草稿支持自动/手动保存到 SQLite，未同步输入保留在本浏览器；同一浏览器可分别恢复各课。访问其他设备须保留对应会话凭证，本功能没有新增学生账号或跨设备自动发现。
- 每课独立保存为一个预习 session，可任意顺序逐题提交，立即查看自己的回答、英文参考标答、理解程度与具体点评；也可一次提交剩余题目。最后一题提交后自动完成并保存整体总结，已提交题目只读。模型失败保留草稿和此前已保存的评估；并发版本校验阻止过期窗口覆盖服务器内容。
- 当前课程版本 v3 含 62 道题的固定参考标答，属于系统根据本课材料整理的示范答案，并非老师原始标准答案；评价接受有文本证据的合理不同观点。标答在提交前从公开书架、课程快照与未提交题目响应中移除，提交后随会话持久化并可反复回看，重新打开不调用模型、不重新评分。旧预习会话按完全匹配题目补齐缺失标答，保留原回答、评估与完成时间。
- 课程按原书章节顺序匹配（包含两个 1975），Night 排除致谢等书末材料；不匹配的版本需人工核对章节，不套用错误页码。课程 Note、问题及原文在开始时保存快照。
- 本功能最初随 Schema v6 引入，当时新增 `reading_sessions.preparation_json`，默认旧记录为 `{}`。部署必须保留服务器 `data/`，课程配置随代码发布，不能用本地数据库覆盖线上数据库。
- 测试：`python -m pytest tests/test_reading.py tests/test_reading_preparation.py tests/test_sqlite_migration.py -q`。

## 家庭学习对话

Learning 首页的「学习对话」打开 `/learningcenter/chat`。在服务环境中设置独立的 `FAMILY_CHAT_PASSWORD` 后，家人可从不同设备进入同一个学习空间。留空会锁定入口。口令更换后，旧设备需重新输入。生产 HTTPS 请启用现有的 `ADMIN_COOKIE_SECURE` 安全 Cookie 配置。

解锁后点页顶「给我起名」可以为对话伙伴起名，再点名字即可修改。家人共享这个称呼，打开历史对话会显示当前名字，已保存的回答正文保留原文。

对话使用现有 V-API 配置和 Admin 选择的模型。第一版支持文字输入、流式文字回复、自动保存、重命名、项目归类及项目指令。SQLite 保存完整聊天记录，每次模型请求携带当前项目指令和最近的完整问答，总上下文按 32,000 字符控制，回复长度沿用 V-API 和所选模型的默认设置。项目中的其他聊天独立保存。

助手回复支持 Markdown 标题、列表、表格、代码块，以及行内和独立 LaTeX 公式。使用「复制原文」可取得模型返回的 Markdown。打开历史记录时，页面会用同样的方式重新排版。

联网默认「自动」，由当前对话模型判断是否需要检索公开资料。「关闭」随对话保存，「本次必查」只影响下一次提问。搜索模型固定为现有 V-API 的 `gemini-3.5-flash-lite-search`，通过 Gemini 原生流式接口调用 Google 搜索。搜索请求只携带模型提取的检索词。检索工具返回来源后，页面先显示最多五个可打开的链接。资料整理完成后，对话模型开始组织回答，最终来源随回复一起保存。未取得检索记录、可用来源或完整资料时会提示重试。
