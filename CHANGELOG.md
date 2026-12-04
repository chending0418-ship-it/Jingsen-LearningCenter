# Jingsen Learning Center 更新日志与运维纪要

本文记录重要功能、数据架构和线上运维变更，供后续开发、部署、故障排查和恢复时查阅。

- 记录顺序：新记录在前。
- 代码依据：Git 提交、仓库文档及实际线上检查结果。
- 安全约定：不在本文记录密码、API Key、私钥或其他凭据。
- 维护约定：每次功能、修复、数据迁移、部署、基础设施或线上事故处理完成后，必须在同一任务内主动更新本文，无需用户再次提醒；单纯维护本文不递归生成新条目。
- 当前生产分支：`deploy/tencent-learningcenter-path`。
- 当前公网入口：`https://jingsen.cc/learningcenter/`。

## 2026-11-12：GitHub 默认分支切换到发布分支

- 仓库所有者把 GitHub 默认分支从 `main` 改为 `deploy/tencent-learningcenter-path`。仓库首页、默认克隆和新建 PR 的默认目标现在都指向正在维护的分支。
- 对照切换前后的远端引用，只有默认指针 `HEAD` 改变，所有分支和回滚标签的提交均一致。发布分支仍指向 `809ffd7bcc9e6e29b6196eb2da8ddc91eec745cc`。开放的 #55 和 #57 仍以该分支为目标。
- 部署脚本仍明确指定发布分支。本次无需部署或迁移。公网首页和健康接口返回 HTTP 200，健康状态为 `healthy`。公网英语和 Todo 页面与发布分支的静态文件逐字节一致。
- 如需回退，由仓库管理员在 GitHub Settings 的 Default branch 中重新选择 `main`，然后复查远端 `HEAD` 和公网健康。

## 2026-11-12：清理 36 条已归档的远端分支

- 为减少 GitHub 分支列表中的历史条目，移除 20 条已通过 PR 合入发布分支的工作分支、6 条提交已在发布历史中且已补录的旧分支，以及 10 条发布记录已由 [PR #56](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/56) 归档的文档分支。远端分支由 58 条减至 23 条，其中包含本次记录 PR 的工作分支。
- 删除前逐一核对分支末端、合并或归档证据，并检查开放 PR 和本地上游。批量删除时仅接受已核对的分支提交。剩余分支包括 18 条有本地分支跟踪的上游、2 条开放 PR 的分支和 3 条长期分支。
- 删除后重新对照全部远端引用，确认默认分支 `main`、发布分支 `deploy/tencent-learningcenter-path`（`809ffd7bcc9e6e29b6196eb2da8ddc91eec745cc`）、回滚标签和 #55 的分支均保持原提交。公网首页返回 HTTP 200，健康检查返回 `healthy`。无需部署或数据迁移。
- 恢复前确认远端分支名仍空闲，再用下表中的原提交重建同名分支。已验证备份可恢复全部 36 个分支末端。若分支名已被重新使用，先核对新分支的用途。

| 远端分支 | 相关 PR | 删除前提交 |
| --- | --- | --- |
| `codex/backfill-family-meeting` | [#4](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/4) | `2a16d02684a297eece7fc8442a7100f3d044742b` |
| `codex/baseball-production-20261106` | [#16](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/16) | `20ed8eaed221edc2b907865fe9d9a02cb8b8f592` |
| `codex/baseball-release-record-20261106` | [#15](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/15) | `7e0797908c1e0d0fe3f3d720a882662c13e928eb` |
| `codex/factorization-week2` | [#5](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/5) | `c53dec9422307e733a954ae0f47b59cdbfeb2ad4` |
| `codex/family-meeting-host-guide` | [#21](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/21) | `e1687aff9c5068a6d6620112718f94d6b8775e15` |
| `codex/family-meeting-mobile-save` | [#19](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/19) | `89a98ee803eff6e2ee8b677d747635a15a6f81af` |
| `codex/family-meeting-opening-art` | [#25](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/25) | `7050c7986dd24dda5bf6d00cbb004f6839099bdd` |
| `codex/family-meeting-opening-brief` | [#23](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/23) | `27e03c921bd76d98a1c90f7adc3117b6beb66e5c` |
| `codex/math-factorization` | [#2](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/2) | `29e790da5dc7afd3ed611de94b53fd8ad83ef69b` |
| `codex/production-pr-policy` | [#9](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/9) | `e6249290856acdc9dd755fc9a809e859ca3d1aa0` |
| `codex/reading-feedback-cards` | [#8](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/8) | `9181e9f8c7bd3d8939b71a43dbca5e39f6f12c5a` |
| `codex/reading-reader-release-record-20261106` | [#14](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/14) | `2a7441ef646569c8ba67b84a7162598e2cdd0d89` |
| `codex/reading-speed-release-record-20261106` | [#18](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/18) | `c8aa87f6fb58e8b4c2025818de9dbd0deec7befd` |
| `codex/reading17-release-record-20261106` | [#11](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/11) | `df753cb45d2440555e3a98af7ac53c50d4aaa9a8` |
| `codex/reconcile-release-docs-20261112` | [#56](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/56) | `2046812328ee9e0e0bdc2174ad144903bef34d78` |
| `codex/record-cloze-length-rollout` | [#43](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/43) | `aa153045985feb3ace09881e98d3a23ee9b093fc` |
| `codex/record-cloze-slots-rollout` | [#49](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/49) | `e30189cfba97956b993bca6e6af223e2ef0bf96f` |
| `codex/record-deepseek-flash-rollout` | [#41](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/41) | `15f25ee455c1dd76876162729d61e77637b05e57` |
| `codex/record-family-meeting-art-rollout` | [#26](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/26) | `44bfbc66ac762594e96c53f3e9a5eaf85e39fe27` |
| `codex/record-family-meeting-guide-rollout` | [#22](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/22) | `4316cebf447f1b6c5864f614ac498da172b5c44b` |
| `codex/record-family-meeting-mobile-rollout` | [#20](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/20) | `b8d5f228af5f67f595ca57a336826232696e8528` |
| `codex/record-family-meeting-opening-rollout` | [#24](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/24) | `0d143b1f8cb43ce050c320e8e295fd72b3bc8541` |
| `codex/record-family-schedule-recurrence-rollout` | [#47](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/47) | `463334871e84d06d6405c4aa38ec57b562bf7245` |
| `codex/record-family-schedule-rollout` | [#45](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/45) | `48fb850d9caec6f0ee11429bb6074b3f2c10b1d1` |
| `codex/record-initial-cloze-direct-rollout` | [#39](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/39) | `a74797ab4e56fcf201e0f9fa5ef565441013ff07` |
| `codex/record-initial-cloze-luna-rollout` | [#37](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/37) | `c547a3604f493fe6c07f7d38538fccc6d89db204` |
| `codex/record-initial-cloze-rollout` | [#34](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/34) | `88e86ca7b4e5fd383492335d673709f227a397d5` |
| `codex/record-production-key-rotation` | [#35](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/35) | `bcd648ae31ed5e7a5e3f79adc93c3341d4a7ec62` |
| `codex/record-todo-memory-curve-rollout` | [#53](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/53) | `11a3ac1099752be28d1e9e171088691d7cbdfe8d` |
| `codex/record-word-matching-rollout` | [#28](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/28) | `2525d0073fda955e78f3ce997ad1422cb8d9aae7` |
| `codex/record-word-matching-spelling-rollout` | [#30](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/30) | `9fb123932d563692956d7867cbe51bbd2e07ca8d` |
| `codex/record-word-matching-toolbar-rollout` | [#32](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/32) | `6b142173c8eb6f91a5d4067afc09c948eb643ea7` |
| `codex/shoedog-english-questions` | [#7](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/7) | `e76c5b40bcf06eec9efe35cc05147ece7286532f` |
| `codex/shoedog-preparation-release` | [#6](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/6) | `41df06f1a59541eebc97102473731bc995262f06` |
| `codex/todo-memory-curve` | [#52](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/52) | `861bc1f513c23dd5cfa5a7475e324ac64eff95fa` |
| `codex/todo-semester-timetable` | [#54](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/54) | `a01053092a93f5855834e2c2062d5fa8f724f57c` |


## 2026-12-04 MAP 清零重练生产发布与首次清零

- [功能 PR #88](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/88) 测试提交 `cab2f24e0c38c3da76a63062b0db8e4edbe157f5`。生产发布分支的 GitHub 合并结果为 `5e233823c7bbf7ce668c359e1dd627b947293b57`，核对第二父提交、文件树以及运行服务器 HEAD 后完成发布。
- 按安全流程停写，快照 `/www/wwwroot/learningcenter/backups/releases/20261204-214418-3009006` 含 141 项文件。核对环境、词库、SQLite 完整性、外键、37 张表结构及原应用状态后，恢复服务前以一次性事务归档旧 MAP 状态并清零 44 个考点和错题池续练位置。存档键 `map_sprint_before_full_reset_20261204` 的内容与快照内原状态逐项一致，重复执行会跳过。
- 服务器只读查询与原 Edge 浏览器均核实答对数和错题数为零，六个分类均显示 0%。公网手机视口验证单考点的确认、取消操作及进度访问保护；内网与公网健康检查正常。重新作答后正常积累新成绩。
- 需要恢复原始成绩时，先备份现状，再从上述存档或快照按考点恢复并保留新成绩。只恢复相关 MAP 数据，轮次校验应继续生效。

## 2026-12-04 MAP 小考点清零重练

- 44 个小考点各自提供「清零重练」。确认后从第一题开始，本考点的成绩和错题一起清空，其他考点继续沿用原进度。目录、分类进度、完成数和错题池按新成绩更新。
- 每次清零在 SQLite 事务内更换该考点的练习轮次。其他设备刷新或恢复连接后取得新轮次，老浏览器、未完成的请求及旧离线记录不能回填已清零的进度。未连接家庭空间时可读取不含成绩的轮次标识，连接后可补传本轮新答案。
- 按要求在生产发布时一次性清空目前所有 MAP 答题情况及续练位置。操作前保留发布快照，并在同一数据库事务中存档原始 MAP 状态后执行清零，使用一次性标记防止重复执行。
- 230 项 Python、17 项 JavaScript 测试通过，隔离库逐个验证 44 个小考点。实测取消、确认、单考点清零、另外设备离线答题后重连、旧版缓存重放、新设备补传及重新开始后跨设备计分。
- 无表结构变更。需恢复误清的数据时，先保全清零后产生的新成绩，再按考点核对快照与存档后合并恢复。应用回退须保留轮次检查，避免旧版写入恢复清零前的成绩。

## 2026-12-04 MAP 分类进度生产发布验收

- [功能 PR #86](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/86) 测试提交 `a1b2b0e0c2da728aa917d4bc5d33e1b78141c702`，GitHub 合并提交 `b8c80661ec8840f0b5d67fb895938ecfcf1b38a2`。服务器核对合并结果后执行安全发布，HEAD 与合并结果一致。
- 发布前快照 `/www/wwwroot/learningcenter/backups/releases/20261204-213906-3007617` 含 141 项文件。37 张表结构、应用状态、环境文件及活动与归档词库核验通过，SQLite 完整性及外键正常。内外网健康检查通过，公网手机视口核对六个分类的总题数合计 275 题。
- 本次无数据迁移。回退时通过撤回 PR 按相同备份与验收流程发布，服务器成绩继续保留。

## 2026-12-04 MAP 考点目录显示分类进度

- 为方便 Jingsen 选择下一组练习，六个大分类标题旁显示已答对题数、该分类总题数和完成百分比。统计沿用逐题掌握记录，错题订正后随同步更新，多次答对同题只计一次。
- 按题库归属核对六组题数为 57、48、47、51、53、19，合计 275 题。两个独立浏览器会话验证零进度、部分完成、全部完成、错题订正后跨设备更新、重复上传及筛选。在 320 至 1920 像素宽度验证排版。
- 仅改动目录脚本与样式，无数据或数据库结构迁移。需要回退时通过撤回 PR 按安全发布流程重新部署，既有成绩和错题池继续保留。

## 2026-12-04 MAP 进度与错题池生产发布验收

- [功能 PR #84](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/84) 的测试提交为 `7d4bce3d62cd69f12902af92e99759755c0bc2c0`。GitHub 合并结果为 `0c9a36ef3558e8adb700edac18623b1f7c8e1660`，已核对发布分支、第二父提交与文件树，服务器 HEAD 正是该合并结果。
- 在暂停服务写入期间按 `update_safe.sh` 备份并发布。快照为 `/www/wwwroot/learningcenter/backups/releases/20261204-213535-3006640`，清单含 141 项文件。核对环境文件、活动与归档词库，发布前后 37 张 SQLite 表的结构及已有 `app_state` 内容一致，完整性与外键检查通过。
- 生产服务重启后，内网与公网健康检查通过。公网练习页、两份脚本和样式与已验收提交逐字节一致，匿名访问进度接口返回 401。原 Edge 浏览器已显示同步完成，已答对数和待复练数均与生产 SQLite 的只读查询相符。双设备的写入、断网和订正测试在隔离库完成。
- 回退时通过撤回 PR 发布旧版应用并保留服务器的 MAP 记录，按现有流程备份、校验及恢复服务。

## 2026-12-04 MAP 跨设备续练、错题池与大字练习页

- Jingsen 在另一台手机或电脑连接家庭进度后，可以继续上次的考点，也可以从目录或题页进入独立错题池。练习页沿用 English 主题，拓宽答题区并增大题干、选项和解析字号，手机可纵向滚动阅读长题。
- 沿用家庭学习空间口令和已登录的管理会话。服务端将记录保存在 SQLite 的 `app_state`，随现有数据快照备份，无表结构迁移。原浏览器连接后自动合并原有答对记录和待复练错题，离线作答保存在本机，恢复连接后补传。
- 按题目合并，首次答对的完成状态永久保留。错题另按最近一次答题的结果判定，订正后移出，再次答错可重新加入。旧版仅保存最终答对状态或最近答错时间，已经订正的历史错题无法追溯。
- 229 项 Python、17 项 JavaScript 测试通过。使用独立桌面和手机浏览器会话验证旧记录导入、错题复练、考点续练、断网补传以及触屏和窄屏排版。并发写入、重放旧记录、拒绝未授权访问和跨站请求已验证。
- 回退时通过 PR 撤回本次应用变更，按 `updateNew.md` 执行安全更新。保留服务器上的 MAP 状态，回退期间旧页面新增的记录在重新上线后由原设备合并。发布提交与生产验收另行补记。

## 2026-12-04 MAP 突击生产发布验收

- [功能 PR #82](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/82) 的测试提交为 `5f0ed9b5e799abc90682ae6e0dec39da1fffc98f`，GitHub 合并结果为 `71e966281b18656369f6e666af8d7c1383bc2f3b`。本地与生产服务器均核对发布分支、第二父提交和合并结果的文件树。此前已合并的独立 F1 静态目录与发布记录一并同步到工作树，本次未变更其线上路由。
- 短暂停止学习中心服务以固定发布前数据，按 `update_safe.sh` 完成全量快照、清单校验、既有幂等迁移和应用导入。依赖文件一致，复用现有环境。重新启动 `learningcenter.service` 后内外网健康检查通过，服务器 HEAD 为上述合并提交。
- 发布前快照为 `/www/wwwroot/learningcenter/backups/releases/20261204-212122-3002709`，复核 141 项文件哈希、环境文件及活动与归档词库文件。SQLite 的完整性及外键检查通过，37 张表的结构保持一致。4,852 条词条的内容、归属、标准化文本和顺序逐项相同；既有初始化流程重建了 58 条词条的内部编号或时间戳。服务恢复后发生新的 Todo 完成操作，其历史与新备份保留，滚动备份继续保持 50 份，发布前版本仍可从快照取得。
- [公网练习入口](https://jingsen.cc/learningcenter/english/map-sprint) 的题库 SHA-256 为 `0aff065c3084f4c5f5f22635631cb1c2162894e5cf696130b9a1fa022bbef13b`，与本地和服务器内网响应一致。独立 Chrome 会话从 English 首页进入，实际完成 275 道题、44 个考点，再次验证错题复练、刷新续练、多选限制、填空、原图查看、加载重试、键盘与手机触控。320、390、768、1440 像素宽度检查通过。测试成绩仅写入验收浏览器。
- 后续需要回退时，对功能提交建立撤回 PR，经 GitHub 合并后按相同的备份、发布及健康检查流程执行。此功能无需数据库迁移或回滚。

## 2026-12-04 English 新增「MAP 突击」考点练习

- 为逐个攻克薄弱考点，在 English 首页加入「MAP 突击」。四份课程讲义中的 189 个题目条目、两套各 43 题的练习卷按主要考点编排，共 6 类、44 个考点、275 个条目。讲义中重复出现的练习保留各自的原题号，卷二重复拍摄的第 14 页只录入一次。
- 每个考点提供中文说明、英文原题全文和逐题解析，可浏览全部原题、单题作答、核对讲义原图。单选、多选、文本填空和多部分题按各部分一起判分。错题排到队尾，每题至少答对一次即完成考点。
- 页面沿用现有 English 主题。进度按稳定题目标识保存在当前浏览器，刷新可以续练；换设备、换浏览器或清理站点数据会影响本机显示。题库随代码发布，无数据库迁移、模型调用或生产配置变更。
- 校验四份讲义的题号、来源图片、两套卷逐卷 1–43、各题选项及答案范围。228 项 Python 和 17 项 JavaScript 测试通过。Chrome 实际从 English 入口逐题提交全部 275 题，44 个考点全部完成，并复核刷新、错题重练、多选限制、手机触控和键盘操作。320、390、768、1440 像素下检查页面宽度和选项点击区域。
- 回退时通过 PR 撤回本次入口、路由和静态题库，GitHub 合并后按 `updateNew.md` 安全发布。既有学习数据无需回退，发布凭据与公网验收另行补记。

## 2026-12-03 RB22 拆解台生产发布验收

- [发布 PR #80](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/80) 的测试提交为 `6eedf0b02cdaee6ca7d91b69b30ad2716cebc0b9`，GitHub 合并提交为 `000565b1f86a9244c9b6ca68921019cee1292557`。服务器核对发布分支和合并父提交，从该合并结果提取静态资源，逐文件核验 Git blob，并通过独立的 `jingsen-f1/current` 软链接上线。
- [公网入口](https://jingsen.cc/f1) 以 HTTP 308 保留查询参数并进入 `/f1/`。Nginx 完整配置检查通过并平滑重载。公网取得的 12 个文件与发布内容逐一相同，缺失资源返回 404，内网和公网应用健康检查均为 200。首页上线前后 SHA-256 同为 `1ff9e1cda8766b34f66527aa8db313499156a45de82520f4906f7c537a2b41c7`。
- 公网 Chrome 在 1440 和 390 像素宽度均载入 104 个组件，验证整车展开、复原、按名称搜索左前轮胎、单件拆下、独立查看、装回，以及视角和缩放控制。两种宽度的渲染过程中均无脚本错误、资源请求失败或第三方资源请求。
- 独立静态发布没有操作学习中心工作树、服务进程或持久数据，无数据库迁移。首次上线的回退方式为移出该站点的 `jingsen-f1.conf`、执行 Nginx 配置检查并平滑重载。版本目录按提交保留，后续可原子切换至已验收的旧版本。

## 2026-12-03 RB22 拆解台独立公网路径

- 将 RB22 拆解台独立挂载至 `https://jingsen.cc/f1`。入口保留查询参数并跳转到 `/f1/`，相对路径加载模型、渲染库、样式和署名文件；首页没有新增链接。
- `deploy/nginx/jingsen-f1.conf` 仅匹配该路径。生产静态目录从 GitHub 已合并的发布提交提取，用 `/www/wwwroot/jingsen-f1/current` 选择版本。相同文件名在后续访问时重新验证缓存。
- 本次交付独立静态资源，学习中心应用、数据库、配置和持久数据无需迁移。后续回退可将静态软链接切回上一版本；首次上线的撤回方式为停用本条 Nginx 路由，测试配置后平滑重载。
- 已用生产版本 Nginx 对独立路由配置执行语法检查，逐项检查页面的本地资源在子路径下可达，首页文件与发布基线逐字节相同。本地模型已逐项验证 104 个独立组件。实际发布提交和公网验收结果随部署记录补记。

## 2026-12-03 红牛 RB22 本地三维拆解台

- 为逐件观察赛车结构，新增本地入口 `static/f1-workshop/index.html`。页面展示蓝色 3 号 RB22，支持旋转、缩放、点选、搜索、独立拆装、单件查看和连续整车展开。
- 采用 [Dave Love SketchFab 的 RB22 模型](https://sketchfab.com/3d-models/2026-redbull-rb22-0a3d24a58e0549d591a5a48c22eec383)，按原始几何和涂装表面整理为五个系统、104 个独立组件，共 280,939 个三角面。保留车轮侧壁字样、轮面结构、碳纤维材质与方向盘细节。完整归属和改动记录随页面保存在 `MODEL-CREDITS.txt`。
- 模型、材质、棚拍环境光和 Three.js 随静态页面保存，拆装在浏览器内存中完成。逐件验证 104 个组件可独立移出并回到原坐标，其他组件保持在原位。在 Chrome 验证鼠标点选、视角、缩放复位、整车滑杆、系统筛选和搜索。三种布局均通过 320、390、768、1024、1440 像素宽度检查，断网后直接打开本地 HTML 也可展开整车。
- 本次仅供本机使用，无数据库迁移或服务端配置变更。公开模型涵盖车身与可见组件，展示分界及运动路径用于观察；DM01 发动机内部没有对应的车队 CAD 数据。若需回退，移除该静态目录并关闭本机预览即可。

## 2026-12-02 Baseball 父子双栏与 Jingsen 的 U11/12 赛季统计（待发布）

- 为方便家人从同一入口查看爸爸的作品和 Jingsen 的表现，`/baseball` 沿用主站的字体、米白底和橙红色，桌面并列两栏，手机首屏可以进入两个专区。爸爸专区按 [BaseballMaster 官网](https://baseballmaster.cc/) 更新了比赛记录、视频训练和俱乐部约课工具。
- 从家庭提供的工作簿整理 13 条打击、12 条投球和 12 条守备记录。2024 仅有全年打击汇总，2025、2026 的赛事可分别查看。选择年份查看年度通算和赛事明细，选择全部年份查看历年通算及各赛季行。捕手专表未导入。静态计数保存在 `static/baseball/season-records.json`，每次从基础计数重算比例、从出局数累加投球局数，并以九局折算 ERA。
- 打击率、长打率、上垒率及 OPS 采用计数重算。上垒率分母只计可由比赛记录核对的高飞牺牲打，口径在指标说明中展示。2026 上海 PONY 秋季 U12 的 2 安打、4 打数、4 保送对应 SLG .500、OBP .750、OPS 1.250。2026 年通算 OBP .560、OPS 1.086，历年通算 OBP .523、OPS 1.006。另从打席与原表上垒率核对了两条缺失的触身球计数。无法反推的盗垒记录仍以「—」显示。
- 逐项对照附件的计数、日期及缺项，核实 2026 年 AVG .434（33/76）、IP 42.1、ERA 4.89 和 FPCT .959。226 项 Python 测试、22 项 JavaScript 测试通过。使用 Chrome 在 320、390、768、1024、1440 像素验证首页入口、父子导航、60 组年份和分项切换、固定赛事列、键盘操作和数据加载重试。
- 审查见 [PR #78](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/78)，测试提交与随附验证记录见 PR 说明。
- 无数据库、Schema、线上配置或上传流程变更。回退时通过 PR 撤回本次页面、静态资产及路由白名单调整，经 GitHub 合并后按 `updateNew.md` 发布。

## 2026-11-25 学习对话的联网检索保留逐项查证要求

- [PR #75](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/75) 切换搜索模型后的公网验收中，NASA 图片标题和原文来源正确，回答报告署名未核实。隔离复现发现，查询生成指令只要求保留主题和日期，可能丢失用户实际要查的字段。
- DeepSeek 现在将指定来源、范围和待核实的各项信息组成公开检索问题。Gemini 优先核对原始页面上的对应条目，按需补查缺少的字段。继续沿用现有的模型、家庭数据与历史来源。
- 使用真实网关和手机尺寸 Chrome 复测，确认传给 Gemini 的公开查询明确包含标题和摄影者。最后返回的英文标题及 David Cruz 与原文一致。月球题来源、正文首字分别为 7.7、9.1 秒，天文图题为 7.0、8.9 秒。226 项 Python 测试通过。网关、搜索索引和模型输出仍有波动。无需迁移，回退可单独通过 PR 撤回本次指令调整。

## 2026-11-25 学习对话使用 Gemini Flash Lite 联网检索

- 为缩短从发送问题到看到正文的等待，在现有 V-API 上改用 `gemini-3.5-flash-lite-search` 的原生流式 Google 搜索。现用 `deepseek-v4.1-flash` 继续判断何时检索并撰写回复。检索请求只包含模型提取的公开检索词。
- 收到真实搜索记录和网页来源后先显示可点击链接。完成检索后将资料和来源名称交给回答模型，Google 跳转链接直接随回复保存。缺少检索记录、来源或完整资料时可重试。旧对话、项目和历史引用沿用 SQLite v12，无需迁移。
- 真实 V-API、390px Chrome、隔离数据库下，月球题在发送后 6.0 秒出现来源，7.3 秒开始显示正文。NASA 天文图标题与摄影者题耗时分别为 4.8 秒和 6.4 秒。初测曾返回错误署名，收紧了资料核对和专名转述要求，复测与原文 David Cruz 一致。两题均实际打开 NASA 原文，刷新后的来源保持一致。
- 226 项 Python 和 17 项 JavaScript 测试通过。覆盖 Gemini 分段和整包返回、出处排序、过滤不安全链接、隐藏思考、未联网、检索截断及停止原因。准确性与响应时间受上游影响。若需回退，通过 PR 撤回本次改动并按 `updateNew.md` 部署，保留现有家庭数据。

## 2026-11-25 学习对话连续出字，联网先显示来源

- 普通回复收到首段就显示，后续文字的刷新间隔从 100 毫秒缩短到 32 毫秒。用同一段约两秒的真实回复按原速回放两轮，Chrome 的可见更新从每轮 15 次增加到 33、34 次，两次更新间隔的中位数从 134 毫秒降到 50 毫秒。
- Qwen 的检索工具返回来源后，页面立即展示最多五个可打开的链接。资料整理完毕后，当前对话模型继续撰写回答，最终来源随回答保存。检索中断可以重试，临时来源不写入聊天记录。
- 使用真实 V-API 和 390 像素宽的 Chrome 验证。月球问题在发送后 8.7 秒显示来源，15.1 秒开始显示回答，16.3 秒保存完成，刷新后五个来源仍可打开。另一次普通回复 2.2 秒首字、5.5 秒完成。模型和网络耗时会随请求变化。
- 221 项 Python 和 17 项 JavaScript 测试通过，覆盖流式来源、检索失败与中断、网关整包返回、刷新回看。沿用现有模型和 SQLite v12，无需数据迁移。若需回退，通过 PR 撤回本次代码并按 `updateNew.md` 发布，保留家庭对话。

## 2026-11-24 家庭可为对话伙伴起名，缩短联网资料整理（发布前验证）

- 家庭解锁后可在页顶「给我起名」，以后点击名字可修改。各项目、设备和已保存对话共同使用这个称呼。名字参与每轮自我介绍，既有问答正文保留原文。沿用 SQLite 的 `app_state` 保存一项家庭设置，无需迁移。
- 普通回复收到首段文字后立即显示，后续继续分批排版。联网仍由 `qwen3.5-flash-search` 提供资料，要求简单问题只提取关键事实和链接，复杂提问逐项核实；面向孩子的最终回复仍由当前对话模型完成。
- 隔离测试库、Chrome、生产网络和真实 V-API 下，同一道 NASA 问题两轮首段从 18.3、22.3 秒变为 20.0、13.7 秒，均保存了 5 个来源。此为小样本，网关耗时会波动。验证跨设备改名、真实模型在同一对话跟随新名字及 320 像素布局。217 项 Python 和 17 项 JavaScript 测试通过。回退可经 PR 撤回本次代码，保留家庭名字和聊天数据。

## 2026-11-24 学习对话可自行决定何时联网，也可按次指定（待发布）

- 普通问答继续使用后台选定模型。需要当下信息或用户要求查证时，对话模型提取公开检索词，通过现有 V-API 的 Responses 接口调用指定模型 `qwen3.5-flash-search`。查询中显示进度，回复附上网关返回的检索来源并自动保存。缺少已完成的检索记录或可用来源时提示重试。
- 输入框提供「自动」「关闭」「本次必查」，前两种随对话保存。SQLite v12 为对话增加一个带默认值的字段。旧对话继续可读。该变更并入 [PR #68](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/68)，回退可通过 PR 撤回功能并保留对话数据。
- 使用现有 V-API 和 Chrome 实测月球问题的检索、流式综合回答、来源刷新回看和单次联网后恢复关闭。修正长标题在手机上的横向溢出。216 项 Python 和 17 项 JavaScript 测试通过；重复升级 v10 测试库保留既有数据，完整性与外键检查通过。此条为发布前验证，线上结果另记。

## 2026-11-24 学习对话支持 Markdown 讲义和数学公式（待发布）

- 为便于孩子阅读模型给出的解题过程，助手回复可逐段展示 Markdown 标题、列表、表格、代码和 LaTeX 行内或独立公式。较宽的公式、代码和表格可以在手机上单独横滑。「复制原文」保留 Markdown 与 LaTeX。
- 页面随站点提供 markdown-it 15.0.3 和 KaTeX 0.19.1，公式使用浏览器的 MathML 排版。聊天历史继续保存原文，打开旧对话时使用相同的显示方式，无需迁移。回退时在 [PR #68](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/68) 撤回这次排版改动，保留对话记录。
- 本地 Chrome 通过现用 V-API 实际生成一份等值分数讲义。流式期间观察到标题、分式和表格；刷新后核对 12 个分式、两步推导、三列表格，并比对剪贴板与数据库原文。320 至 1366 像素布局通过检查，320 像素下的超宽公式、表格和代码可分别横滑。213 项 Python、17 项 JavaScript 测试通过。本轮仅更新 PR，公网验收待发布后进行。

## 2026-11-24 学习对话采用模型默认回复长度（待发布）

- 按家庭使用反馈，移除初版草案的 2,048 token 输出限制。所有学习对话统一沿用 V-API 和所选模型的默认回复长度。
- 用现有流式接口测试检查实际发给网关的请求体，覆盖正常结束和中断两条路径，213 项 Python 测试通过。本次调整无需数据库迁移。若需回退，可在 [PR #68](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/68) 的工作分支撤回本次调整。

## 2026-11-24 家庭学习对话第一版（待发布）

- Learning 首页新增「学习对话」。同一个家庭空间可跨设备继续文字问答、自动保存历史、重命名和归类对话。项目指令随每次请求发送，项目内各段对话分别保留上下文。
- 接入现有 V-API 和后台选定的模型。问题在调用前落库，逐段显示回复；中断时保留已收到的文字，支持重试最近的提问。同一对话的并发请求和重复提交受事务约束。模型上下文按最近完整问答取至 32,000 字符。
- 家庭口令由服务端 `FAMILY_CHAT_PASSWORD` 配置，留空时锁定。SQLite v11 新增项目、对话、问答、会话摘要和登录失败计数五张表。v10 测试库重复升级后原表内容相同，完整性和外键检查均通过。回退时通过 PR 撤回本次代码，保留数据库和家庭聊天记录。
- 公网健康接口报告 `deepseek-v4.1-flash`。现有 V-API 的合成测试中，文字请求 2.67 秒收到第一个文本片段、3.04 秒完成，共 31 段；图片请求正确读出红、蓝顺序。[DeepSeek 官方模型说明](https://api-docs.deepseek.com/api/list-models/)列出文字和图片输入、文字输出，原厂上下文 1,048,576 token、单次最高输出 393,216 token。网页第一版提供文字输入输出。
- 213 项 Python、13 项 JavaScript 测试通过。本地 Chrome 使用线上同版 OpenAI SDK 1.10.0 和真实网关完成两轮问答，看到 56 次不同的回答显示状态。另验入口、项目指令、移动归类、刷新、另一设备解锁及 320 至 1440 像素视口。生产反向代理对新页面的流式表现需在获准发布后验收。
- [PR #68](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/68) 的功能测试提交为 `b1144cdf6393f038d5c0414fb8f17fbc40b791cb`。

## 2026-11-20 G6（1）班本学期课表更新

- 根据家长核对后的课程表，Todo 管理页更新了 2026 学年第一学期的九节作息和周一至周五的课程，节次按 1 至 9 连排。周五第 1 节为 EC，周一第 3 节同格显示 ENG 和 GEO。数学、语文分别使用 MATH 和 CHN。
- 在本地 Chrome 中逐格比对确认版 PDF，核验了 1440px 周视图的 9 个时段和 45 个课程格，以及 390px 下五个工作日的切换结果。
- 本次仅修改静态课表，无数据迁移。下次调课仍需更新页面；回退时通过 PR 撤回课表改动并按 `updateNew.md` 重新部署。
- 变更见 [PR #66](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/66)，测试提交为 `40327ffda4b17d9992a6ab9791f11b0ccae77cd3`。

## 2026-11-18 Todo 管理页完成状态反馈提速

- 点击「标为完成」或「取消完成」立即显示「正在保存」。保存期间拦截同一任务的重复提交，成功后使用服务端返回的任务更新该行，失败后恢复操作。积分和备份在查看对应页面时刷新。
- 列表查询在同一请求内复用科目和重复规则。365 条每日任务的科目读取从 365 次降至 1 次，模板读取从 366 次降至 1 次。
- 本地 Edge 157 使用同一份 365 条任务的 SQLite 副本，预热后新旧版交替测试 5 轮。点击到显示完成的中位耗时从 546 ms 降至 45 ms，点击所需 API 请求从 8 个降至 1 个。服务层列表读取中位耗时从 495.4 ms 降至 37.8 ms。
- 206 项 Python 和 13 项 JavaScript 测试通过。Edge 验证了完成、撤销、失败恢复、重试、状态筛选和关联视图更新。沿用原有任务备份和存储格式，无需迁移；回退时撤回本次代码并按现有流程部署。
- 变更见 [PR #64](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/64)，测试提交为 `10c8944d8eb739dafd5c8ee2836ae6797bbcf32d`。

## 2026-11-13：Todo 科目分类可选配色

- 科目管理新增 13 种预设颜色和自定义颜色。新增时优先推荐使用较少的颜色，已有科目可点「改颜色」，保存后管理端和学生端任务标签同步显示。
- 已使用默认灰色的地理和棒球练习分别显示湖青、莓紫，其余默认灰色的自定义科目按科目 ID 稳定分配颜色。保留「其他」的灰色和已设置的其他颜色。新增与编辑任务在表单中直接显示彩色科目选项。
- 自动配色在读取时生效，无数据库迁移和批量数据写入。手动改色沿用现有科目更新接口。回退时通过发布 PR 撤回本次代码并按 `updateNew.md` 重新部署，保留任务及手动保存的科目配色。
- 205 项 Python 和 13 项 JavaScript 测试通过。Chrome 在 320、390 和 1440px 验证新增科目、推荐色、重复名称提示、预设和自定义颜色、旧科目改色、刷新持久化与学生标签同步。使用本地临时数据库验证。
- 变更见 [PR #62](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/62)，测试提交为 `19e98eb111776c6bbbb423887d8d7b60088cfea9`。合并后按发布流程上线。

## 2026-11-13：Word Matching 备选词与作答区并排显示

- 接续 [PR #58](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/58)，启用 Show Word Bank 的练习把备选词放在左侧并放大字号，右侧题目过长时可在作答区内滚动。备选词没有独立滚动条；窄屏的词库超出视口时可滚动页面，右侧作答区会随页面保持可用。
- 答案与词库中的词匹配时即时加删除线。修改或清空答案会重新判断是否仍有其他题使用该词。标记依据已输入文字，最终分数沿用现有批改规则。
- 204 项 Python 和 13 项 JavaScript 测试通过。Microsoft Edge 在 1440、834、768、390 和 320px 验证 50 词长列表、独立滚动、标记增删、重复输入、批改、重练和关闭词库的状态。
- 本次仅修改学生端页面，无数据迁移。回退时通过发布 PR 撤回该页面改动并按 `updateNew.md` 重新部署。
- 变更见 [PR #60](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/60)，测试提交为 `48a5c2f30d236bd5ae50e29ced9720fed597faa6`。

## 2026-11-13：Word Matching 词库可显示备选单词

- 后台编辑词库时可勾选「Show Word Bank」，让学生在答题时参考本轮单词。单词按字母顺序显示在题目上方，学生仍按释义手动填写。设置按词库保存，默认关闭，修改后从下一轮练习生效。
- SQLite Schema v10 为 `word_matching_banks` 增加默认关闭的字段，保留已有词库和练习快照。关闭时开题接口不返回备选词。上线前按 `updateNew.md` 备份和验证，回退时通过发布 PR 撤回应用代码并重新部署，保留数据库及新增列。
- 204 项 Python 测试通过，覆盖旧库迁移、每组词库独立设置、保存和关闭、已开题练习的批改。后台及学生页脚本通过开关交互检查，6 项现有 JavaScript 测试通过。本地浏览器运行受环境限制，页面布局及线上运行待发布时确认。

- 变更见 [PR #58](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/58)，测试提交为 `2c9c80bdb568e496dd669398e96173eb6aeee22b`。部署及页面实机验收待完成，当前执行环境的 SSH 连接受到权限限制。

## 2026-11-12：Todo 管理新增本学期课表

- Admin 的 Todo 管理新增「本学期课表」，集中查看 2026 学年第一学期的 39 节课程和 9 个节次。桌面和平板宽屏并排展示星期一至星期五，窄屏可按星期切换。沿用后台主题，科目使用 21px 字号，上午与下午以分隔线区分。
- 按照片上的英文科目代码录入，`E` 统一为 `ENG`，`M` 统一为 `MATH`。上课时间按手写标注转录。课表随页面发布，换学期时需更新页面内容。
- 无需 API 或数据库迁移。回退时通过发布 PR 撤回课表页面改动，按 `updateNew.md` 重新部署，保留服务器数据和配置。
- 202 项 Python 测试和 13 项 JavaScript 测试通过。Chrome 在 1440、834、768、390、320px 下验证了登录、课表数据、键盘切换、宽窄屏布局和原有 Todo 栏目切换。
- 变更见 [PR #54](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/54)，测试提交为 `3d24c1644cc2fa63ee6bfb5264c7eeeaecdc20ba`。

## 2026-11-12 TODO 记忆曲线与任务管理默认当天已上线

- [PR #52](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/52) 经 GitHub 合并并发布。生产提交为 `93c36f1d60fff84c7aec19bf413606525bffc5a8`，与评审分支末端的文件一致。测试提交为 `c8a544ff0d0495b53704efb8e9511bd04c40d630`，202 项 Python 和 13 项 JavaScript 测试通过。
- 依照 `updateNew.md` 暂停生产写入并运行 `update_safe.sh`。数据和配置快照保存在 `backups/releases/20261112-112922-3605152`，旧版代码快照保存在 `backups/releases/todo-memory-curve-code-20261112-112920-3605073`。SQLite Schema 仍为 9。两份数据库通过完整性、外键与业务数据比对，原有 1,924 项 TODO、32 条重复模板和 31 条积分流水保留。140 个非数据库文件及环境配置与快照一致。
- 发布后的附加核对脚本将积分表名写错，延迟了服务重启。更正为 `points_ledger` 后，使用同一快照重新核对并启动服务。服务于 11:29:22 停止，工作进程于 11:29:38 就绪。内网健康检查和公网入口均通过。
- 公网 Chrome 在 1440px 和 390px 验证了「记忆曲线」选项、日期切换和清除、重新打开「任务管理」时回到当天，以及孩子端 TODO。用生产代码和 SQLite 快照副本验证了 11 月 12、13、15、18、26 日及 12 月 11 日的排期、独立完成和取消完成、修改后续任务时保留排期。验收写入都在副本完成。
- 发布前提交为 `ae4cf027a013ea29d99146e59fbb68b9e42f6362`。如需回退，通过发布 PR 撤回本次应用代码并按现有流程重新部署，保留 SQLite 与服务器配置。回退期间应避免在旧后台编辑记忆曲线规则。
- 生产发布记录来源见 [PR #53](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/53)。

## 2026-11-12 TODO 新增记忆曲线，任务管理默认显示今天

- 为安排间隔复习，后台任务新增「记忆曲线」。以计划日期为第 1 天，在第 1、2、4、7、15、30 天各安排一次，第 30 天后停止。每次任务可单独完成。在日期和规则相同的情况下修改本次及以后任务的内容时，保留原日期与完成记录。
- 每次进入「任务管理」时，计划日期自动选中系统当天。可切换到其他日期，或清除日期筛选查看全部日期。
- 沿用 TODO 的 SQLite 重复模板及任务实例，无需迁移或修改 Schema。记忆曲线一次生成六项任务。回退时通过发布 PR 撤回应用代码并按 `updateNew.md` 重新部署，保留数据库。旧后台无法识别记忆曲线标签，回退期间应避免编辑这些重复规则。
- 202 项 Python 测试、13 项 JavaScript 测试通过。Chrome 在 1440px 和 390px 验证了选项、六个实际日期、日期切换与清除、重新进入任务管理时回到当天，以及修改后续任务时保留日期。
- 变更见 [PR #52](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/52)，测试提交为 `c8a544ff0d0495b53704efb8e9511bd04c40d630`。

## 2026-11-11：撤回 Word Matching 连续题序去重

- 通过 [PR #51](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/51) 撤回 [PR #50](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/50)。每次开题使用原有随机洗牌，连续两轮有可能碰巧同序。
- 生产从未部署 PR #50。已核对运行提交 `ae4cf02` 中的开题代码调用 `random.shuffle`，本次只恢复发布分支代码，无需部署或迁移。撤回后的应用代码与该生产提交一致，测试提交为 `6ffa17b241f97d42d741ba25b4f1ce1c7238116f`，9 项 Word Matching 测试通过。
- 若日后需要恢复连续题序去重，可另开 PR 重新应用该功能。

## 2026-11-11：上线首字母完形填空逐字输入

- 约 12:41（北京时间）合并并部署 [PR #48](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/48)。生产提交和发布分支均为 `ae4cf027a013ea29d99146e59fbb68b9e42f6362`，测试提交为 `e823cba522603d3af302aaf31483a56bf447a36d`。公网健康检查通过，英语页面与部署提交中的文件一致。
- 按 `update_safe.sh` 备份、部署并重启。无新增数据迁移。140 个数据文件及两份 SQLite 通过发布前后比对和完整性校验，`.env` 与备份一致。数据快照为 `20261111-124058-3275419`，旧代码快照为 `cloze-letter-slots-code-20261111-124057-3275352`。
- 用 Chrome 的 iPad Mini 模拟尺寸从公网共用词库生成一套 5 空题，耗时约 4 秒。五空显示 5、5、11、6、6 条横线，与缺失字母数一致。浏览器验证逐字落在横线上、空线保留、退格恢复空线、超出横线数量的输入被拦截。用线上同一套题和已部署代码在隔离副本提交，故意拼错一空得 4/5。服务端拒绝超长答案，重复提交只记一份报告。
- 回退时通过发布 PR 撤回 #48，再按现有备份流程重新部署。
- 生产发布记录来源见 [PR #49](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/49)。

## 2026-11-11：首字母完形填空在横线上逐字输入

- 每条横线对应一个缺失字母。已输入的字母显示在各自横线上，剩余空线保持可见，退格后恢复空线。输入和粘贴都受横线数限制，全部填齐后可以提交。服务端根据原词核对答案长度和字母。
- 199 项 Python 测试通过。用五空测试题在 Chrome 桌面、iPad Mini 模拟尺寸和窄屏手机检查了部分填答、超长键入和粘贴、退格、39 条横线的长词及成绩显示。接口测试确认填满但拼错的答案仍判错。
- 变更见 [PR #48](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/48)，测试提交为 `e823cba522603d3af302aaf31483a56bf447a36d`。无需数据迁移。可通过发布 PR 撤回本次代码并按常规备份流程重新部署。

## 2026-11-11：家庭日程的时间范围、重复和标签记忆已上线

- [PR #46](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/46) 经 GitHub 合并并发布到 jingsen.cc。生产提交为 `fa08cebe0be2235be2901222e8ab6296b9d95791`，文件与评审分支末端 `600aaa6f1cc0b879ef6a474e4bd13187b4770c2a` 一致。测试提交 `533a5803d4ecb523df1857f188e5f22eb7696a43` 通过 199 项 Python 测试。
- 按 updateNew.md 暂停写入并运行 update_safe.sh。服务器数据和配置快照为 `backups/releases/20261111-122745-3271986`，代码快照为 `backups/releases/family-schedule-recurrence-code-20261111-122744-3271918`。Schema 9 保留原有 6 条日程和分享权限，收录 2 个已有标签。140 个非数据库文件及环境配置逐字节一致，两份 SQLite 通过完整性和外键校验。4,816 条词条按内容、归属和顺序核对，其余原业务字段逐行核对。
- 内外网健康检查通过，公网家庭日程 HTML 与发布文件一致。Chrome 公网验证了 Admin 起止时间、重复选项和默认标签，以及孩子从 TODO 打开查看页。用生产运行环境和发布前 SQLite 副本验证时间校验、跨周重复、截止、整组编辑删除、孩子只读权限和删除日程后保留标签。验收写入均在副本进行。
- 若需回退，通过发布 PR 撤回 PR #46 的应用改动并按现有流程重新部署，保留 SQLite 和服务器配置。旧版只按起始日期展示重复日程，回退期间暂停在旧版编辑这些日程。发布前生产提交为 `f2e0b102777334a09285e2d3243d26d0cb816e49`。
- 生产发布记录来源见 [PR #47](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/47)。

## 2026-11-11：家庭日程支持起止时间、重复和常用标签

- 家长可设置同一天的开始和结束时间，并选择不重复、每天、每周指定星期或每月。每月可选日期或最后一天，重复可设置截止日期。孩子端显示时间范围和当周实际安排。编辑和删除重复日程时以整组为单位。
- 新建标签会保留在家长端下拉框里，新建日程默认选用最近保存的标签。Schema 9 为现有日程补充空的结束时间和单次规则，并收录已有日程中的标签。Todo ZIP 保存标签和重复规则，同时兼容旧版备份。
- 测试提交为 `533a5803d4ecb523df1857f188e5f22eb7696a43`。199 项 Python 测试通过，涵盖旧库迁移、两版 ZIP 恢复、重复日期、截止和标签保留。Chrome 验证了家长端时间校验和整组编辑删除、跨浏览器标签记忆、以及手机和 iPad 尺寸的孩子端时间范围。
- 发布见 [PR #46](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/46)。回退时通过发布 PR 撤回应用代码，保留 Schema 9 和服务器数据。旧版应用按起始日期显示重复日程，因此回退期间应暂停编辑这些日程，重新启用新版后可继续使用已保存的规则。

## 2026-11-11：家庭日程已部署到 jingsen.cc

- [PR #44](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/44) 经 GitHub 合并后发布到香港生产。生产提交为 `f2e0b102777334a09285e2d3243d26d0cb816e49`，文件与评审分支末端 `4013fc379fb0ec3afe1bf3700ad89daa99dd0ee0` 一致，布局测试提交为 `55bfa87771c03e4a12c9f3c4a6655eb89148d1d6`。
- 按 updateNew.md 暂停写入并运行 update_safe.sh。数据和服务器配置快照为 `backups/releases/20261111-120239-3265641`，发布前代码快照为 `backups/releases/family-schedule-code-20261111-120237-3265564`。Schema 8 添加空的家庭日程表，旧 JSON/TXT 迁移返回 `migrated=false`。140 个原有非数据库文件及服务器配置逐字节一致，两个 SQLite 数据库的完整性和外键校验通过。
- 服务恢复前首次逐行校验因既有启动同步重建词条内部行 ID 和时间戳而暂停。复核了全部 4,816 条词条的内容、所属词库、规范化文本和顺序，均一致。原有 251 条练习报告、1,856 项 Todo 任务及其余原业务记录通过逐行核对。通过校验后启动服务，内网和公网健康检查通过。
- Chrome 公网实测从 Admin → Learning Todo → 家庭日程新增、编辑及删除临时日程。独立浏览器打开分享链接后，从 TODO 进入七列只读周历并看到更新。删除测试日程及对应临时分享后，复核日程表为空且分享已关闭。iPad 检查使用 834×1194 浏览器视口，实机 Safari 尚待验收。
- 回退通过发布 PR 撤回 PR #44 的应用改动并按既有流程重新部署，保留 SQLite 和服务器配置。发布前生产提交为 `b8667d97681c3de8aa5a637e42be2f31ae4b6411`。
- 生产发布记录来源见 [PR #45](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/45)。

## 2026-11-11：家庭日程在宽屏按周横排

- 家庭日程在 iPad 和 PC 上按周一至周日横排，七天等宽，今天高亮。宽屏使用 Learning Center 的共用前台主题，沿用纸色背景、黑色细线、钴蓝和黄绿色。每项安排显示时间、彩色标签、名称和地点，空日期也有单独一列。手机沿用纵向列表，后台继续使用原有管理布局。
- 测试提交为 `55bfa87771c03e4a12c9f3c4a6655eb89148d1d6`。197 项 Python 测试通过。Chrome 验证 iPad 横竖屏尺寸、1440px 桌面、768px 边界、长文字换行、跨月切周和空周。390px 竖屏与 844×390 横屏的手机列表内容和位置与改动前一致，后台编辑和撤销授权通过。iPad 实机 Safari 留待发布验收。
- 变更并入 [PR #44](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/44)。本次布局调整无需数据迁移。若需回退横排布局，可通过发布 PR 撤回横排布局及其主题提交，保留已有日程数据。

## 2026-11-11：在 Learning Todo 增加家庭日程

- 孩子想提前知道家里的安排。Admin 的 Todo 管理新增「家庭日程」，家长可录入、编辑和删除日程，填写日期、开始时间和地点，或标为全天。孩子可从 TODO 按周只读查看。家庭、学校、运动、出行和其他使用预设颜色，输入自定义标签后同名标签自动使用同色。
- 家长在后台生成查看链接，孩子在自己的浏览器打开后可直接从 TODO 查看。访问凭证保留 30 天，之后可重新打开有效链接。撤销或重新生成链接会使旧链接和已授权浏览器失效。日程由后台独立维护。
- SQLite Schema 8 自动添加空的日程表，无需回填历史记录或新增环境变量。Todo ZIP 备份包含日程，恢复旧版 ZIP 时保留现有日程和分享设置。整库快照含分享摘要，恢复整库后可在后台重新生成链接。
- 测试提交为 `a2405c97631a38a703c83fe1b52c0613f20ec6e7`，197 项 Python 和 13 项 JavaScript 测试通过。Chrome 在桌面及 320、390、834px 验证 Admin 录入、编辑、删除，孩子端标签和周切换，以及同一标签页打开分享链接、刷新后保留权限和撤销后拒绝访问。
- 发布见 [PR #44](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/44)，目标为 `deploy/tencent-learningcenter-path`。合并后按 updateNew.md 备份、部署并验证生产 Admin 与孩子端路径。需要回退时通过发布 PR 回退应用代码并保留 SQLite 和服务器配置，以便保留已录入的日程。

## 2026-11-11：上线首字母完形填空的字母数提示

- 约 11:00（北京时间）合并并部署 [PR #42](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/42)。生产提交和发布分支均为 `b8667d97681c3de8aa5a637e42be2f31ae4b6411`，测试提交为 `91d93a126ced6fce5dc707aa3d09cc7a849155aa`。公网健康检查通过，英语页面与部署提交中的文件一致。
- 按 `update_safe.sh` 备份、部署并重启。无新增数据迁移。140 个数据文件及两份 SQLite 通过发布前后比对和完整性校验，`.env` 与备份一致。数据快照为 `20261111-110005-3250318`，旧代码快照为 `cloze-length-code-20261111-110003-3250251`。
- 在 Chrome 的 iPad Mini 模拟尺寸从公网词库 `EE-The Prince and the Pauper` 生成一套 5 空题，耗时约 4 秒。五个答案共 8、8、8、7、7 个字母，页面依次显示 7、7、7、6、6 条下划线。用同一题和线上代码在隔离副本接收浏览器提交，故意答错一空，页面显示 4/5，重复提交只记一份报告。
- 回退时通过发布 PR 撤回 #42，再按现有备份流程重新部署。
- 生产发布记录来源见 [PR #43](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/43)。

## 2026-11-11：首字母完形填空显示字母数

- 每空显示首字母和每个缺失字母对应的下划线，例如六个字母的词显示为 `a_ _ _ _ _`。输入时隐藏下划线，清空后恢复。长提示在窄屏换行，读屏标签会读出总字母数。
- 接口从练习保存的词库原词计算字母数，已有练习也可显示提示。提交前仍隐藏完整答案。195 项 Python 测试通过，Chrome 在桌面、窄屏手机和 iPad Mini 模拟尺寸验证了显示、输入和提交。
- 变更见 [PR #42](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/42)，测试提交为 `91d93a126ced6fce5dc707aa3d09cc7a849155aa`。无需数据迁移。若需回退，通过发布 PR 撤回此次变更，并按常规备份流程重新部署。

## 2026-11-10：上线无推理的 DeepSeek V4.1 Flash

- 约 21:34（北京时间）将 [PR #40](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/40) 合并到发布分支并部署。生产与发布分支均为 `f9d7f0cddeac79ecaecd6b0a6234027a766af2ad`，测试提交为 `2ae687272e924427961fc86af64a2786a0ef12fc`。通过 Admin 将全站默认模型从 `gpt-5.4-nano` 切换为 `deepseek-v4.1-flash`，公网健康接口已确认。
- 执行 `update_safe.sh` 并重启。140 个数据文件、两份 SQLite 的内容与完整性均通过发布前后比对，`.env` 与备份一致，无新增数据迁移。数据快照为 `20261110-213353-3056354`，旧代码快照为 `deepseek-flash-code-20261110-213352-3056282`。
- 公网 Daily Word 从 `4000-4` 生成 3 题，耗时 4.23 秒。首字母完形填空从 `EE-The Prince and the Pauper` 生成 5 空，耗时 3.40 秒，公开响应只提供首字母。用同一批线上题目和已部署代码在隔离副本验证，故意各答错一题，分别得 2/3 和 4/5。首字母题重复提交只写一份报告。Daily Word 批改请求确认发送关闭推理参数，网关未返回推理内容。
- 模型切换会影响使用全站默认模型的其他模块，本次实测范围为上述两种练习。如需恢复，可先在 Admin 选回 `gpt-5.4-nano`。如需回退代码，通过发布 PR 撤回 #40 并按现有备份流程重新部署。
- 生产发布记录来源见 [PR #41](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/41)。

## 2026-11-10：为 DeepSeek V4.1 Flash 关闭推理

- 网关默认会为 `deepseek-v4.1-flash` 返回推理内容。共用生成器在选中此模型时发送 `thinking.type=disabled`，涵盖 Daily Word 出题和批改总结，以及首字母完形填空出题。切换全站默认模型仍通过 Admin 设置。
- 195 项 Python 测试通过。在隔离环境用线上词库和真实网关生成两套 5 空题，分别耗时 2.59 秒及 2.33 秒，均一次出题并正确判为 4/5。Daily Word 生成 3 题耗时 3.60 秒。这三次模型响应均未返回推理内容。
- 变更见 [PR #40](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/40)，测试提交为 `2ae687272e924427961fc86af64a2786a0ef12fc`。无需数据迁移。若线上模型表现不稳定，可通过 Admin 恢复 `gpt-5.4-nano`。如需回退代码，通过发布 PR 撤回本变更并按标准备份流程重新部署。

## 2026-11-10：上线首字母完形填空的原词造句流程

- 约 21:28（北京时间）将 [PR #38](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/38) 合并至发布分支并部署。服务器及发布分支均核对为 `1a7b2fb20295507f0def720ae0fb8ab541dc11a1`，合并前测试提交为 `f46c1575d9afca97bd9d897f718d6eedac971ebd`。学生从共用词库选择空数后，模型生成短文，服务端按原词挖空和批改。
- 备份后执行 `update_safe.sh` 和重启，公网首页及健康检查通过。本次无新增迁移，例行迁移检查通过。140 个数据文件、两份 SQLite 的内容及完整性均通过对照检查，`.env` 与备份一致。数据快照为 `20261110-212802-3054573`，代码快照为 `initial-cloze-direct-code-20261110-212801-3054489`。
- 用线上当前模型 `gpt-5.4-nano` 从 `EE-The Prince and the Pauper` 随机抽词，公网约 2.9 秒生成 5 空。用同一题和已部署代码在隔离副本提交 4 对 1 错，得到 4/5，重复提交只生成一份报告。Daily Word 从 `4000-4` 生成 3 题，约 4.8 秒。
- 这次随机短文仍有词性和词形使用问题，例如把动词 `oppress` 放在修饰名词的位置。现有校验检查词的拼写和出现次数。需要回退时，通过发布 PR 撤回 #38，依现行备份流程重新部署并保留生产数据与配置。
- 生产发布记录来源见 [PR #39](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/39)。

## 2026-11-10：先用词库原词造句，再挖空

- 修复首字母完形填空因模型试填给出同首字母替代词而反复退回短文的问题。从共用词库抽取指定数量的词，让模型逐词造句并串成一篇短文。服务端核对所有原词恰好出现一次后挖空，只有短文格式或用词不合格时才重写。前端只显示首字母，批改使用抽中的原词。
- 生成超时和短文格式或用词不合格现在分别提示。每空的标准答案固定，语境仍可能允许同首字母的其他词。
- 194 项 Python 测试通过。在隔离环境用线上共用词库 `EE-The Prince and the Pauper`、此前出题失败的同一组 5 个词和当前网关模型 `gpt-5.4-nano` 实测，一次模型请求，约 2.95 秒生成 5 空，提交 4 对 1 错得到 4/5。
- 变更见 [PR #38](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/38)，测试提交为 `f46c1575d9afca97bd9d897f718d6eedac971ebd`。无需数据迁移。若上线后需要回退，通过发布分支撤回该 PR，并按现有备份流程重新部署，保留 SQLite 数据及线上配置。

## 2026-11-10：Luna 兼容修复和首字母完形校验已发布至香港

- [PR #36](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/36) 经 GitHub 合并并发布。生产提交为 `61bb80b67c827a4cb156b31ccf59587edd6cb7d4`，应用文件与通过 194 项 Python 测试的 `591756cef4e9456eb61d36a75077e4a3b1c16df9` 一致。生产模型为 `gpt-5.6-luna`，首字母完形的出题和试填使用 `reasoning_effort=none`。
- 按 updateNew.md 暂停写入、备份、同步合并提交并重启服务。数据和配置快照为 `backups/releases/20261110-202421-3038242`，旧代码快照为 `backups/releases/initial-cloze-luna-code-20261110-202420-3038167`。迁移返回 `migrated=false`。两份 SQLite 完整性、外键和逐表比对通过，250 条历史报告、4,816 条词条、140 个非数据库文件及服务器配置均通过发布前后核对。
- 内网和公网健康检查通过，公网 Daily Word 用 Luna 实际生成一道题，耗时 16.6 秒。公网 5 空完形首轮三次试填后未通过唯一答案校验，第二轮试填与第三轮出题分别达到 50 秒请求上限。部署代码的隔离副本确认发出 `reasoning_effort=none`，本轮同样超时。部署前同版本曾在隔离环境通过真实 5 空批改，但本次公网 5 空未通过验收。
- 超时复查用同一生产网关直连 Luna，最小 JSON 请求和 5 空试填分别耗时 46.0 和 45.0 秒，均报告 0 个推理 token。两次在 0.34 秒内发完请求，耗时集中在等待网关响应头。生产日志显示试填在 50 秒时被应用判为失败，SDK 随后重试，重试后记录的 HTTP 200 已无法继续该任务。
- 若需回退，通过发布 PR 回退 [PR #36](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/36) 并按 updateNew.md 发布，保留 SQLite 数据。此前生产提交为 `338c4d524aad0ed41cef0b169ca6bac19d534a9c`，该版本的 Luna 请求会因 `minimal` 参数失败。
- 生产发布记录来源见 [PR #37](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/37)。

## 2026-11-10：为 Luna 的首字母完形填空关闭推理

- 首字母完形填空的出题和独立试填会对已验证兼容的 `gpt-5.6-luna`、`gpt-5.4-nano` 和 `gpt-5.4-nano-2026-03-17` 发送 `reasoning_effort=none`，以缩短等待时间。三种模型均在生产网关成功接受该值。
- 在隔离环境按用户选择使用 Luna、新令牌和线上词库 `4000-4` 真实生成 5 空，浏览器从开题到显示短文耗时 26.5 秒。故意答错一空，得到 4/5，重复提交仅存一份日报。194 项 Python 测试通过。实际出题时间会随短文改写轮次变化。
- 变更并入 [PR #36](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/36)，测试提交为 `591756cef4e9456eb61d36a75077e4a3b1c16df9`。无需数据迁移。若需回退，可撤回本次关闭推理的代码并保留唯一答案修复及 SQLite 数据。

## 2026-11-10：修复首字母完形填空的唯一答案校验

- 旧提示要求试填模型列出所有可能答案，实际输出混入首字母不符、语法不符和只与主题相关的词。现在要求独立试填给出最佳答案，仅保留同样符合全文线索的竞争词。服务端去除无效候选和重复拼写，发现仍有歧义时将具体空位反馈给出题模型改写。
- 生产选用的 `gpt-5.6-luna` 会拒绝自动添加的 `reasoning_effort=minimal`。现在对该模型省略此参数，保留后台选定的模型。
- 191 项 Python 测试通过。用生产网关当前令牌和共用词库 `4000-4` 的隔离副本，在 Chrome 真实生成一篇 5 空短文，人工复核线索并故意答错一空，批改为 4/5。重复提交仅记录一份日报。该次生成约 105 秒。
- [PR #36](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/36) 目标为 `deploy/tencent-learningcenter-path`，测试提交为 `7cc8c384fe4f7ecb975ec109786f9c9d29f7be4b`。无需数据迁移。若需回退，回退本次修复的代码并保留 SQLite 数据。

## 2026-11-10：更换香港生产的模型网关令牌

- 因用户发现未知来源的模型用量，更换香港生产 Learning Center 的模型网关令牌。核对确认仅更新生产服务使用的 `OPENAI_API_KEY`，应用继续运行 [PR #33](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/33) 的合并提交 `338c4d524aad0ed41cef0b169ca6bac19d534a9c`。没有数据或数据库结构迁移。
- 在隔离数据库用生产模型验证新令牌，再重启生产服务并确认新进程已加载该配置。内网与公网健康检查通过，公网 Daily Word 成功使用实际模型生成一道题。首字母完形填空的隔离样题已取得模型响应，但未通过唯一答案校验，真实出题仍待验收。
- 发布前配置保存在权限受限的服务器快照 `backups/releases/initial-cloze-key-rotation-20261110-200421-3032620`。若后续令牌失效，先在隔离环境验证可用令牌，再更新同一配置项并重启及验收。
- 生产发布记录来源见 [PR #35](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/35)。

## 2026-11-10：首字母完形填空已发布至香港

- [PR #33](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/33) 经 GitHub 合并并发布。生产提交为 `338c4d524aad0ed41cef0b169ca6bac19d534a9c`，应用文件与通过 188 项 Python 和 13 项 JavaScript 回归的 `0ff5cc6b381437246dcdcb9f29bbbb6afa99f282` 一致。入口为 English → Word Palace → First-Letter Cloze，包含加宽后的电脑和 iPad 布局。
- 按 updateNew.md 暂停写入、备份、同步合并提交并重启服务。数据和配置快照为 `backups/releases/20261110-194548-3027561`，旧代码快照为 `backups/releases/initial-cloze-code-20261110-194546-3027505`。迁移返回 `migrated=false`。两份 SQLite 的完整性、外键和逐表比对通过，249 条历史报告、4,816 条词条、140 个非数据库文件及服务器配置通过发布前后核对。
- 内网与公网健康检查通过。公网返回的英语页面与合并提交逐字节一致，已启用词库和空数接口可用。Chrome 在 834×1194、1194×834 和 1440×900 用模拟题验证了作答和成绩界面。用同一生产代码及隔离 SQLite 验证了开题响应隐藏答案、五空批改和重复提交只记录一份报告。
- 发布前使用现有生产模型网关试跑，新题型和原有 Daily Word 的生成调用均返回 `403 insufficient_user_quota`。真实出题需等待网关额度恢复后复验。若需回退功能，通过发布 PR 回退 PR #33 并按 updateNew.md 发布，保留 SQLite 数据。此前生产提交为 `ad4bd69a65c2c80e69cbf5aae9b03dd8ee7e7400`。

## 2026-11-10：放大首字母完形填空的电脑和 iPad 布局

- 原答题区在大屏上较窄，短文和空格偏小。答题区最大宽度从 832px 扩至 1152px，平板尺寸短文为 24px，1024px 及以上为 26px，输入框与设置控件至少高 56px 或 60px。平板竖屏并排显示词库和空数，较宽的横屏将生成按钮排在同一行。
- Chrome 在 320–1440px 检查键盘、模拟触控、批改及 20 空布局。macOS WebKit 用 656–1194px 的平板横竖屏尺寸验证选库、作答和批改。188 项 Python 和 13 项 JavaScript 回归通过。实机 iPad 的软键盘与触控尚未验收。
- 更新 [PR #33](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/33)，布局测试提交为 `0ff5cc6b381437246dcdcb9f29bbbb6afa99f282`。无需数据库迁移。单独回退本次布局提交可恢复原尺寸，保留首字母完形填空和已存报告。

## 2026-11-10：Word Palace 新增首字母完形填空

- 为练习从上下文推断词义并拼写单词，新增 English → Word Palace → First-Letter Cloze。先从现有已启用英语词库中选一组，再按可用词数选 1–20 个空。出题从词库随机抽取互不重复的纯字母单词，短文题材由模型选择。
- 服务端从完整短文挖去目标词，检查词形、出现次数和空数。模型另行仅凭挖空后的短文和首字母试填，发现歧义或答案不一致时重试或提示重新出题。学生只看短文和每空首字母，输入剩余字母。提交后逐空核对，显示正确拼写并保存至 Daily Reports，重试提交只保存一份报告。
- 188 项 Python 和 13 项 JavaScript 回归通过。Chrome 在 320、390、768 和 1440px 用隔离 SQLite 和模拟出题验证选库、取消、改设置、键盘作答、反馈和日报。真实模型对不同词库的生成速度和语义判定仍需发布验收。
- 发布 [PR #33](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/33) 目标为 `deploy/tencent-learningcenter-path`，基线为 `5457b56`，测试提交为 `d8e2d5916d3c35768d95631e3892d20a4b0bbb76`。沿用现有词库、生成任务和报告表，无需数据库迁移。回退本功能 PR 并保留 SQLite 数据，已保存的日报继续保留，尚未提交的本题型练习需重新开题。

## 2026-11-10：后台按钮与 Word Palace 卡片修复已发布至香港

- [PR #31](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/31) 经 GitHub 合并并发布。生产提交为 `ad4bd69a65c2c80e69cbf5aae9b03dd8ee7e7400`，与测试提交 `bb6f55cacb279f12e6123919b3ef38b94f779f40` 的应用文件一致。
- 按 updateNew.md 暂停写入、备份、同步合并提交并校验数据。数据和配置快照为 `backups/releases/20261110-164012-2982243`，代码快照为 `backups/releases/word-matching-toolbar-code-20261110-164010-2982191`。两库通过完整性和外键检查，发布前的 249 条报告、1 组配对词库、2 个未提交练习和其他业务记录通过前后核对，140 个非数据库文件及服务器配置一致。
- 公网健康检查通过。登录后的线上 Chrome 在 320、390、1440px 验证共享样式正常、陈旧和加载失败时四个操作的对比度、键盘焦点与跳转。Word Palace 卡片在 768 和 1440px 对齐，并在 320 和 390px 验证无横向溢出。
- 回退时按发布流程回退 PR #31，保留 SQLite 数据。此前生产提交为 `97128954dfebc18d3af63b6537dbe9a8a7c2cfde`。

## 2026-11-10：修复后台按钮对比度并统一 Word Palace 卡片

- 后台新版页面搭配浏览器缓存的旧样式时，「合并英语词库」与「Word Matching 词库」会呈现白字透明底。词库操作栏的颜色和布局改为随页面提供，Word Matching 为蓝底主入口，其余操作为白底深字，手机以两列排列。
- Word Matching 卡片增加与同组卡片一致的标签、标题、说明和底部信息布局。桌面三张卡片的标题和底部信息对齐。
- 37 项 Word Matching 与词库合并测试通过。登录后的 Chrome 在 320、390、1440px 验证共享样式正常、陈旧和加载失败三种情况，检查对比度、键盘焦点及跳转。另在 768px 验证卡片对齐，手机验证无横向溢出。
- 发布 [PR #31](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/31) 目标为 `deploy/tencent-learningcenter-path`，基线为 `439b907`，测试提交为 `bb6f55cacb279f12e6123919b3ef38b94f779f40`。无数据迁移，回退本次 HTML 和 CSS 即可。发布按 updateNew.md 备份并校验服务器数据。

## 2026-11-10：拼写练习与后台词库列表已发布至香港

- [PR #29](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/29) 通过 GitHub 合并并发布。生产提交为 `97128954dfebc18d3af63b6537dbe9a8a7c2cfde`，应用代码与通过 178 项 Python、13 项 JavaScript 回归及 Chrome 验证的 `2bd1e5ee21b0dc92e23c1ebef649d6a837c33289` 一致。
- 学生端看释义自行拼写，释义、输入框和批改结果已放大。后台「词库操作」栏的入口可见，已保存的配对词库显示在列表前面，可直接编辑。日报继续记录得分和逐题结果。
- 依照 updateNew.md 暂停写入、备份、同步合并提交并校验数据。发布快照为 `backups/releases/20261110-163437-2980656`，代码快照为 `backups/releases/word-matching-admin-code-20261110-163436-2980606`。无数据库结构迁移，两库完整性和外键校验通过。原有 1 组配对词库、2 个未提交练习、248 条历史报告、旧词条和其他业务记录均通过前后核对，140 个非数据库文件和服务器配置逐字节一致。
- 内网与公网健康检查通过。公网 Chrome 390px 检查新输入框、既有词库和日报，管理员会话确认两个后台入口。使用生产代码及隔离 SQLite 验证无候选词、拼写批改、错词反馈及报告重试只写一次。
- 若需回退，按发布流程回退 PR #29，保留 SQLite 数据。此前生产提交为 `9feb329b0e259c1b5b32df39b342fab26adfdd01`。回退时尚未提交的拼写练习需重新开题。

## 2026-11-10：Word Matching 改为看释义拼写，后台统一展示配对词库

- 学生选择词库后按释义自行拼写。开题响应仅返回题号和释义，服务端逐题核对，忽略大小写及多余空格。提交后显示原答案、正确拼写和得分，并写入 Daily Reports。
- 放大释义、输入框和成绩，桌面左右对齐，手机逐题上下排列。关闭答题框的拼写检查、自动更正和自动首字母大写。
- 后台「词库操作」栏的 Word Matching 入口增加深色背景和窄屏换行。列表从独立接口读取已保存的配对词库，显示题型和词条数，可直接编辑对应分组。普通词库与配对词库仍分别维护。
- 178 项 Python 测试和 13 项 JavaScript 回归通过。Chrome 在 320px、390px、1280px 验证拼写、重试、批改及日报，并验证后台入口、同名词库隔离、筛选和编辑。
- 发布 [PR #29](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/29) 目标为 `deploy/tencent-learningcenter-path`，基线为 `8a64501`，测试提交为 `2bd1e5ee21b0dc92e23c1ebef649d6a837c33289`。无需数据库结构迁移。已打开的旧选词练习仍可提交，历史报告与词库继续使用原存储。回退保留数据，回退时尚未提交的拼写练习需重新开题。

## 2026-11-10：Word Matching 已部署至香港生产

- [PR #27](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/27) 经 GitHub 合并。线上运行发布分支的合并提交 `9feb329b0e259c1b5b32df39b342fab26adfdd01`，应用代码与通过 177 项 Python 测试及 13 项 JavaScript 回归的 `5236fee7437b79f46bb1b08459b4ceea0d9b0b75` 一致。
- 上线入口为 English → Word Palace → Word Matching，后台 Learning Center → Word Matching 词库可新增和编辑分组。Daily Reports 已提供独立筛选。生产配对词库初始为空，管理员录入首组后学生即可开题。
- 按 updateNew.md 短暂停止写入并运行 update_safe.sh。完整数据、一致性 SQLite 和服务器配置快照位于 `backups/releases/20261110-162338-2977748`，发布前代码快照位于 `backups/releases/word-matching-code-20261110-162336-2977685`。
- SQLite v7 新增两张配对表，旧数据迁移返回 `migrated=false`。两个 SQLite 数据库均通过完整性和外键校验。原 246 条练习报告、4,816 条旧词条内容与顺序、其他业务记录，以及 140 个非数据库数据文件和服务器配置均通过发布前后核对。
- 内网和公网健康检查通过。公网 Chrome 以 390px 验证学生入口、空词库提示、日报筛选、旧词库和报告；管理员会话验证两个后台入口。生产代码在隔离 SQLite 中验证建库、开题、批改、重试及日报只写一次。
- 若需回退，按发布流程回退 PR #27 并保留现有 SQLite 数据。发布前生产提交为 `f369c6821c70c618391096bc2792222f2ced3c43`。

## 2026-11-10：English 新增 Word Matching（功能记录）

- 用途：让管理员按课程准备固定的单词和释义。后台 Learning Center → Word Matching 词库可按行录入 `word,meaning`，命名并编辑每组 2–50 对词条。配对词库独立存储，与 Daily Word 等旧词库可同名，各自读取对应数据。
- 练习：在 English → Word Palace → Word Matching 选择词库。每轮使用该组全部词条，分别打乱词和释义，选词填空后由服务端批改。Daily Reports 可单独筛选此题型并查看词库名称、分数和逐题答案。
- 数据：SQLite Schema v7 幂等新增词库和临时练习表。后台编辑不改变进行中的题目快照，未提交练习 24 小时后过期。批改和日报保存使用同一事务，同一轮重试返回原成绩。旧题型报告也改为事务追加，以免并发写入丢失；无需导入或回填旧词库。
- 验证：177 项 Python 测试和 13 项现有 JavaScript 回归通过。Chrome 验证 390px 和 1280px 的后台、选词、改答、批改和日报，以及 320px 下 50 词词库的滚动和答题。使用本地测试数据库，无真实 AI 请求。
- 发布与回退：[PR #27](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/27) 目标为 `deploy/tencent-learningcenter-path`，发布基线为 `b918f22`，测试提交为 `5236fee7437b79f46bb1b08459b4ceea0d9b0b75`。回退功能代码并保留 SQLite 数据，已存配对词库和报告可供再次发布时使用。部署时按 updateNew.md 先备份并验证现有数据，新题型上线后需在后台录入词库才可开题。

## 2026-11-09：父子谈话开场为三条路配图

- 发布与验证：PR #25 已部署，生产快照为 `backups/releases/20261109-224228-2722712`。20 项测试通过，公网手机尺寸验证三幅配图加载、原文、保存与导出；原家庭会议及其资源逐字节一致。
- 新增一张三联插画，分别呈现课业与棒球兼顾、训练场反复练习、保留适量打球。每条路保留原文字，手机上图文依次显示。
- 图片通过现有静态资源路由提供。无存储或数据迁移，回退本次资源及图文样式即可移除配图。

## 2026-11-09：父子谈话页增加三种安排的开场说明

- 发布和验证：PR #23 的合并提交已部署，生产快照为 `backups/releases/20261109-223739-2721412`。20 项测试通过，公网手机尺寸验证开场对照、进入提纲、保存和导出；原家庭会议页面及资源逐字节一致。
- 在记录表之前增加给孩子看的三条路径对照，说明日常难点、可能风险和要核实的条件，加入从开场跳到谈话提纲的入口。
- 只变更独立记录页的 HTML 和样式。无需迁移，回退这两个文件即可移除开场说明。

## 2026-11-09：父子谈话页补充主持提示

- 发布和验证：PR #21 的合并提交已通过安全更新部署，快照为 `backups/releases/20261109-204719-2694689`。20 项测试通过，公网 320px、390px 验证提示展开、每题一栏、保存及导出；旧家庭会议页面及资源逐字节一致。
- 在现有后台记录页增加可展开的35分钟谈话提示，覆盖开场、事例追问、一天试排、制定行动和收尾复述。观察依据留给面谈后的记录分析。
- 数据与回退：只改页面和样式，现有草稿、导出、路由和服务器数据结构维持原有格式。回退页面和样式即可移除提示。

## 2026-11-09：父子谈话记录和手机保存入口上线

- 发布：PR #19 合并结果 `d700f13ce5fff5f400f4ba20a98d86efee1cbca9` 已通过 `update_safe.sh` 部署。后台 Baseball 新增独立入口，未登录返回后台登录页，专用脚本要求管理员会话。
- 验证：服务已恢复健康，词库校验通过。公网 Chrome 以 320px、390px 验证八个阶段、每题一栏、手动保存、刷新回读及 Markdown 和 JSON 下载。原家庭会议页面、CSS、JS 与发布前公网响应逐字节一致。
- 数据与回退：全量快照及 SQLite 一致性备份位于 `backups/releases/20261109-204145-2693210`，持久数据清单校验通过，迁移结果为 false。若需回退，回退 PR #19 的功能代码，保留生产数据和服务器配置。

## 2026-11-09：新增11月10日父子谈话记录与手动保存

- 用途：围绕学习与棒球兼顾记录一次父子谈话。五段谈话包含八个重点问题，谈话和复盘均逐题记录靖森的回答，每题一栏。提供可修订的21天行动计划，以及11月15日、22日、30日三次复盘。
- 实现：沿用家庭会议页面样式、FastAPI 路由和后台登录。新增独立后台入口 `/admin/baseball/familymeeting/2026-11-10`，页面和专用脚本需通过后台会话检查。草稿自动保存在浏览器，亦可点击「保存」确认写入。可导出包含问题、空栏、计划和复盘的 Markdown 或 JSON。
- 验证：旧家庭会议公网入口与其 CSS、JS 均返回 200。20 项家庭会议测试通过。Chrome 检查覆盖 320–1440px 下的八个阶段、焦点、离线文件刷新回读、两种下载及存储不可用时导出临时记录。
- 数据与回退：无服务器记录、依赖或数据库迁移。浏览器数据按来源隔离，离线文件和网站使用各自的本机草稿。发布分支基线为 `d551b71`。线上页面沿用站点称呼，学校名称等具体背景保留于离线版。若需回退，只回退功能代码。

## 2026-11-06：Lesson 打开性能修复发布到香港（已上线）

- 发布依据：PR https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/17 已通过 GitHub 合并，测试功能提交 `c09254d66c52ee0c78910d49591c5ba619876834`；发布分支合并结果及实际部署提交为 `030478a08974ff4568736d706c3305a266251db6`。部署前核对香港 ap-hongkong，main 未变更。
- 效果：修复单课响应重复携带全书新旧课程导致的加载慢；当前课四题、语法、草稿、评分、旧记录及独立阅读器完整保留。点击后立即显示本课加载状态，防重复打开，失败可重试；书架使用轻量课程摘要，原完整书架接口继续兼容。
- 实测：公网首次新建响应从 169,110 bytes / 5.77 秒降至 8,432 bytes / 0.379 秒；两次恢复约 0.247 秒和 1.001 秒（解压后 8,371 bytes）。书架摘要解压后 11,860 bytes、传输 2,362 bytes。一次真实浏览器恢复课程约 90ms，加载提示约 2ms 内显示。以上为本次环境测量，实际耗时仍受网络影响，不作固定时延保证。
- 操作与备份：遵循 updateNew.md，停止服务冻结写入后执行 update_safe.sh，再恢复服务。原代码备份 `/www/wwwroot/learningcenter/backups/releases/reading-speed-code-20261106-113548`；完整数据、SQLite 一致性快照和环境配置位于 `/www/wwwroot/learningcenter/backups/releases/20261106-113549-1522277`。无新增依赖、Schema 或课程版本变化，未以本地 data/ 或 .env 覆盖服务器。
- 验证与数据保护：26 项服务端/迁移/首页和13项反馈/阅读器浏览器检查通过。公网验证轻量列表、紧凑创建/恢复响应、四题/语法、草稿保存、独立阅读器与手机布局，无脚本错误或溢出；临时性能验证会话按 ID 和 token hash 精确清理。发布前后139个非数据库文件与环境一致，原8次会话/27道问答、24章及其他业务记录保留；4,806条词汇内容、所属词库与顺序一致，启动仅重建词条内部元数据。两库完整性和外键检查通过，无真实 AI 调用。
- 回退：按代码备份中的 previous-commit.txt 恢复发布前代码并重启，保留发布后所有学习记录，不恢复整库。回退后会重新返回较大的课程数据，不影响已保存的答案和评分。

## 2026-11-06：优化 Lesson 打开速度与加载反馈（PR 待审，未部署）

- 原因与结果：单个预习会话响应重复附带全书新旧课程、题目和语法资料，首次新建响应约 169 KB，一次公网实测耗时 5.77 秒；POST 未压缩时传输尤为明显。页面等响应收完才变化，进一步造成点击无反应的观感。
- 实现：会话响应的 book 改为书籍基本资料与章节目录，当前 Lesson 的题目、语法、草稿和评分仍完整保留在原字段。新建课程命中后不再额外展开其他版本课程。书架使用新增 summary=true 模式，只读取课程卡片信息；不带参数的完整书架接口保持兼容。加载时立即显示本课等待状态，防重复打开，失败恢复课程列表并允许重试；未提前展示可能过期的回答或评分。
- 验证与体积：真实电子书数据库副本下，新课响应 8,433 bytes，较修复前 169,110 bytes 减少约 95%；课程列表从约 163 KB 缩到 11,861 bytes。26 项 Reading / 预习 / API / SQLite / 首页测试与 13 项反馈/阅读器浏览器检查通过，覆盖摘要完整性、会话不再携带其他课程、当前四题和语法不丢失、草稿回读、即时加载/重复点击/失败重试及原阅读器回归；脚本语法和 diff 检查通过。性能数字是特定环境测量，实际耗时随网络变化；无真实 AI 调用。
- 数据与回退：无 Schema、课程版本或题目变更，不改写已有草稿、答案、评分、访问凭证或课程快照，不缓存学习状态。可回退本次功能代码，学习记录无需恢复。通过 PR 合并后按 updateNew.md 备份与校验流程发布到香港，保留服务器 data/ 和 .env。

## 2026-11-06：Baseball 正式上线香港，Reading 回归与生产数据核对通过

- 发布依据：用户再次明确授权重试 SSH、连通后继续部署。本轮成功连接 jingsen-prod，云元数据核对为 ap-hongkong；通过 update_safe.sh 发布 `deploy/tencent-learningcenter-path` 的 GitHub 合并结果 `00e5281ec7a116e994c31374a14148754da01c1e`，包含 Baseball PR #12 与 Reading PR #13，未部署未合并分支或本地文件。前次 SSH 阻塞已解除，未连接上海，main 未变更。
- 用户可见结果：https://jingsen.cc/baseball 已提供 BaseballMaster 品牌介绍、官网／App Store／Android 测试下载入口和训练助手预告；比赛表现、训练观察、球场手记保持建设中，无上传或同步能力。家庭会议原流程保留。
- 备份与发布：发布前代码归档及完整 pre-data/.env 位于 `/www/wwwroot/learningcenter/backups/releases/baseball-code-20261106-112546`；短暂停止 learningcenter.service 冻结写入，按 updateNew.md 执行安全更新，完整持久数据、一致性 SQLite 与配置快照位于 `/www/wwwroot/learningcenter/backups/releases/20261106-112547-1519671`。无依赖变化，跳过依赖安装；幂等迁移 migrated=false，无新增 Schema。服务重启后 active，内部及公网 health 均正常；未以本地 data/ 或 .env 覆盖生产。
- 数据核对：139 个原非数据库文件及环境配置逐字节一致，两个数据库完整性／外键检查正常。原有 8 次阅读记录、27 道问答、书籍与 24 章、数学、Todo、报告及家庭会议逐行保持不变。启动同步只重建 library_items 的内部 ID／时间元数据，4,806 条词条的内容、词库归属及顺序逐项一致。
- 公网验收：Baseball HTML、三项品牌资源、Reading HTML 及独立阅读器均返回 200 且与合并文件逐字节一致；课程接口确认 17 课、68 道阅读题、95 个语法例句和 61 道自查题。真实浏览器验证 Baseball 品牌／下载／建设中内容与三图加载、1440px／390px 无横向溢出；Reading 书架与 17 课列表加载正常，390px 无溢出、无脚本错误。首页、Gallery、Math、家庭会议入口均为 200。本次未创建线上测试学习记录或调用 AI；朗读实现沿用 Reading 已验收版本，未重新做音频播放测试。
- 代码验证与回退：组合代码 `1cb7b918eb5f7bd2fd786137f0712614f9004f65` 已通过 44 项回归及 6 项反馈渲染检查，本次部署应用文件与该测试版本一致。故障时恢复发布前 `d22c0ac196550061ea17e81a8d6b530455c2ab82` 代码并重启，可保留已上线 Reading 并恢复原 Baseball 占位页；保留所有新增生产数据，不通过整库恢复覆盖新记录。比赛数据接入另行实现与验收。

## 2026-11-06：Baseball PR #12 已合并，生产部署受 SSH 连接阻塞（未部署）

- 授权与合并：用户确认检查 Reading PR #13 后合并 Baseball 并部署。确认 #13 已合并且 Reading 四题／独立阅读器已在香港上线；组合测试代码 `1cb7b918eb5f7bd2fd786137f0712614f9004f65` 的 44 项回归及 6 项反馈渲染检查通过，保留两部分 CHANGELOG 内容解决冲突。通过 GitHub 合并 https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/12 ，结果为 `4f10da7fff5e820a5e818f53b26da985f6b584c6`。后续 Reading 发布记录 PR #14 合并为 `e50ad83`，只增加 CHANGELOG 记录，不改变业务代码。
- 服务器核对：SSH 最近一次成功读取确认 jingsen-prod 云元数据为 ap-hongkong，应用版本 `d22c0ac196550061ea17e81a8d6b530455c2ab82`，learningcenter.service 为 active；未连接上海。后续 SSH 持续在 banner exchange 阶段超时／断连，经本机已配置 HTTP 代理重试也未完成握手，部署脚本未传入服务器执行，未停止服务或修改生产文件。
- 公网验证：故障排查期间 HTTPS 偶有握手失败，随后 `/health` 返回 healthy；`/baseball` 确认仍是原占位页，不能视为 Baseball 已上线。Reading 的生产功能与已有记录保留；本次无生产数据／Schema／环境变更，无新的备份目录或迁移结果，不能将预备部署脚本写成已执行。
- 后续执行：恢复香港 SSH 访问后，先重新核对云元数据、服务器当前提交与 release 分支最新合并结果，确认业务差异，再按 updateNew.md 备份代码、完整 data/ 和 .env、暂停写入、安全更新、恢复服务与验证。禁止上传本地 data/ 或 .env；Baseball 发布完成后须补充实际提交、备份路径、数据一致性与公网验收记录。
- 回退：当前生产未被本次发布修改，无需回滚。若后续成功更新但验收失败，恢复更新前代码并重启，保留线上新增记录与 Reading v3 快照，不以整库恢复覆盖新数据。

## 2026-11-06：每课四题与可朗读独立阅读器发布到香港（已上线）

- 发布依据：按用户授权，经 GitHub 合并 PR https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/13 ，测试功能提交 `c99458f8fbe2918d260fdd6de69d06d9bf970cfe`，已部署发布分支合并结果 `d22c0ac196550061ea17e81a8d6b530455c2ab82`。部署前再次核对 jingsen-prod 的云区域为 ap-hongkong，未连接上海服务器，main 未变更。
- 用户结果：17 课各四道章节专属阅读题，共 68 题，覆盖情节、人物、文本细读和讨论；95 个语法例句、61 道自查题保留。每课“在新页面阅读 / 朗读”打开独立阅读器，支持朗读、暂停/继续、停止、语速、英文语音、章节/起读页、字号、夜间模式与本机位置恢复，原答题页及其草稿保留。新版使用独立 v3 Lesson ID，旧单题预习和旧 12 课保留历史入口。
- 操作与备份：原代码备份于 `/www/wwwroot/learningcenter/backups/releases/reading-reader-code-20261106-110824`；停止 learningcenter.service 冻结写入后，按 updateNew.md 执行 update_safe.sh。完整数据、SQLite 一致性快照和环境配置备份于 `/www/wwwroot/learningcenter/backups/releases/20261106-110824-1515115`。无新依赖或 Schema 迁移，保留服务器 data/ 与 .env，不用本地文件覆盖线上。
- 数据保护：139 个原非数据库文件与环境设置逐字节一致；原 1 本书、24 章、5 次会话和 15 道问答逐行保持，其他业务表及家庭会议记录保留。启动词库同步仅改变 library_items 的内部 ID/时间元数据；4,806 条词条的内容、所属词库及顺序逐项一致。两个数据库完整性与外键检查通过。
- 验证：25 项服务端/迁移/首页回归、6 项反馈渲染和 5 项隔离浏览器检查通过。公网确认每课四题、v3 课程、原单题历史记录及 95/61 语法内容；真实公网浏览器验证新标签页、两部 1975 原文、原生朗读启动/暂停/继续/停止、章节/字号/夜间模式、原答题草稿保留、服务器草稿回读、390px 无溢出和无脚本错误；错误 token 按预期拒绝。只删除本次自建的临时验证会话，原阅读记录复核不变。评分沿用原模型逻辑，未调用真实 AI 评分。
- 回退与限制：必要时恢复发布前代码 `aa0c920dd9c20e05964fdad1438a4a2151ca08df` 并重启，保留发布后学习记录及 v3 快照，不整库回滚。旧代码不能完整显示 v3 课程，恢复本功能后可继续查看。朗读声音和初始化速度依赖浏览器/设备语音服务；无语音能力或语音失败时保留文字阅读及明确提示。

## 2026-11-06：Baseball 与 Reading 联合版本发布准备（PR #12）

- 按用户本轮授权，检查 Reading PR #13 已由 GitHub 合并并在香港上线；将其合并结果 `d22c0ac` 同步到 Baseball 工作分支，保留两项更新日志并解决同位置新增记录的冲突。main.py 两部分路由正常合并，Reading 课程／独立阅读器与家庭会议功能保持。
- 组合验证以 `1cb7b918eb5f7bd2fd786137f0712614f9004f65` 为代码依据，44 项首页、家庭会议、Reading、预习、SQLite 回归与 6 项反馈渲染检查通过；git diff --check 通过。无新增业务代码、数据迁移或依赖变化。
- 发布计划：本次仅经 GitHub 合并 PR #12 后部署发布分支结果，先核对香港 ap-hongkong、备份代码及完整 data/.env、暂停写入并执行 update_safe.sh，再恢复服务与验证数据、Baseball 与 Reading 公网。已上线 Reading 不重复创建／清理测试会话，不连接上海服务器。
- 回退：保留本次部署前源码和数据快照，故障时恢复发布前代码并重启，保留后续生产数据及 Reading v3 快照，不通过整库恢复覆盖新记录。发布前备份目录、实际合并提交与验收结果在完成后另行记录。

## 2026-11-06：Baseball 栏目加入 BaseballMaster 品牌、下载与成长内容规划（PR #12 待审，未部署）

- 动机与结果：将 Baseball 占位页更新为正式栏目，介绍自主开发品牌 BaseballMaster，提供品牌官网、棒球比赛记录大师产品页与 App Store 下载；Android 明确为测试版并跳转官网最新下载区，棒球训练助手 / Baseball Drill Buddy 显示产品预告。
- 内容规划：比赛表现显示“建设中 · 规划阶段”，规划从记录大师导出上传、单场回看和赛季／训练衔接；训练观察与球场手记预留内容位置。未开放上传、同步或统计接口，不放示例成绩冒充真实记录。后续数据契约、球员映射、重复更正、权限与公开范围见 docs/baseball-2026-11-06.md。
- 实现与数据影响：基于最新发布分支 `55e5bc1` 建立独立 `codex/baseball-brand-hub-20261106` 工作区；新增独立静态页及三项白名单品牌资源，原样复制官方标识／图标并记录 SHA-256，沿用藏青、深绿、酒红品牌色。原家庭会议与 Gallery 逻辑保持；无数据、Schema、环境、依赖变更，无 AI 调用，未触碰主工作区未提交内容。
- 验证：21 项首页与家庭会议回归通过；三项 HTTP 资源与品牌源文件逐字节一致，非白名单及路径穿越请求返回 404；桌面 1440px、手机 390px／320px 无横向溢出，三图加载正常，无浏览器脚本错误。四个公网品牌／产品／App Store 目标返回 200，Android 下载锚点存在；语法检查及 git diff --check 通过。
- 审查记录：PR https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/12 ，测试功能提交 `d9e5ac8a0767bd29e3c077ead7444d31470dc382`；后续提交仅补充本审查记录。用户要求等待另一对话的 Reading 重设计 PR 就绪后，再统一安排合并和部署，当前不启用自动合并。
- 发布与回退：本次仅提交 PR，不合并或部署。获授权并经 GitHub 合并后才可发布，须按 updateNew.md 执行备份、数据验证与健康检查；回退本次功能代码可恢复占位页，不覆盖 data/ 或 .env，无需整库恢复。外链下载与训练助手状态由品牌官网维护，后续上线比赛数据前需另行确认导入契约及展示授权。

## 2026-11-06：每课四道阅读题与可朗读的独立阅读器（PR 待审，未部署）

- 动机与结果：原单道综合题不足以支撑精读预习；17 课现分别设计情节理解、人物分析、文本细读、思考讨论四题，共 68 道章节专属问题及英文参考思路。新增题型标签，继续支持逐题提交、只开放已答题参考、四题完成后结束整课和回看。系统补充题不冒充老师原题。
- 独立阅读器：每课新增“在新页面阅读 / 朗读”按钮，打开 `/english/reading/reader`（兼容 `/learningcenter` 前缀）。新页按本课章节与 PDF 页码显示原文，并提供英文朗读、暂停/继续/停止、语速与英文声音选择、从某页开始朗读、章节切换、字号、夜间模式和本机阅读位置恢复。预习页保留原标签页，阅读器不提交或修改答案。整理原文换行和阅读段落，不改写正文。
- 访问与兼容：阅读器 URL 只携带会话 ID 片段，凭证从同源既有本机记录读取，原文仍由带会话凭证的接口校验。无凭证/无效凭证不展示原文。新课程版本为 shoedog-gw1-2026-11-06-v3，并使用独立 lesson ID；原单题 17 课通过本机历史入口继续回看，旧 12 课保留。旧草稿、回答、评估和课程快照不升级、不替换。题型沿用 extra_json，不新增 Schema。
- 验证：25 项 Reading / 预习 / API / SQLite / 首页测试、6 项反馈渲染检查和 5 项隔离浏览器阅读器检查通过；覆盖 68 题唯一性、四题乱序提交/完成、旧记录不变、新标签页与原草稿隔离、URL 不含凭证、朗读状态和过期回调、章节切换、无朗读能力降级、设置刷新恢复及 390px 无溢出。实际电子书副本下验证两部 1975 的章节、四题展示和原生浏览器朗读启动，桌面/手机无脚本错误；脚本语法和 git diff --check 通过。评分使用模拟模型，无真实 AI 调用。
- 风险与回退：声音取决于当前浏览器/系统及其语音服务，未提供服务器生成音频；无法朗读时保留文字阅读。新增预习与旧版进度独立保存，语法选择和历史恢复仍依赖对应浏览器。回退本次功能代码即可恢复原入口，保留新旧 JSON 快照和学习记录，不回滚整库。合并及发布须走 GitHub PR，部署仅使用经核对的香港服务器并遵循 updateNew.md 备份和健康检查流程。

## 2026-11-06：Shoe Dog 17 课精读与语法预习发布到香港服务器（已上线）

- 发布依据：按用户明确授权，经 GitHub 合并 PR https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/10 ，功能测试提交为 `480c77c2d91d3b36ee441de7aa136108cf5578a8`，部署的发布分支合并结果为 `aa0c920dd9c20e05964fdad1438a4a2151ca08df`。SSH 目标 jingsen-prod 的云元数据确认为 ap-hongkong；未连接上海服务器，main 未变更。
- 用户可见结果：正式入口 https://jingsen.cc/learningcenter/english/reading 提供 17 个 Lesson、95 个例句、61 道语法自查题与解析，以及按课分好的 Shoe Dog 原文。旧版 12 课及原有回答、评估继续保留。语法本机保存，阅读草稿仍由服务器保存。
- 发布操作：先备份原代码至 `/www/wwwroot/learningcenter/backups/releases/reading17-code-20261106-104200`；短暂停止 learningcenter.service 以冻结写入，按 updateNew.md 执行 update_safe.sh。完整持久数据、SQLite 一致性快照及环境备份位于 `/www/wwwroot/learningcenter/backups/releases/20261106-104233-1508561`。服务恢复后内部与公网健康检查通过；无依赖变更，跳过依赖安装，无新增 Schema 迁移。未用本地 data/ 或 .env 覆盖线上。
- 数据核对：139 个原非数据库文件与环境设置逐字节一致；原书籍、24 章、3 次阅读会话、13 道问答及其字段保持不变，数学、Todo、报告、词库元数据和家庭会议记录均保留。启动同步仅重建 library_items 的内部行 ID/时间元数据，4,806 条词条的内容、所属词库与顺序逐项一致。两个数据库完整性与外键检查通过。
- 验收：23 项功能/回归测试和 6 项反馈渲染检查已在功能提交验证通过；公网确认 17 课、95 例句、61 题及 v2 课程版本，发布 HTML 与合并文件逐字节一致。真实公网浏览器验证桌面与 390px 手机无脚本错误和横向溢出；首页、Reading、Math、家庭会议入口健康。公网创建专用临时预习检查两部 1975 分章原文、语法内容、草稿保存/恢复和错误 token 拒绝；只清理本次创建的临时记录，核对原阅读会话/问答逐行不变。未调用真实 AI 评分模型。
- 回退与后续：需要回退时恢复原代码版本 `9181e9f8c7bd3d8939b71a43dbca5e39f6f12c5a` 并重启服务，保留发布后学习记录与新增 JSON 快照，不通过整库恢复覆盖新数据。旧代码无法完整展示新版语法与分章原文，恢复本功能代码后可继续查看。历史预习仍采用创建时快照；语法练习恢复依赖对应浏览器。

## 2026-11-06：扩充每课语法预习的例句与理解检查（PR #10 待审，未部署）

- 动机：每课仅 2 个例句无法覆盖多知识点课程，孩子难以从规则迁移到具体句子。按每课主题补充不同句型、主语与时态变化，以及标明正误的对照与修正理由。
- 学生体验：17 课现提供 95 个例句（每课 5–6 个）与 61 道即时自查题（每课 3–4 题）。简单主题保持较短，含并列句、冠词、否定句、从句或综合复习的课程补足多种结构。题目标题随当前快照题数显示，选择后继续提供解析与本机恢复。
- 实现与数据影响：课程版本更新为 shoedog-gw1-2026-11-06-v2；保留原练习 ID，并为新增题追加独立 ID。既有会话沿用原课程快照，不重写回答、评估或已保存的预习材料；新会话使用扩充版本。无 Schema 迁移、不修改原文章节和精读进度。
- 验证：23 项 Reading / 预习 / API / SQLite / 首页回归、6 项反馈渲染检查、页面脚本语法及 git diff --check 通过。另以本地数据库只读副本检查 17 课原文及 61 练习全部选项、解析、390px 无横向溢出与旧版入口；无页面脚本错误。无真实 AI 评分调用。
- 审查与回退：继续通过 https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/10 送审，测试功能提交记录在该 PR 描述。尚未合并或部署，未连接香港或上海生产服务器；将来仅以香港为部署目标并先核对主机。可回退本次课程与文案提交，保留现有 JSON 快照和学习记录；本机语法答案仍不代表老师确认掌握。

## 2026-11-06：Reading 按 Great Writing 1 / Shoe Dog 17 课重组预习（PR 待审，未部署）

- 动机与结果：依据老师提供的《Great Writing 1 & Shoe Dog – Course Outline - Jingsen.pdf》，Reading 改为 17 个独立 Lesson。每课包含对应 Shoe Dog 原文、语法预习与阅读理解回答；精读范围严格按大纲，第 2 课保留 1964 + 1963 顺序，第 13 课区分两部的 1975，第 16 课合读 1978 + 1979；Dawn / Night 保留在旧版入口。
- 语法预习：完整保留每课 PDF 学习目标，每课提供 2 个系统编写例句、2 道选择练习和即时解释，共 34 例句、34 练习。学习目标可展开查阅；明确老师按掌握情况调整语法进度。语法选择仅本机保存，可重试，不计入阅读评分或宣称已掌握。PDF 未提供讨论题，新课的阅读引导问题和参考思路明确标注系统补充，不冒充老师作业或标准答案。
- 原文与历史保护：按原版章节顺序校验后映射新课，每个新预习会话冻结本课分章原文、页码和语法内容；凭会话 token 单独载入原文，书架与普通会话响应不暴露全文。新旧课程使用不同 lesson ID，旧版 12 课入口、已答内容、评分和访问凭证继续兼容；不重写原始章节或迁移旧回答。
- 数据影响：无 Schema 迁移；新课会话在现有 preparation_json 中新增原文分章快照，会随使用增加存储量。阅读草稿和回答仍由服务器保存，语法练习及课程恢复入口依赖当前浏览器；未覆盖 data/ 或 .env，未触碰主工作区未提交工作。基于最新发布分支 9181e9f 的独立 codex/reading-course-outline-20261106 分支提交。
- 验证：23 项 Reading / 预习 / API / SQLite 迁移 / 首页回归与 6 项反馈渲染检查通过，脚本语法和 git diff --check 通过。以本地数据库只读一致性副本逐一浏览 17 课实际原文，核对两部 1975 标签；浏览器遍历 34 练习所有选项与解析，验证选择恢复、旧版入口、桌面及 390px 布局，无脚本错误或横向溢出。原文快照在源章节变化后保持不变；无凭证及错误凭证读取被拒绝。AI 阅读评分沿用原实现，测试使用模拟模型，未调用真实供应商。
- 审查记录：PR https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/10 ，测试功能提交 `03ff3986a02de58e8f2aaf6aee1580838093a9e0`；后续仅补充本审查链接。
- 发布与回退：按 PR 流程送审后才可合并；本次不合并、不部署。部署仍须遵循 updateNew.md 的线上数据备份、迁移、验证及健康检查。回退功能代码即可恢复旧入口；保留已产生的 preparation_json 和学习记录，不使用整库恢复覆盖新数据。新课记录需保留本分支代码方可完整查看新增的语法与分章阅读界面。

## 2026-10-22：历史 PR 补录与生产发布规范

- [PR #9](https://github.com/chending0418-ship-it/Jingsen-LearningCenter/pull/9) 提出从最新发布分支创建 `codex/` 分支，经 GitHub PR 合并后再按 `updateNew.md` 发布已核对的合并提交。现将该流程补入仓库规范、README、部署文档和 PR 模板。
- [历史 PR 补录](docs/pr-backfill-2026-10-22.md) 记录原 #1–#8 对应的 8 段提交。核对确认覆盖 `c0822b7..9181e9f` 的 54 个历史提交，无遗漏或重叠。记录以 Git 历史为依据。
- 补录只修改文档，无需数据迁移或部署。若需撤回，可通过文档 PR 回退。GitHub 服务端分支保护需单独配置和验证。

## 2026-10-21：Reading 评估三卡片与大字号展示（已上线）

- 按已确认预览，将预习评估展示为“理解到的内容 / 需要补充的内容 / 下一步怎么写”三张并列卡片，评估正文 20px，参考标答 22px；窄屏（≤900px）纵向排列，不缩小正文。继续使用原页面字体、纸色背景、蓝紫配色、直角边框及原有状态标签，其他页面布局不变。
- 仅改变学生 Reading 页的呈现。按原反馈中的 Accurate / Gap/misconception / Next step 标签可靠拆分，下一步明确编号可转换为列表，并可展开查看完整原评估；不可靠或无标签的旧记录完整保留原文，不推断、补写或重新评分。模型原始点评、回答、标答、评级及会话均不修改，不增加接口、数据库迁移或模型调用。
- 所有展示文本先转义，仅支持安全的简单强调与列表。新增 6 项 Node 回归测试，覆盖旧格式拆分、Markdown 标签、模糊记录回退、数字内容不误拆、HTML 转义及原文不变；Chrome 验证 1440/1024px 三列、390/320px 纵排、20/22px 实际字号、无横向溢出/脚本错误及刷新后的回答/标答/评估完整回看。浏览器验证使用模拟记录，不创建线上学习记录。
- 发布前备份：`/www/wwwroot/learningcenter/backups/releases/reading-feedback-cards-20261021-234528`，包含原页面、原日志及 SQLite 一致性快照；本次静态页面快进发布，无须重载应用，不写入数据库或修改环境设置。
- 发布验收：功能提交 `478c163` 已推送并快进部署；公网 HTML 与发布文件逐字节一致，真实线上页面的三卡片、20/22px 字号、390/320px 纵排及回看检查通过，健康检查正常，其他入口与 Admin 权限保持正常。原 1 本书、24 条章节、3 个会话及 13 条问答逐行一致，环境设置未变，SQLite 完整性正常；无标签旧点评不虚构分项，保留原文供回看。


## 2026-10-19：老师讨论题改为仅展示英文（已上线）

- 按用户要求，12 节 Shoe Dog 预习课的 38 道老师讨论题在学生页面和后台阅读记录中仅展示英文译文，移除中文题干和重复译文段落；更新页面说明，中文 Teacher’s Note 保持原样。
- 本次仅修改页面展示，中文原题及翻译继续用于内部匹配和历史记录兼容；不改数据库、原回答、参考标答、评估或会话版本，不重新评分。历史题若缺少译文显示英文提示，避免回退显示中文。
- 验证：Chrome 遍历 12 课全部题目，确认 38 道老师题仅显示英文，已保存回答/标答/点评正常回看；后台英文展示、390px 手机无溢出、脚本语法与 diff 检查通过。浏览器验证使用模拟记录，未创建线上学习记录或调用模型。
- 发布：沿用生产分支快进更新页面，无须重载应用或迁移数据库；公网发布文件一致性与健康检查通过。发布前静态文件备份位于 `/www/wwwroot/learningcenter/backups/releases/shoedog-english-only-20261019-184127`；若需回退，恢复原页面文件即可。


## 2026-10-19：Shoe Dog 12 节预习课正式发布（已上线）

- 按用户授权，将 Reading 改动叠加到最新生产版本 `c53dec9`，发布功能提交 `047c59e`；学生入口为 `https://jingsen.cc/learningcenter/english/reading`，后台沿用 `/admin/learningcenter/reading`。未携带本地其他未提交改动，保留生产已有数学与家庭会议更新。
- 线上提供 12 节课、38 道中英文老师讨论题及 24 道英文引导题，Note 直接展示；逐题提交后保存并展示自己的回答、固定参考标答、理解程度和具体点评，整课独立 session 完成后可反复回看。
- 发布前完整备份位于 `/www/wwwroot/learningcenter/backups/releases/shoedog-20261019-183357`，包含代码、环境设置、140 个非数据库文件及 SQLite 一致性快照；生产仅快进合并功能代码、幂等升级 Schema v5→v6，再对 Gunicorn 主进程发送 HUP 平滑重载。未恢复或覆盖线上 data。
- 验证：最新生产基线上的 19 项 Reading/预习/API/迁移测试通过；公网健康检查、12 课与双语题目、HTML 与发布文件一致性、Admin 登录/权限及首页、数学、家庭会议入口均通过。真实供应商模型完成一次具体回答的逐题评估；参考标答、点评、整课完成、三次重新读取和后台家长评估验证通过；仅清理本次明确创建的临时验证会话。
- 模型首次返回不完整，系统按预期拒绝写入评分并保留草稿；重新验证成功。模型格式不稳定时仍可使用原草稿重试，未放宽评分完整性校验。
- 数据保护复核：原 24 条章节、两次旧会话及 8 道旧问答按原字段逐行核对无损，部署期间新增的线上会话也予以保留；140 个原非数据库文件与环境设置逐字节一致。4713 条词库内容与顺序一致；原启动同步会重建词条行 ID/时间元数据，按实际内容核对而非误判为词库丢失。数据库完整性检查通过，其余原业务行均保留。
- 回退：必要时回退本次功能代码并平滑重载，新增 preparation_json 列可保留；不得直接恢复整库覆盖上线后的学习记录。会话恢复仍依赖对应浏览器保存的访问凭证。


## 2026-10-19：Shoe Dog 逐题标答、评估与独立预习记录回看（本地实现，待发布）

- 按“每次回答后查看标答并保留评判”的需求，新增逐题提交：每题提交后立即显示孩子当时的回答、英文参考标答、理解程度和具体点评；其他题保留草稿，可任意顺序继续完成。也支持统一提交剩余题目，最后一题完成后自动保存整次预习总结。
- 每课沿用一个独立预习 session：已提交题目只读，继续答题和反复回看复用原记录；完成后再次打开仍显示当时的回答、标答和评估，不重新创建会话或重跑评分。课程入口增加回看提示，记录中显示开始/完成时间与提交进度。
- 课程版本升级至 v3，62 道题全部提供固定参考标答，并明确为系统依据本课材料整理的示范答案，接受有依据的不同解释。新会话将标答存入已有 question reference_answer 字段；旧预习按完全匹配题目仅补齐缺失/原占位标答，不修改原回答、点评、级别、总结或完成时间；已保存标答不随课程后续修订变化。
- 提交前，书架、课程快照和未提交题目均不返回标答；逐题提交后仅开放该题，家长私有备注和证据继续隐藏。沿用 token 校验与版本保护，逐题评分原子保存；反馈失败保留草稿和之前的评分；重发相同已交答案不重复评分，禁止修改已交答案。无新增数据库 Schema 变更。
- 验证：19 项 Reading/预习/API/迁移测试通过，覆盖标答隐藏与逐题开放、顺序自由、模型失败、旧会话补齐、标答冻结、已交答案锁定、剩余题批量提交和反复回看。Chrome 模拟模型验证逐题反馈、失败重试、其他题草稿保留、刷新恢复、完成后三次回看仍复用同一 session、390px 排版和脚本无错误；页面脚本语法及 diff 检查通过。
- 后续：尚未部署线上；恢复入口仍依赖当前浏览器保存的会话凭证，不包含学生账号或跨设备自动发现。参考标答后续可按教师意见修订，现存记录保留当次版本；真实模型点评质量仍待运行环境验收。

## 2026-10-19：Shoe Dog 老师讨论题中英文对照（本地实现，待发布）

- 按预习需求，为 12 节课的 38 道老师讨论题补齐英文译文，孩子页面逐题展示中文原文及英文译文，后台阅读记录同步呈现；老师中文内容保持不变，补充引导题继续使用英文。
- 课程版本更新为 `shoedog-2026-10-19-v2`，新会话保存英文译文快照；旧预习会话按完全匹配的中文题目补充显示译文，不重写原题、课程版本、草稿、回答或评分，无新增 Schema 迁移。
- 验证：16 项 Reading/预习/API/SQLite 迁移测试通过；38 道译文完整性、新会话译文持久化、旧会话及回答保持不变均已覆盖；学生端与后台脚本语法检查通过，浏览器核对中英文同时展示及手机排版。
- 风险与后续：尚未部署线上；英文为补充翻译，中文老师原文为准；历史题目若曾被单独修改且与当前中文不一致，不自动套用译文。

## 2026-10-19：Shoe Dog 调整为 12 节固定预习课（本地实现，待发布）

- 为配合老师合并章节的上课节奏，Shoe Dog 新增按顺序排列的 12 节预习课，每课直接展开老师 Note、全部老师讨论题和两道固定英文引导题。老师内容仅整理 PDF 排版，与补充引导题明确区分；不再每次打开随机出题。
- 课程配置存于 `services/curricula/shoedog-v1.json`，随代码发布。按已有章节 ID 和顺序聚合，第 8 课同时包含 Part One/Part Two 的两个 1975；Night 的预习正文止于 PDF 第 316 页，排除致谢和作者介绍。原始 24 个章节条目、既有会话和问答不删除、不替换；其他书籍沿用原阅读流程。
- 预习支持任意顺序填写、浏览器暂存、自动/手动服务器草稿、刷新与逐课恢复；所有题完成后统一提交，原子保存逐题反馈和整体总结，提交后只读。课程 Note、题目和用于评分的原文在创建会话时留存版本快照。
- Schema v6 幂等新增 `reading_sessions.preparation_json`，旧记录默认为空对象；访问沿用随机会话凭证校验，公开响应不返回原文、评分参考或家长私有备注。乐观版本校验阻止旧窗口覆盖新草稿，以及生成反馈期间的并发编辑被过期结果覆盖；模型失败或反馈不全不写入部分评分，草稿可重试。全占位答案直接返回明确的 needs_support，不调用模型评分。
- 验证：15 项 Reading/预习/API/SQLite 迁移测试通过；真实书籍数据库副本核对 12 课范围；本地 Schema 已升级至 v6，核对仍保留 1 本书、24 条原始章节、1 次旧会话及 5 道原问答；Chrome 验证全部 Note/题目展示、草稿保存与刷新恢复、逐课切换、提交及反馈恢复、390px 手机无横向溢出与无脚本错误。评分使用模拟模型，未向线上模型发送学生内容。页面脚本语法与 diff 空白检查通过。
- 发布与风险：尚未部署线上；启动时自动升级 Schema v6，发布前须对服务器 SQLite 做一致性备份并保留服务器 data。预习恢复依赖对应浏览器保存的会话凭证，不包含学生账号或跨设备自动同步；新版本/不同目录结构的电子书需重新核对章节。模型真实反馈质量仍需上线环境验收。


## 2026-10-19：参照七年级练习调整因式分解题型与难度

- 依据用户提供的《第二周：因式分解大赛（2）》15题，保留每轮10题与首次提交计分，调整为3道基础、5道进阶、2道挑战，建议约17分钟且不强制计时。新增十字相乘、负首项、多字母、分数配方、相反括号、整体换元和嵌套公式；随机轮换原卷结构并改变参数。含 n 的幂次题使用2至4的具体整数指数，不接收字母指数。
- 输入键盘增加 y/a/b/m、分数线和通用次方；批改采用精确有理数多元多项式，接受因式顺序、符号与分数归一化的等价写法，并继续识别未分解彻底。保留受限语法、长度、次数、项数、系数与分母上限，不执行学生输入。旧单变量题及已保存训练继续兼容，无数据库结构变更。
- 验证：全量154项测试通过，覆盖原卷15种结构、50轮共500道生成题、多元完整性、分数等价、输入边界与原有会话/API回归；JavaScript语法与Git空白检查通过。浏览器实际点击验证十字相乘、分数答案批改和390px手机布局，未出现横向溢出。
- 发布：功能提交 `dd84e1d`、`db7aa45` 已推送至生产分支并经 `update_safe.sh` 上线。完整备份位于 `/www/wwwroot/learningcenter/backups/releases/20261019-153751-3686454`；冻结写入后完成快照、恢复和校验，服务已恢复 active，内外网健康及正式 Math 页面正常。发布后核对140个非数据库文件及环境设置一致；学习库26张其他表逐行不变，4,713条词汇内容、所属词库与顺序均一致。58个词条的内部ID和时间戳被既有初始化流程重建（词条内容不变，后续可优化该初始化副作用），自增序列相应改变；家庭会议库恢复服务后有正常草稿修订，未回滚这些实时写入。两份数据库完整性和外键检查通过；线上 Python 3.11 运行时使用临时隔离数据库验证100道生成题及完整10题会话，未向正式训练记录写入测试数据。首次启动后的即时健康请求早于监听就绪，重试已返回 healthy。

## 2026-10-19：棒球家庭会议问卷与阶段性共识（已上线）

- 按家庭沟通需求新增 `/baseball/familymeeting/query`：父母分别填写七组问题，以求同存异和选择下一阶段家庭方向为目标；留队、换队、自建队、降低投入、暂停和结束棒球均可讨论。
- 双方提交后仍须点击按钮、输入会议密码才可查看彼此提交的答案；未提交草稿仅本人可见。沿用后台登录创建会议，提供两份专属填写链接；每个浏览器的共同查看授权单独核验。
- 支持自动保存与本机恢复、并排比较、45分钟对话引导、共同记录、阶段性方向／孩子参与状态／分工／复盘日期，以及不含凭证的Markdown与JSON导出。后台Baseball入口与登录后返回流程同时接通。
- 独立持久化到 `data/family-meetings.sqlite3`；不修改原学习中心Schema或课程、报告与作品数据。会议密码仅保存加盐摘要，不进入网页或版本库；增加错误密码限流和并发版本保护。
- 发布前验证：19项家庭会议服务／API测试、4项原主页与Gallery回归通过；桌面及390px手机完整流程、七组表单、共同查看、导出及脚本错误／横向溢出检查通过。详见 `docs/familymeeting-2026-10-19.md`。
- 已推送功能提交 `fc087ac` 与静态路径适配提交 `c1d0094`，生产快进更新后平滑重载，正式入口为 `https://jingsen.cc/baseball/familymeeting/query`。静态资源使用现有 `/static/` 代理路径，未改动Nginx配置。
- 发布前完整备份位于 `/www/wwwroot/learningcenter/backups/releases/familymeeting-20261019-152419`，包含143个数据文件、一致的SQLite在线快照、原代码与环境设置；发布没有重置或恢复线上活动数据。
- 线上HTTPS验证通过：后台会话创建、匿名访问拒绝、一方提交不可开启、双方提交后仍不泄露答案、指定密码解锁、第二参与人独立验证、共同方向保存；临时验证记录已清理。1440／390／320px真实浏览器页面和9项资源加载检查通过，无页面脚本错误；原学习中心与Baseball入口健康。
- 发布后核对：140个原有非数据库文件SHA256未变，原业务表记录数一致，主数据库完整性正常；除新增会议密码摘要外的环境设置一致，服务保持active。

## 2026-09-17：英语词库合并与原词库状态处理（已上线）

- 目的：将已有英语词库汇总为新的复习词库，同时让管理员决定原词库继续保留、停用或归档。
- Admin → Learning Center 的「词库操作」新增「合并英语词库」，页面地址为 `/admin/learningcenter/merge`。支持搜索、多选至少两个未归档英语词库（含已停用词库）、新名称、创建后是否启用、逐个或批量设置原词库处理方式。
- 合并去除首尾空格、忽略大小写去重，保留首次出现的写法和词条顺序；预览显示原词条总数、重复数、合并后数量、完整词条及原词库处理清单。保留现状不改变原启用状态，停用和归档均停止参与出题；原词库内容完整保留，归档后仍可恢复。
- 新增受 Admin 会话保护的 `POST /api/admin/libraries/merge-preview` 与 `/merge`，同时支持 `/learningcenter` 前缀。预览不写数据；校验新名称、来源存在性、学科、归档状态、重复选择和空内容。预览版本绑定来源内容、状态和合并设置，过期时要求重新预览。
- 使用单个 SQLite `BEGIN IMMEDIATE` 事务创建新词库、写入词条和更新所选来源状态，失败全部回滚，并防止并发重复提交创建同名词库。仅更新所选词库，保留其他词库、词条记录和练习历史；无需新增依赖或修改数据库结构。
- 验证：隔离数据库全量测试 `106 passed`（新增 28 项合并测试），覆盖三种处理方式、新词库启用/停用、去重与顺序、预览无写入、失效预览、无效请求、归档恢复、重启读取、事务失败回滚、并发提交、权限与两套 API 路径。浏览器完整验证 3 个来源的保留/停用/归档混合操作、9 条合并为 5 条、原内容保留、详情入口、搜索保留选择、修改设置后预览失效及 390px 手机布局；无页面脚本错误。JavaScript 语法和 Git 空白检查通过。
- 边界：已归档词库需先取消归档再参与合并；去重按词条文本处理，不合并不同拼写或不同释义。功能验证使用独立测试数据，正式词库不会自动合并；上线继续采用完整数据快照和安全发布流程。
- 发布：功能提交 `2908730` 已推送到 `codex/english-library-merge` 和生产分支 `deploy/tencent-learningcenter-path`，经 `update_safe.sh` 上线。发布期间暂停服务以冻结写入，完成备份及恢复后重启；完整快照保留在 `/www/wwwroot/learningcenter/backups/releases/20260917-163044-928416`。
- 发布后核对：27 张数据库表逻辑内容与快照一致，保留 49 个词库、3,477 条词汇、635 项 Skills、214 条英语报告、1 本书/24 个章节/1 次阅读/4 道阅读问题，以及 1,328 条 Todo 与 3,378 条历史；140 个非数据库文件和 `.env` 内容一致，SQLite 完整性及外键检查通过。
- 公网和内部健康、English、Math、后台共用样式均返回 200；新合并页面未登录返回 303，两个合并 API 未登录返回 401；有效 Admin 会话下首页入口、新页面和两套路径的只读合并预览均验证通过。未在正式数据中创建测试词库或执行实际合并。

## 2026-09-17：Math 因式分解训练与独立后台记录（已上线）

### 变更目的与用户可见结果

- 将 Math 建设中入口替换为可使用的因式分解专项，沿用当前网站的米白底、蓝色、荧光黄、黑色细线、直角布局以及 Manrope / DM Mono 字体体系，兼容桌面和手机。
- 每轮固定 10 题：2 道公因式、2 道基本公式、2 道连续平方差、2 道多方法综合、1 道换元和 1 道添项配方思考题。覆盖 `x⁴ − 16` 连续分解，以及补上再减去 `1` 或含字母项的配方；思考题在首次展示时不泄露解题方法。
- 新增点击式数学键盘：数字、x、二/三/四次方、自动配对括号、整体平方、退格、撤销和移动光标。可选草稿提供 t 与等号；草稿保存但不参与最终答案判分。
- 每题首次提交后保存并展示结果与解析；区分答错、等价但未分解彻底、跳过和正确。语法错误允许修正后再提交；提示分级展示，独立答对与提示后答对分开记录。支持暂停、刷新恢复和本轮错题回看。
- 在 Admin → Learning Center 新增 Math 入口 `/admin/learningcenter/math`，可分页查看已完成及进行中的训练、完成时间、正确率、独立答对数、原题、首次答案、参考答案、错误反馈、解析、草稿和提示次数，并筛选错题。
- 按用户明确要求，Math 历史独立管理，不接入英语 Daily Reports，不修改英语历史接口、页面或记录。

### 实现与数据

- 规则构造题目，使用受限的整数多项式解析器及 SymPy 检查等价与完整分解；不调用 AI，也不通过 eval / sympify / parse_expr 执行学生输入。限制表达式长度、括号深度、次数和系数大小。
- SQLite Schema v5 仅新增 `math_sessions` 与 `math_session_questions`，保留原有数据；完成第 10 题时在同一事务内更新结果。使用 `BEGIN IMMEDIATE` 防止跨 worker 重复计分，相同提交幂等返回，不允许覆盖已保存的首次答案。
- 孩子端通过随机凭证恢复训练，凭证仅以哈希存储；未答题目的参考答案和解析不下发。历史页面与 API 沿用现有 Admin 会话保护。兼容根路径与 `/learningcenter` 前缀。
- 新增依赖 `sympy>=1.13,<2`。更新 README 与 SQLite 字段字典。开发分支为 `codex/math-factorization`。

### 验证与后续边界

- 全量自动测试 `78 passed`，含新增 30 项数学专项用例；覆盖 500 道生成题、等价写法、完整性判题、受限输入、10 题固定计划、权限、首次答案不可覆盖、并发最终提交、提示幂等、恢复、后台分页、增量迁移及英语报告不变。
- 真实 Chrome 完整点击完成一轮 10 题，刻意制造错误、未分解彻底和跳过，验证结果页及 Admin 均为预期的 70% 正确率、6/10 独立答对、3 道错题/未完成。检查草稿与刷新恢复、提示、后台过滤、桌面/手机页面，无页面 JavaScript 错误。
- JavaScript 语法与 Git 空白检查通过；所有接口、浏览器及迁移验证使用隔离的测试数据库，未用于线上数据。现有 FastAPI lifespan 弃用提示不属于本次变更。
- 功能提交 `46c221d` 已推送到 `codex/math-factorization` 和生产分支 `deploy/tencent-learningcenter-path`，通过 `update_safe.sh` 发布；服务器安装 SymPy 1.14.0，SQLite 迁移 1–5 均已登记。发布期间短暂停止服务，避免快照与恢复期间产生新写入；服务恢复后保持 `enabled`、`active`。
- 发布前完整快照保留在 `/www/wwwroot/learningcenter/backups/releases/20260917-131247-879879`。发布后核对全部旧业务表逻辑内容一致，包括 214 条英语报告、49 个词库及 3,477 个词条、635 项 Skills、1 本书/24 个章节/1 次阅读/4 道阅读问题、1,327 条 Todo 及 3,376 条历史；139 个原有非数据库文件和 `.env` 内容一致，SQLite 完整性正常且无外键违规。
- 公网 Math 页面及四个资源、English、Reading、健康接口均返回 HTTP 200；Math Admin 未登录时页面/API 分别返回 303/401，带有效管理会话时页面与两个 API 路径均返回 200。服务器实际运行时使用临时隔离数据库完成一轮 10 题及完整/未分解彻底判分校验，未在生产历史写入测试训练；发布后近十分钟服务日志无 Error、Traceback 或 Exception。
- 首版范围为整数系数、单变量 x 的因式分解；草稿仅保存，暂不逐行评分。后续发布继续使用完整数据快照及安全更新流程。

## 2026-09-04：Book Reading Summary 证据约束修复（已上线）

### 问题与用户可见结果

- 线上复盘确认：一次 4 题阅读中，主回答和追问回答全部为 `test`，逐题等级均正确记录为 `needs_support`，但最终模型仍把“完成问题、持续尝试”列成优势，孩子端又会在 strengths 为空时补充默认表扬，导致 Summary 看起来敷衍且与真实回答不符。
- 修复后，`test`、`testing`、`asdf`、`qwerty`、`skip` 等明确占位回答会收到一次简短重试引导；第二次仍为占位回答时结束该题并记为 `needs_support`。这条确定性路径不会调用逐题评分模型，既避免虚假反馈也减少无效 Token。
- 如果整次阅读只有重复占位回答，最终 Summary 会明确说明无法从这些回答判断阅读理解、指出回答没有解释书中观点，并给出重新作答的具体方式；不会再把完成、参与、坚持或努力包装成“理解优势”。结果页标题会改为 `Let’s try that again.`，无可证实优势时显示 `What your answers showed`。

### 实现与评估约束

- 最终理解等级现在由逐题等级计算上限，模型只能保持或下调，不能把多数 `needs_support` 的会话提升为较高等级。
- Summary 提示必须引用本次实际理解点或具体缺口；后端继续过滤 engagement、attempt、completion、persistence 等非理解类 strengths。没有任何 `clear` 或 `mostly_clear` 题目时，strengths 强制为空。
- 非占位的简短回答仍会交给模型按语义评估，继续接受孩子自己的总结和转述，不使用死板字数、关键词或原文相似度判分。

### 验证与风险

- 全量自动测试通过：`48 passed`。新增覆盖连续 `test` 主回答和追问、零额外评分/总结模型调用、诚实的 `needs_support` Summary、空 strengths、证据化 strengths 过滤、泛化 Summary 确定性替换和逐题等级汇总上限；Python 编译、页面 JavaScript 语法及 Git 空白检查通过。
- 功能提交 `b47250d` 与措辞修正 `1dc8ba7` 已从 `devBookReading` 合并为生产提交 `8c99ecf`、`28afa60` 并发布。两轮安全更新分别创建快照 `/www/wwwroot/learningcenter/backups/releases/20260904-114924-525860` 与 `/www/wwwroot/learningcenter/backups/releases/20260904-115037-526321`，完整持久数据恢复和校验通过。
- 生产环境只读冒烟确认：`test` 会被识别为占位回答；泛化的“保持参与、继续努力”会被替换为基于具体问题的 `I couldn’t yet confirm...` 提示，单题措辞正确使用 `this answer`。服务保持 `enabled`、`active`，内部及公网健康、English、Reading 和公开书架 API 均返回 HTTP 200，Admin Reading 未登录时按预期返回 303，近十分钟无 Error、Traceback 或 Exception。
- 发布前后继续保持 1 本书、24 个章节、1 次历史阅读与 4 道历史问题；已上传《Shoe Dog》的 PDF（1,232,646 bytes，SHA-256 `9b95850b455c4cd36c3d66542711ce24bdf3af8c316fa13cf024a6e23b0e5cb7`）与封面（144,176 bytes，SHA-256 `6c1a5bbab4934f4abbe8bd6cfa2a4b686e3a704c40a140430f1bf5c7aab7660d`）均未变化，书籍仍为 Published。
- 历史阅读记录继续作为当时的原始审计记录保留，不自动重写；本修复应用于部署后新提交的回答和新完成的 Summary。

## 2026-09-04：Book Reading 题量与问题重点优化（已上线）

### 变更目的与用户可见结果

- 阅读开始前的问题数改为只显示 `3`、`4`、`5`，默认选择 4，不再使用 Quick、Balanced、Deep Dive 等容易与模型推理强度混淆的名称。
- 新增与问题数同级的 `Question focus` 选择：`Main Idea` 聚焦中心思想、重要事件、人物目标或变化；`Detail` 聚焦支持理解的动作、顺序、线索、描写和因果；`Mixed` 按题数同时覆盖大意与有意义的细节，默认选择 Mixed。
- 每道主问题仍最多追加一次追问；第二次提交同题追问会被后端明确拒绝，不会继续调用模型。
- 所有题型都鼓励孩子用自己的总结、转述和解释来回答。评估依据改为概念是否理解，不因措辞、拼写或语法与参考答案不同而扣分，也不把仅复制原文视为更好的理解证据。

### 实现与数据兼容

- 会话创建 API 新增受限字段 `question_focus=main_idea|detail|mixed`，题量服务端限制为 3–5；生成提示会根据选择应用独立的出题策略，并明确禁止要求孩子摘抄、背诵或复现原句。
- SQLite Schema 升级到 v4，在 `reading_sessions` 增加 `question_focus`；旧阅读记录无损保留并自动标记为 `mixed`。孩子进行中的阅读和 Admin 历史报告都会显示本次选择的问题重点。
- 本次变更不修改 `reading_books`、`reading_chapters` 或 `data/reading-books` 的结构与内容；生产发布继续通过 `update_safe.sh` 对完整 `data/` 和 `.env` 做发布前快照、恢复及清单校验。

### 验证

- 全量自动测试通过：`46 passed`。新增验证 3/4/5 页面选项、Main Idea 与 Detail 提示、Mixed 题目配比、6 题请求拒绝、一次追问上限，以及从 Schema v3 升级时旧阅读记录仍存在且默认 focus 为 Mixed。
- Python 编译、Git 空白检查以及 Reading 与 Reading Admin 页面内联 JavaScript 语法检查通过。
- 开发提交 `0b83f72` 已从 `devBookReading` 合并为生产提交 `ae6231c`；`update_safe.sh` 创建发布前快照 `/www/wwwroot/learningcenter/backups/releases/20260904-113357-521798`，持久数据清单与 SQLite 完整性检查通过，Schema 迁移 1/2/3/4 均已登记且无外键违规。
- 发布前后均为 1 本书、24 个章节、1 次阅读记录和 4 道历史问题；已上传《Shoe Dog》的 PDF（1,232,646 bytes）与封面（144,176 bytes）逐文件 SHA-256 完全一致，书籍保持 Published。公网 Reading 页面与书架 API 正常，页面已显示 3/4/5、Main Idea/Detail/Mixed，服务保持 `enabled`、`active` 且近五分钟无 warning。

### 后续风险

- Main Idea、Detail 与 Mixed 的实际问题质量仍受所选模型及 PDF 文字提取质量影响；发布后应使用线上已上传书籍各生成一次，观察模型是否稳定遵循问题重点和自主表达规则。

## 2026-09-04：Book Reading 引导式阅读首版（已上线）

### 变更目的与用户可见结果

- 在 English 首页新增独立的 `Book Reading` 入口。孩子可从家长发布的书架中选择一本书及刚读完的 1–3 个章节，接受 3–6 个围绕所选内容即时生成的问题。
- 提问策略混合情节回忆、因果、人物动机、推理、基于线索的预测和适度想象，不使用固定关键词简单判对错；回答需要补充时最多追加一次有针对性的温和追问。
- 孩子当前使用键盘输入回答。语音入口在上线前验证中发现供应商转写接口不可用，按确认暂时移除，避免向孩子展示无法完成的操作。
- 完成后展示理解层级和鼓励性总结。家长在 `/admin/learningcenter/reading` 可查看每次阅读的完整问题、首次回答、追问与补充回答、即时反馈、参考理解、页内证据、逐题家长备注和整体评估。
- Audio Book 与开放式自由对话模式继续保持 Pending，本版没有加入对应入口或数据结构。

### 实现与数据

- Admin 支持上传不超过 80MB 的 PDF 和可选 JPG/PNG/WebP 封面、搜索书名/作者、编辑资料、修正章节页码、发布或归档。书籍上传后默认是草稿，必须由家长核对章节后再发布。
- 章节识别依次使用 PDF 书签目录、页首 Chapter/Part 标题和当前 AI 模型的保守辅助判断；无法识别时提供整本书范围供家长修改。当前要求 PDF 自带可选择文字层，扫描图片型 PDF 会标记为需要 OCR 并阻止发布。
- 修复 OpenAI 兼容接口把有效结果包在 Markdown JSON 代码块时被误判为空的问题；公共 AI 解析层现在兼容严格 JSON、Markdown fenced JSON 和带简短说明前缀的 JSON。目录请求改为只发送目录页与候选章节页，阅读问题按章节抽取首、中、尾片段并在失败时用更短上下文重试，避免长请求导致问题无法生成。
- Reading Admin 增加“用线上模型重新识别”操作；识别失败不再静默覆盖为 `Whole Book`，而是显示明确状态并保留原章节。重新识别成功后书籍回到草稿，要求家长核对后重新发布。
- 问题生成只发送所选章节的限量文字上下文，并要求不得剧透后续章节、不得向孩子索取个人隐私。孩子端使用随机访问凭证恢复进行中的阅读，数据库仅保存其 SHA-256 哈希；参考答案、证据和家长备注不会返回孩子端。
- SQLite Schema 升级到 v3，新增 `reading_books`、`reading_chapters`、`reading_sessions`、`reading_session_questions` 四张表。PDF 与封面保存到 `data/reading-books/<book-id>/`，现有全量 `data/` 快照和持久数据清单会自动保护这些资源。
- SQLite 首次建表遇到多 worker 同时切换 WAL 的短暂锁冲突时会做有限退避重试，避免 Schema v3 首次上线时因并发启动偶发失败。
- 新增根路径和 `/learningcenter` 前缀兼容的 Reading API；回答接口当前只接受文字输入。
- 性能与上下文边界进一步收紧：目录识别只发送聚焦片段，问题生成最多使用 16,000 字符并支持 7,000 字符降级重试，每次回答限制 1,500 字符，最终汇总最多使用 20,000 字符；书籍和阅读记录列表改为批量读取，消除逐条数据库查询。

### 验证

- 全量自动测试通过：`44 passed`，覆盖 Admin 会话保护、上传/识别/发布、公开书架、随机凭证、问题与追问、文字答案、完成评估、家长报告、聚焦目录请求和兼容接口 JSON 代码块解析。
- 使用真实三页 PDF 检查书签目录与文字提取，正确得到 `Chapter One`（第 1–2 页）和 `Chapter Two`（第 3 页）。
- 使用开发环境当时配置的兼容模型 `claude-opus-4-6-medium` 对实际上传的 320 页 PDF 验证：从第 5 个 PDF 页面中的 Table of Contents 正确识别出 24 个章节，并成功基于抽样后的所选内容生成 3 个理解/发散问题；已将该书的目录更新为 24 项并转回草稿。
- Python 编译、Git 空白检查以及 Reading、Reading Admin、English、Learning Admin 四个页面的内联 JavaScript 语法检查均通过。
- 生产分支发布提交为 `5fb3574`；`update_safe.sh` 创建发布前快照 `/www/wwwroot/learningcenter/backups/releases/20260904-111842-517732`，恢复后确认 48 个词库、3457 个词条、635 条 Skills、207 份练习报告、1133 个 Todo 任务、2833 条 Todo 历史及 2 条积分流水仍在，SQLite 完整性检查为 `ok`。
- 重启 `learningcenter.service` 后服务保持 `enabled`、`active` 且近五分钟无 warning；Schema 迁移 1/2/3 均已登记，四张 Reading 表存在，`pypdf 6.16.2` 可用。公网健康、English、Reading 页面与公开书架 API 均返回 HTTP 200，Admin 页面未登录时 303 跳转登录，Admin API 返回 401。生产健康接口当前报告模型为 `gpt-5.4-nano`。

### 后续风险

- 本次变更先在独立 `devBookReading` 分支开发和验证，随后按确认合并到 `deploy/tencent-learningcenter-path`、推送远端并通过 `update_safe.sh` 发布；发布过程继续先快照并恢复服务器原有 `data/` 和 `.env`，不会用本地测试书籍覆盖线上数据。
- 扫描图片型 PDF 尚未接 OCR/Vision；正式使用中仍需继续观察不同排版书籍的目录准确度、模型费用与延迟。
- 当前配置的 OpenAI 兼容服务已验证可完成目录识别、问题生成和回答评估，但其 `/audio/transcriptions` 接口返回 HTTP 403，因此语音相关页面、接口和配置已在本次上线前暂时移除；以后接入可用的独立转写服务后再恢复。
- 当前按一次阅读生成并保存完整问题集；较长章节会对文字做首、中、尾抽样以控制上下文和费用，极长章节的细节覆盖需要通过实际书目继续校准。

## 2026-09-03：Jingsen.cc 首页与 Learning Center 视觉重构上线

### 变更目的与用户可见结果

- 将本日完成的个人首页、统一 Admin、Gallery 瀑布流、Learning Center 门户、English、Learning Todo 与 Learning Admin 视觉重构正式发布到生产环境。
- 根域名 `https://jingsen.cc/` 从宝塔默认站点页切换为新的个人主页，`/admin`、`/gallery` 与 `/baseball` 同时成为可直接访问的全站一级路径。
- `https://jingsen.cc/learningcenter/portal` 的地址和“Learning Center 课程选择入口”职责保持不变；页面内容更新为本次确认的新版视觉，现有 English、Todo 与 Admin 入口继续使用原路径。
- Chinese 与 Math 暂时展示风格一致的“正在建设中”页面；English、Todo 及其后台数据和功能继续保留。

### 发布、回档与数据保护

- 功能版本提交为 `672a363`，生产分支为 `deploy/tencent-learningcenter-path`。
- 发布前线上实际代码 `f28e946` 已建立并推送标签 `rollback-pre-redesign-20260903`，作为本次视觉重构的代码回档点。
- `update_safe.sh` 在同步代码前完成 `data/`、一致性 SQLite 和 `.env` 快照；首轮发布快照位于 `/www/wwwroot/learningcenter/backups/releases/20260903-152654-229698`。
- 原 Nginx 站点配置备份为 `/www/server/panel/vhost/nginx/jingsen.cc.conf.pre-redesign-20260903`。新增根路径与 `/static/` 反向代理，同时保留 `/learningcenter/` 前缀代理和 `/learningcenter` 到 `/learningcenter/` 的兼容跳转。
- 修正 `update_safe.sh` 的词库专项凭据：凭据现在始终记录 `library_registry.json` 与 `library_archive.json`，不再把运行后会发生正常页级变化的整个 SQLite 文件误当作词库哈希，避免发布后产生数据丢失的假告警；完整数据清单仍在迁移前验证 SQLite 原样恢复。

### 验证

- 发布前全量测试通过：`40 passed`；14 段静态页面内联脚本通过语法检查，`git diff --check` 通过。
- 安全发布脚本确认快照与恢复后的持久数据清单一致；SQLite 快照与运行库均通过 `integrity_check` 和外键检查。
- 发布后快照库与运行库的主要业务表记录数完全一致：48 个词库、3457 个词条、635 条 Skills、205 份练习报告、1128 个 Todo 任务、2818 条 Todo 历史和 2 条积分流水；词条按“词库、内容、规范化内容、顺序”计算的语义哈希一致。
- 公网逐项检查首页、Learning Center 门户、English、Chinese、Math、Todo、Gallery、Baseball、Admin、共享样式与公开 API，均返回 HTTP 200；浏览器实际检查首页、`/learningcenter/portal`、Todo 和 Admin 登录页正常渲染。
- Nginx 配置在替换前后均通过 `nginx -t`，`learningcenter.service` 保持 active，内部与公网健康接口正常。

### 后续风险

- 代码回档时需同时恢复上述 Nginx 备份，才能让根域名重新回到发布前的宝塔静态站点行为；服务器持久数据应优先使用发布快照恢复，禁止用 Git 中的数据覆盖。
- SQLite 服务启动可能在不改变词条内容和顺序的情况下重写内部自增 ID 与时间戳，因此发布后使用专项 JSON 凭据与业务记录比对验收，不使用整个运行中 SQLite 文件的 SHA-256 作为唯一判断。

## 2026-09-03：Learning Center 前后台视觉统一与 English 重构（已上线）

### 变更目的

- 统一 Learning Center 前后台的字体、文字颜色、导航和紧凑信息密度，尤其确保中文内容始终使用无衬线字体。
- 将 English 学习区从圆角玻璃拟态界面适配为与个人主页一致的编辑感设计，同时完整保留现有练习能力。
- 在 Chinese 与 Math 内容继续开发期间提供明确、统一的建设中状态页。

### 用户可见结果

- Learning Admin 六类页面统一采用 `Manrope + Noto Sans SC` 字体栈；蓝色面板中的主要数字和说明改为白色高对比文字，浅色面板继续使用黑色或深灰文字。
- “新增词库”“刷新词库”从后台页头移至四个管理模块下方的“词库操作”区域，操作层级更清晰。
- Learning Admin 首页、新建词库、词库详情、Skills、Todo 和模型选择六类页面的首行导航统一为单行 `BACK2ADMIN | Learning Center`；`BACK2ADMIN` 返回全站 Admin，`Learning Center` 返回 Learning Admin 首页。
- 模型选择页移除右上角“退出 Admin”和“保存选择”按钮；筛选栏继续保留“刷新列表”和“保存选择”，模型设置能力不受影响。
- Todo 管理的九项视图标签不再使用仅适合拉丁字符的等宽字体，改用与正文一致的 `Manrope + Noto Sans SC` 无衬线字体栈，并将字号从 10px 提升至 13px、标签高度提升至 40px。
- Learning Admin 首页、新建词库、词库详情、Skills、Todo 与模型选择的主标题在桌面端统一为 36px、移动端统一为 30px，并使用相同字重、行高与字距；移除 Todo、模型页原先单独使用的 25px 视觉差异。
- Todo 管理的今日概览、周月统计和积分统计卡移除装饰性小图标，统一改为“大字号指标名称 + 数字”的单行表达；指标名称为 17px、数字为 31px，并继续使用原有四色状态区分。
- 上述统计卡进一步改为左右两端布局：指标名称位于左下、数值位于右下，二者按卡片底边对齐，便于快速横向比较四项数据。
- English 首页及 Word Palace、Daily Word、Vocabulary Skills、MAP Test、Language Arts、Reading、Daily Reports 等现有视图共用纸张底色、黑色细边框、直角面板和蓝色/荧光黄色状态色；表单、题目、报告和加载状态也随共享主题统一。
- English 页面顶部使用 `BACK2LEARNING / 03 / LANGUAGE / ENGLISH` 三栏导航，进入子模块后自动回到页面顶部，避免切换后标题或导航被当前滚动位置裁掉。
- Chinese 与 Math 入口现在分别展示 `01 / LANGUAGE`、`02 / LOGIC` 的“正在建设中”页面，并可返回 Learning Center；原业务接口及旧页面文件保留，便于以后继续开发。

### 实现与验证

- 新增 `static/learning_front_theme.css` 与 `static/learning_construction.html`，并增加共享样式静态路由；English 业务脚本和 API 未改动。
- 本地浏览器实际检查 English 首页、Word Palace、Daily Word 和 MAP Language Arts，模块切换、技能数据加载和表单展示正常，页面无横向溢出。
- 本地浏览器逐页复核 Learning Admin 的首页、新建、详情、Skills、Todo、模型六类页面，字体栈一致且均无横向溢出；六页面包屑内容与链接目标一致，三个元素处于同一水平线；模型页头按钮数量为 0，筛选栏保存按钮仍可用。
- 全量测试通过：`40 passed`；18 段静态页面内联脚本通过语法检查，`git diff --check` 通过。
- 已随本日 Jingsen.cc 首页与 Learning Center 视觉重构正式上线。

### 后续风险

- Google Fonts 无法访问时会依次回退到系统自带的苹方、微软雅黑和 Arial，仍保持无衬线显示。
- Chinese 与 Math 暂时只展示建设中页面，重新开放练习功能时需将对应路由切回保留的原页面并按共享主题继续适配。

## 2026-09-03：Learning Center Admin 全页面紧凑主题（已上线）

### 变更目的

- 将 Learning Center 后台首页及全部子页面统一到个人主页的编辑感设计语言。
- 按反馈控制信息密度，避免超大标题、大面积卡片和过多空白，让管理操作尽量集中在首屏。

### 用户可见结果

- `/admin/learningcenter`、`new`、`library`、`skills`、`todo`、`models` 六类页面统一使用纸张底色、黑色细边框、直角组件、蓝色/荧光黄色/橙色/紫色状态色和紧凑字体层级。
- Learning Center 管理首页的四个模块入口改为紧凑彩色导航板，筛选器与词库表格直接跟随其后。
- 新建词库与词库详情缩短输入区和间距；词库详情的元信息、词条和两个保存操作可在 720px 高桌面首屏内完整显示。
- Skills 将筛选、四项统计和数据表压缩排列，桌面首屏可显示 6 行知识点。
- Todo 管理保留全部 9 个视图，缩短顶部、标签、统计卡和面板高度；模型管理使用四列紧凑模型网格。

### 实现与验证

- 新增共享样式 `static/admin_learning_theme.css`，由六个页面共同引用，并通过 `/static/admin_learning_theme.css` 提供；页面业务脚本与数据接口未改动。
- 本地浏览器逐页检查六类页面均无横向溢出；Todo 管理的今日概览、任务、日、周、月、统计、积分、科目和设置视图全部可正常切换。
- 全量测试通过：`40 passed`；17 段静态页面内联脚本通过语法检查，`git diff --check` 通过。
- 已随本日 Jingsen.cc 首页与 Learning Center 视觉重构正式上线。

## 2026-09-03：Learning Todo 编辑风格视觉预览（已上线）

### 变更目的与结果

- 按个人主页与新版 Learning Center 的设计语言，为公开 Learning Todo 页面制作一版可回退的视觉预览。
- 顶部改为 `BACK2LEARNING / 04 / RHYTHM / 日期` 三栏导航；首屏使用超大标题和蓝色几何线条。
- 今日进度与学习积分改为蓝色、荧光黄色并列信息板，任务分组与任务卡片改用直角边框、大字号标题和栏目式排版。
- 根据首轮预览反馈压缩标题区：标题与说明改为左右两栏，降低字号和留白，并将统计信息板提前到首屏完整展示。
- 桌面端任务区进一步改为“逾期 / 待完成 / 已完成”三栏看板，并缩小分组标题、卡片内边距、控件和卡片间距；820px 以下仍使用单列布局。
- 保留原有真实数据读取、Demo 数据、任务完成、取消完成、撤销、积分刷新和 Admin 管理逻辑，仅修改 `static/todo.html` 的展示层。

### 验证与风险

- 使用 `?demo=1` 在本地浏览器检查完整页面，进度与积分卡片等高、页面无横向溢出。
- 在 1280×720 视口复查压缩版首屏：标题区高度 250px，统计区位于第 356–632px，今日完成数与可用积分均完整显示在首屏内。
- 在 1280px 宽桌面视口检查任务看板，三列宽度均约 381px，逾期、待完成、已完成任务互不遮挡且无横向溢出。
- 实际操作“完成逾期任务”后数量从 `2` 变为 `1`、已完成从 `2` 变为 `3`，随后撤销恢复原值，确认核心交互未受视觉改版影响。
- 已随本日生产发布上线；如不采用此方向，仍可单独回退 Todo 页面视觉。

## 2026-09-03：二级页面视觉统一与首页滚动文案配置（已上线）

### 变更目的

- 统一 Learning Center、Gallery、Baseball 三个二级空间的导航语言和栏目编号位置。
- 让 Learning Center 与新个人主页保持同一套编辑感视觉，同时完整保留原有入口。
- 允许站长从首页管理中修改荧光滚动条文案。

### 用户可见结果

- 首页顶部品牌字样统一为 `JINGSEN.cc`，其中 `JINGSEN` 使用大写、`cc` 保持小写，蓝色圆点样式不变。
- 三个二级页面左上角统一显示 `BACK2INDEX` 并返回 `/`；顶部正中分别显示 `01 / LEARN`、`02 / SEE`、`03 / PLAY`。
- Learning Center 门户改为大字号标题、几何装饰和不对称彩色卡片网格，继续提供 Chinese、Math、English、Learning Todo 与 Admin 五个入口，Admin 密码验证流程保持不变。
- `/admin/index` 的“主页文字”区域新增“荧光滚动条文字”，保存后首页四组循环文案同步更新。
- 修复 Baseball 右侧棒球装饰覆盖 `On deck.` 标题和说明文字的问题；正文现在固定在装饰图形之上。
- 修复 Gallery 无内容状态下 `Developing.` 标题下沉笔画与说明文字重叠的问题，扩大标题行高和段落间距。

### 实现说明

- 滚动文案作为 `homepage_settings` 的 `ticker` 字段写入现有 `app_state`，旧数据缺少该字段时自动使用当前默认文案，不涉及 Schema 迁移。
- Baseball 正文建立独立前景层，装饰球固定在背景层并禁止接收指针事件。

### 验证与风险

- 全量测试通过：`40 passed`；17 段静态页面内联脚本通过语法检查，`git diff --check` 通过。
- 本地浏览器逐页检查三个二级页面：返回入口与栏目编号纵向位置一致，编号中心相对视口偏移均为 0，页面无横向溢出；Baseball 装饰不再盖住正文。
- Learning Center 门户及后续确认的 English 学习区已完成视觉适配，并随本日生产发布上线。

## 2026-09-03：Admin 信息架构重构与 Gallery 瀑布流（已上线）

### 变更目的

- 将原先以 Learning Center 词库为首页的 Admin 重构为全站统一内容管理入口。
- 按 Index、Learning Center、Gallery、Baseball 四个空间组织前后台结构。
- 让 Gallery 可以真正上传、管理并公开展示拍摄内容。

### 用户可见结果

- `/admin` 改为统一管理中枢，登录后可进入首页管理、Learning Center 管理、Gallery 管理和 Baseball 管理。
- 首页管理迁移至 `/admin/index`。
- 原 Learning Center 后台整体迁移至 `/admin/learningcenter`，继续包含词库、Skills、Learning Todo 和 AI 模型管理；具体子页面统一放在 `/admin/learningcenter/*`。
- `/admin/gallery` 支持选择照片、预览、上传发布、编辑标题/说明/地点/日期/无障碍描述，以及从公开 Gallery 中移除。
- `/gallery` 改为响应式摄影瀑布流，根据原图比例自然排列，支持懒加载和无内容状态。
- Baseball 的公开页面和 `/admin/baseball` 管理页面按要求保持为预留空白状态。
- 上一版 `/admin/homepage`、`/admin/todo` 等地址及 `/learningcenter/admin*` 继续通过 308 重定向兼容旧书签。

### 实现与数据说明

- Gallery 元数据写入现有 SQLite `app_state`，不增加数据表、不改变 Schema 版本。
- 图片使用内容哈希命名并保存到 `data/gallery-assets/`，单张支持 JPG、PNG、WebP，限制 15MB；现有全量 data 快照与清单校验会自动保护这些文件。
- 从 Gallery 移除内容只撤下元数据，原始图片文件继续保留在 data 中，便于审计和人工恢复。
- Gallery 公开读取与图片接口位于 `/api/site/gallery*`；上传、编辑、移除接口位于 `/api/admin/gallery*` 并复用现有 Admin 会话。
- 词库管理 API 与 Skills 修改接口现在也要求有效 Admin 会话，避免绕过页面登录直接修改 Learning Center 数据；Skills 的公开读取接口保持不变。

### 验证

- 新增 Gallery 服务与路由测试，覆盖上传、元数据编辑、公开读取、图片读取、移除保留原文件，以及新 Admin 路由和旧地址兼容。
- 全量测试通过：`40 passed`。
- 所有静态页面的内联 JavaScript 均通过语法检查。
- 已随本日 Jingsen.cc 首页与 Learning Center 视觉重构正式上线。

### 后续风险

- Gallery 当前保留上传原图，没有生成多尺寸缩略图；大量高分辨率照片上线后可增加服务端缩略图和响应式 `srcset`。
- Baseball 内容类型尚未确定，当前没有数据模型与编辑控件。

## 2026-09-03：Jingsen.cc 个人主页与统一 Admin 入口（已上线）

### 变更目的

- 将根域名从 Learning Center 的直接跳转升级为更具个人主页气质的入口页。
- 首期集中展示 Learning Center、Gallery、Baseball 三个栏目，并让主页主要内容与大图可由 Admin 更新。
- 将原先挂在 Learning Center 路径下的后台页面统一迁移到 `/admin`。

### 用户可见结果

- `/` 提供全新响应式个人主页，采用编辑感排版、鲜明色彩与三张栏目卡片。
- Learning Center 继续通过 `/learningcenter` 进入现有学习门户；Gallery 与 Baseball 先提供风格一致的栏目预告页。
- Learning Center 门户顶部新增 `Jingsen.cc / Index` 返回入口，方便从学习空间回到个人主页。
- `/admin/homepage` 新增首页设置，可编辑主标题、简介、图片角标、无障碍描述，以及三个栏目的名称、简介、按钮和链接。
- 支持上传 JPG、PNG、WebP 主视觉（最大 10MB），也可恢复项目内置默认图。
- `/learningcenter/admin` 及其既有子页面使用 HTTP 308 重定向至对应 `/admin` 地址；Learning Center 门户内的 Admin 入口完成验证后也跳转到 `/admin`。

### 实现与数据说明

- 首页文字配置写入现有 SQLite `app_state`，不新增表或改变 Schema 版本。
- 自定义主视觉以内容哈希命名，保存在 `data/homepage-assets/`；因此会被现有全量 data 快照、恢复和清单校验流程覆盖。
- 首页读取接口为 `/api/site/homepage`，图片接口为 `/api/site/homepage/hero`；修改、上传和恢复接口均受现有 Admin 会话保护。
- 默认主视觉由内置 imagegen 工作流生成，项目文件为 `static/assets/homepage-hero.webp`；画面以笔记本、相机与棒球对应三个首发栏目，无人物肖像和品牌标识。WebP 交付文件约 75KB，保留 1536×1024 尺寸以兼顾清晰度与首屏加载速度。

### 验证

- 新增首页服务与路由测试，覆盖默认设置、持久化修改、图片替换/恢复、Admin 鉴权、不安全链接拒绝，以及旧 Admin 路由重定向。
- 本地浏览器完成桌面端与 390px 移动端验收，无横向溢出；同时检查 Admin 登录页、编辑表单和主视觉预览。
- 已随本日生产发布上线，根域名 Nginx 代理同步调整为应用入口。

### 后续风险

- Gallery 与 Baseball 当前为首版预告页，正式内容模型及其后台管理需在后续迭代补充。
- 上线前需确认 Nginx 根域名 `/` 已反向代理到本应用，而非继续强制跳转到 `/learningcenter/`。

## 2026-09-03：建立强制更新日志制度

- 将“每次重要更新后主动补充 `CHANGELOG.md`”设为仓库级维护规则。
- 新增 `AGENTS.md`，确保以后重新进入项目时仍会加载该约定。
- 日志至少应说明变更原因、结果、关键实现或运维信息、验证结果及后续风险。
- 只维护更新日志本身时不再递归增加无意义条目。

## 2026-09-02 至 2026-09-03：服务器套餐升级与恢复

### 变更目的

腾讯云轻量应用服务器升级到通用型套餐：

- CPU：4 核。
- 内存：16GB（操作系统内显示约 15GiB）。
- SSD 系统盘：220GB。
- 峰值带宽：35Mbps。
- 月流量包：6144GB。

本次是原实例套餐升级，不是迁移或重装。公网 IP、域名解析、防火墙、登录凭据、快照、宝塔配置、Nginx 配置和 SSL 证书均保留。

### 升级后现象

- Nginx 与 HTTPS 正常，但网站及健康接口返回 `502 Bad Gateway`。
- `127.0.0.1:8088` 没有进程监听。
- 云盘设备 `/dev/vda` 已识别为 220GB，但根分区 `/dev/vda1` 仍为 40GB。
- `learningcenter.service` 持续自动重启并报 `status=203/EXEC`。
- 四个 cloud-init 阶段因解释器无执行权限而启动失败。

### 根因

1. `/etc/systemd/system/learningcenter.service` 的旧 `ExecStart` 指向已经不存在的：

   ```text
   /www/wwwroot/learningcenter/app/.venv/bin/python
   ```

2. 服务器真正可用的生产 Python 环境位于：

   ```text
   /www/server/pyporject_evn/versions/3.11.15/
   ```

3. 系统解释器 `/usr/bin/python3.11` 被异常改成 `www:www 0644`，缺少执行权限。`/usr/bin/cloud-init` 的 shebang 使用该解释器，因此 cloud-init 无法运行，系统盘也没有自动扩展。

### 已执行修复

1. 通过 RPM 元数据恢复系统 Python 的属主和权限，修复后为 `root:root 0755`。
2. 保留原 systemd unit，并增加覆盖配置：

   ```text
   /etc/systemd/system/learningcenter.service.d/runtime.conf
   ```

   当前有效配置使用 `www` 用户及两个 Gunicorn worker：

   ```ini
   [Service]
   User=www
   ExecStart=
   ExecStart=/www/server/pyporject_evn/versions/3.11.15/bin/gunicorn main:app --workers 2 --worker-class uvicorn.workers.UvicornWorker --timeout 180 --graceful-timeout 30 --bind 127.0.0.1:8088
   ```

3. 执行 `systemctl daemon-reload` 并启动 `learningcenter.service`；服务保持 `enabled` 和 `active`，可随系统启动。
4. 扩容前将原分区表保存到：

   ```text
   /root/vda-partition-table-before-expand-20260902-2358.sfdisk
   ```

5. 使用 `growpart /dev/vda 1` 将第一个分区扩展到整盘，再使用 `xfs_growfs /` 在线扩展 XFS 文件系统。
6. 清除本次启动遗留的 cloud-init failed 状态；没有强制重新运行初始化流程。

### 修复后验证

- CPU：4 核。
- 内存：15GiB，总可用约 14GiB。
- 根文件系统：XFS 220GB，检查时已用约 16GB、可用约 205GB。
- `learningcenter.service`：`enabled`、`active`。
- Gunicorn：主进程加两个 worker，监听 `127.0.0.1:8088`。
- 本地 `/health`：HTTP 200，返回 `healthy`。
- 公网首页跟随跳转后：HTTP 200。
- `/learningcenter/todo`、`/learningcenter/admin`、`/learningcenter/english`：HTTP 200。
- Nginx：正常运行。
- SSL：Let's Encrypt，覆盖 `jingsen.cc` 与 `www.jingsen.cc`，当时查得有效期至 2026-11-14。
- 持久数据结构校验通过：28 个 JSON、1 个 SQLite 数据库、42 个词库 TXT；词库、归档、Skills、Daily Reports、模型设置、Todo、积分流水均存在。
- 修复过程中没有重新部署代码，也没有覆盖线上业务数据。

### 后续排查提示

- 遇到 502 时，先检查：

  ```bash
  systemctl status learningcenter.service --no-pager -l
  ss -lntp | grep 8088
  curl -fsS http://127.0.0.1:8088/health
  ```

- 不要把 service 改回已经不存在的 `app/.venv/bin/python`。
- 若再次升配磁盘，必须同时比较 `lsblk` 与 `df -h /`；云盘容量变大不代表分区和文件系统已经同步扩展。
- `systemctl --failed` 曾显示虚拟机上的 `ipmi.service` 失败，与本项目及网站服务无关。

## 2026-09-02：GPT-5 出题延迟优化

提交：`9b8d286`、`f28e946`

- GPT-5 系列模型生成题目时增加 `reasoning_effort=minimal`，减少不必要的推理耗时。
- 非 GPT-5 模型不发送该参数，避免破坏其他兼容模型。
- 为兼容生产环境使用的旧版 OpenAI Python SDK 1.x，参数通过 `extra_body` 传递。
- 增加测试，覆盖 GPT-5 与非 GPT-5 两类请求。

## 2026-08-24：可审计的积分与连续记录修正

提交：`a3f3ff7`

- Admin Todo 新增积分修正入口，支持正数和负数调整。
- 每笔修正必须填写原因和生效日期，并写入积分流水，便于以后追溯。
- 支持保留或清除指定日期的连续完成记录，可修复误删任务造成的历史缺口。
- 可用积分公式扩展为：连续完成积分 + Reward 积分 + 人工修正 - 已支出积分。
- 增加 API、数据校验、界面和测试覆盖；部署校验明确包含 `points-ledger.json`。

## 2026-08-21：统一迁移 SQLite 与异步分批出题

提交：`11ba06c`、`6a3222d`、`04e5695`、`aa3664a`

### SQLite 统一持久化

- 运行时主数据切换到 `data/learning-center.sqlite3`，启用 WAL 模式。
- 词库、归档词库、Skills、练习报告、模型设置、Learning Todo 和积分流水统一纳入关系型数据结构。
- 旧 JSON/TXT 数据支持幂等、无损迁移，并继续作为部署备份和回滚资料保留。
- 增加 SQLite 完整性检查、外键检查、迁移脚本和旧格式导出脚本。
- `update_safe.sh` 增加 SQLite 一致性快照、迁移与部署后验证。
- Schema 版本为 v2，字段定义见 `SQLITE_DATABASE_SCHEMA.md`。

### Word Palace 异步出题

- Daily Word 的普通 `cloze` / `match` 和 Vocabulary Skills 改为后台分批生成。
- 创建任务后立即返回 `job_id`；首批 3 题完成后即可开始练习，后续题目继续生成。
- 生成任务、进度和题目保存在 SQLite `generation_jobs` 表，可由多个 Gunicorn worker 共享。
- 增加任务取消、超时、过期清理、断线恢复和前端进度展示。

当时完整测试结果：`33 passed`。

## 2026-08-10：Todo Reward、积分支出、词库归档与模型管理

提交：`7fceee4`、`665af27`、`6359fab`、`def625b`

### Todo 与 Reward

- 单次任务和重复任务模板可设置 Reward 目标与点数。
- 每个任务实例独立完成、家长确认和发放；接口保持幂等，避免重复加分。
- 增加积分支出流水，可用积分同时显示获得来源与支出去向。
- 家长端增加日期筛选、日视图确认和相关统计。

### 词库和模型

- 增加独立词库归档、查看和恢复流程；归档词库不参与出题。
- 增加 Admin 模型选择页面，可读取当前 API Key 可用模型并保存全站默认模型。
- API Key 始终保留在服务端，不下发浏览器。

### 部署安全

- 部署前强制检查活动词库与归档词库。
- 快照后执行逐字节和 SHA-256 校验。
- 完整保护词库、Skills、Daily Reports、模型设置、Todo、积分流水及 `.env`。
- 修正部署中新建数据的属主，保持 `www` 用户可写。

## 2026-07-28：Learning Todo 首次上线与安全发布流程

提交：`7ec62a6`

- 新增孩子端 `/learningcenter/todo` 和家长端 `/learningcenter/admin/todo`。
- 支持单次、每天、每周、每月任务，任务复制、科目管理、完成/取消完成、评语和统计。
- 加入 Admin 会话保护。
- 新增 `update_safe.sh`、持久数据检查、缺失数据合并和发布前完整快照。
- 确立“服务器真实 `data/` 与 `.env` 不被代码更新覆盖”的部署原则。
- 建立永久手工恢复基线：

  ```text
  /www/wwwroot/learningcenter/backups/manual-pre-todo-20260728-220002
  ```

## 2026-06-17：Daily Word 短文填空

提交：`63c51c8`

- Daily Word 增加 `Passage Cloze` 题型。
- 改进短文生成、干扰项、答题交互、批改结果和部署说明。

## 2026-05-10 至 2026-05-11：MAP、Skills、报告与安全更新脚本

提交：`4849070`、`4dc95fe`、`f2552d8`、`e2e4076`

- English Learning 拆分为 Word Palace 与 MAP Test。
- 上线 MAP Language Arts 的出题、答题、评估和报告流程。
- 建立 Skills 数据结构与管理页面，导入 Language Arts、Reading 和 Vocabulary Skills 数据。
- 上线 Vocabulary Skills 诊断练习、弱项分析和推荐练习。
- 建立统一 Daily Reports 展示。
- 创建并加强 `update_safe.sh`，形成线上数据先备份、再更新、再恢复和校验的流程。
- MAP Reading 已导入 Skills 数据，但完整出题/评估流程仍为后续项目。

## 2026-04-19：词库持久化改为服务器本地文件

提交：`b46ac0e`

- 取消当时对 PostgreSQL 的依赖，改用服务器本地文件管理词库。
- 为之后的 SQLite 统一迁移保留了清晰的本地数据边界。

## 2026-03-18：生产路径与数学入口

提交：`15ddd43`

- 应用支持部署在 `/learningcenter` URL 前缀下。
- 增加数学页面入口。
- 调整多个页面在带前缀环境下的跳转和资源路径。

## 2026-01：项目建立与语文体验完善

主要提交：`06a8bab`、`648d7af`、`53bb9b6`、`104cbf7`、`daf8393`

- 建立 Jingsen Learning Center 1.0。
- 完善语文填空、成语生成和关联词练习。
- 修复页面重定向与交互问题，形成后续多学科学习中心的基础结构。

## 当前生产运维基线

### 路径与服务

```text
应用目录     /www/wwwroot/learningcenter/app
持久数据     /www/wwwroot/learningcenter/app/data
发布快照     /www/wwwroot/learningcenter/backups/releases/<时间>
最新快照     /www/wwwroot/learningcenter/backups/latest
systemd      learningcenter.service
内部监听     127.0.0.1:8088
公网入口     https://jingsen.cc/learningcenter/
```

### 正常发布

```bash
cd /www/wwwroot/learningcenter/app
bash update_safe.sh
```

脚本成功后仍需重启或平滑重载应用进程，再完成健康检查。不要直接上传本地 `data/` 覆盖线上数据，也不要删除 `backups/releases/`。

### 发布后快速检查

```bash
systemctl is-enabled learningcenter.service
systemctl is-active learningcenter.service
curl -fsS http://127.0.0.1:8088/health
curl -I https://jingsen.cc/learningcenter/
lsblk
df -hT /
```

### 数据验证

```bash
cd /www/wwwroot/learningcenter/app
/www/server/pyporject_evn/versions/3.11.15/bin/python3 \
  scripts/validate_persistent_data.py data \
  --require-file library_registry.json \
  --require-file library_archive.json \
  --require-file learning-todo/points-ledger.json
```

更完整的部署与恢复说明见 `DeployToDo.md`、`updateNew.md`、`README.md` 和 `docs/sqlite-relational-migration-plan.md`。
