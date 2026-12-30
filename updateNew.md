# Jingsen Learning Center 线上安全更新

## 发布前必须完成 PR

1. 从最新 `origin/deploy/tencent-learningcenter-path` 新建 `codex/` 工作分支，完成实现、验证和 `CHANGELOG.md` 更新。
2. 仅推送工作分支，创建 base 为 `deploy/tencent-learningcenter-path` 的 PR。禁止直接推送、强推生产分支或通过本地合并后推送绕过 PR。`main` 暂不调整。
3. PR 审核并在 GitHub 合并后，记录 PR URL、合并后的提交 SHA、验证结果、迁移影响及回退方案。未合并的功能分支不得部署。
4. 合并和部署分别授权。核对获准发布的完整合并 SHA、GitHub PR 和远端发布分支末端，三者必须对应同一批变更。若其间又合入其他 PR，先核对新增范围并重新确认待发布版本。
5. 按下文停写、备份、迁移、核对和重启。记录实际上线 SHA、快照、验收结果和回退安排，另建工作分支通过 PR 回写发布记录。

`update_safe.sh` 不会自行查询 GitHub 审批。传入 `EXPECTED_COMMIT` 可校验远端提交，不能代替前面的授权和 PR 核对。GitHub 服务端分支保护需另行配置和验证。

**首次取消跟踪 `server.log` 时必须先使用已合并版本的新版脚本。** 旧脚本执行 Git 同步时可能删除仍被跟踪的运行日志，新增的忽略规则无法阻止这一步。按下文从获准的 SHA 提取脚本，在仓库外执行。不要先更新工作区、直接拉取后重启，或用本地 `data/` 和 `.env` 覆盖服务器。

## 服务器约定

| 项目 | 默认位置或取值 |
| --- | --- |
| 应用目录 | `/www/wwwroot/learningcenter/app` |
| 持久数据 | `/www/wwwroot/learningcenter/app/data` |
| 发布快照 | `/www/wwwroot/learningcenter/backups/releases/<时间戳-PID>` |
| 最新快照软链接 | `/www/wwwroot/learningcenter/backups/latest` |
| 部署分支 | `deploy/tencent-learningcenter-path` |
| 内部服务 | `http://127.0.0.1:8088` |
| 公网入口 | `https://jingsen.cc/learningcenter/` |

## 永久保留的手工基线

Learning Todo 首次上线前的永久恢复基线存放在下列目录，自动部署脚本不得覆盖、移动或清理它。

```text
/www/wwwroot/learningcenter/backups/manual-pre-todo-20260728-220002
```

对应上线提交为 `7ec62a6`。未来的自动清理只能作用于明确标记的自动快照，
所有 `manual-*` 目录必须永久排除。

## 发布前确认真实数据范围

- 默认主库为 `data/learning-center.sqlite3`。版本和表数见 [SQLite 数据库结构说明](SQLITE_DATABASE_SCHEMA.md)。实时词库及归档、Skills、练习报告、模型设置、Todo 与积分、阅读与数学记录、MAP 进度、配对词库、动词错答和学习对话等均需保护。另核对家庭会议库 `data/family-meetings.sqlite3`、阅读资源、相册文件及 Todo 内部备份。
- 旧词库注册表 `library_registry.json`、归档 `library_archive.json`、词条 TXT、Skills JSON、`report_history.json`、`model-settings.json` 和 `learning-todo/` 中的旧文件是迁移来源或历史资料。保留全部文件，不能用它们推断 SQLite 中的最新作答、词条或积分。
- 核对运行进程、迁移命令和服务器 `.env` 的实际路径。脚本按 `APP_DIR/data/` 和 `SQLITE_DB_RELATIVE` 备份主库，应用另读 `SQLITE_DATABASE_PATH`。若有覆盖，确认指向同一主库。外置主库、`FAMILYMEETING_DATABASE_PATH`、`TODO_DATA_DIR`、资源目录和符号链接指向的外部内容需另行备份和验证。默认流程不保证覆盖这些位置，路径不符时先停止并调整方案，不要让脚本新建空库替代在用库。
- 记录当前服务器代码 SHA，保留回退用的代码和配置。核对 Git 工作区及未跟踪文件。同步会执行硬重置和清理，先将 `data/`、`.env`、`server.log` 之外需要保留的本机文件另存到仓库外。不要把日志、密钥、环境文件或数据库提交到 Git。

### 快照和校验顺序

1. 脚本在 `backups/releases/<时间戳-PID>/` 新建独立目录（0700），复制整个 `data/`。主库存在时使用 SQLite backup API 重做一致性副本并核对完整性。其他数据库依赖停写期间的完整目录副本。
2. 生成全量 `data-manifest.json` 和词库专项 `library-data-backup.json`。专项清单只覆盖两个词库 JSON 的路径、大小及 SHA-256。现有 `.env` 保存为 `app.env`。现有 `server.log` 在同步前逐字节核对，备份和恢复的日志权限均为 0600。日志为符号链接、非普通文件或抓取期间发生变化时，停止更新并排查。
3. 同步代码后，恢复发布前的整个 `data/`，只补入服务器原先缺失的种子文件。恢复 `.env`，如日志已被 Git 移除则恢复原内容，仍在则原位核对。**在迁移前**核对全量清单和词库专项清单。全量清单排除 Todo 锁文件和 SQLite WAL/SHM 辅助文件。
4. 显式执行 `scripts/migrate_to_sqlite.py --require-safe-import`，再导入应用并执行 Todo 存储检查。最后核对主库文件存在、JSON 可读、SQLite 完整性和外键。迁移可能改变数据库文件字节，迁移后按业务记录核对，不能要求整个数据库文件哈希始终不变。

### 归档功能首次初始化

仅在**尚无 SQLite 主库且确认从未产生归档**的首次迁移中，经核对后才可使用单独的首次导入流程，调用新版脚本时一次性增加 `INITIALIZE_LIBRARY_ARCHIVE_IF_MISSING=1`，原子创建空归档并备份两个 JSON。已有库或曾经归档的站点若文件缺失，应先排查并恢复正确的历史文件，禁止创建空文件跳过校验。

## 正式更新步骤

### 1. 停写并核对待发布提交

确认没有进行中的出题、对话和其他写入，暂停入口及后台任务，在宝塔停止 Python 项目和相关写进程，包括写入或轮转 `server.log` 的进程。保持停写直至数据核对完成。不要将发布命令的输出重定向到该日志。

以下命令用于已获部署授权、使用默认目录且已有 SQLite 主库的服务器。在 Bash 中设置 `EXPECTED_COMMIT` 为已核对的 40 位合并 SHA。使用有权管理应用及私有快照的账号执行，Git 操作沿用仓库所有者 `www`。

```bash
(
  set -Eeuo pipefail
  : "${EXPECTED_COMMIT:?请先设置获准发布的完整合并 SHA}"
  [[ "$EXPECTED_COMMIT" =~ ^[0-9a-f]{40}$ ]]
  APP_DIR=/www/wwwroot/learningcenter/app
  BACKUP_ROOT=/www/wwwroot/learningcenter/backups
  BRANCH=deploy/tencent-learningcenter-path
  release_git() { sudo -u www -H git -C "$APP_DIR" "$@"; }
  test -s "$APP_DIR/data/learning-center.sqlite3"
  release_git fetch origin "refs/heads/$BRANCH:refs/remotes/origin/$BRANCH"
  test "$(release_git rev-parse "origin/$BRANCH")" = "$EXPECTED_COMMIT"
  echo "发布前代码 $(release_git rev-parse HEAD)"

  SCRIPT="$(mktemp /tmp/learningcenter-update-safe.XXXXXXXX)"
  trap 'rm -f -- "$SCRIPT"' EXIT
  release_git show "$EXPECTED_COMMIT:update_safe.sh" > "$SCRIPT"
  bash -n "$SCRIPT"
  APP_DIR="$APP_DIR" BACKUP_ROOT="$BACKUP_ROOT" BRANCH="$BRANCH" \
    EXPECTED_COMMIT="$EXPECTED_COMMIT" SKIP_HEALTH_CHECK=1 bash "$SCRIPT"
  test "$(release_git rev-parse HEAD)" = "$EXPECTED_COMMIT"
  echo "核对本次快照 $(readlink -f "$BACKUP_ROOT/latest")"
)
```

脚本内部再次抓取并核对 `EXPECTED_COMMIT`。任何命令失败均保持停写，先检查输出和实际快照。此时 `SKIP_HEALTH_CHECK=1` 仅跳过已停服进程的检查，重启后的健康检查仍须执行。

### 2. 核对迁移状态和业务数据

查看输出中的 `status` 与 `todo_status`。主数据和 Todo 分别识别 `app_state` 的 `legacy_migrated:` 和 `todo_legacy_migrated:` 标记。路径用于追溯，已完成的部分搬迁后也不会自动重新导入。保留原标记、`data_migration_sources` 和 `schema_migrations`。

| 结果 | 处理 |
| --- | --- |
| `already_migrated` | 已有迁移记录，跳过对应旧数据导入，仍需核对业务数据。 |
| `imported` | 确认确实属于首次导入，或原目录中尚未完成且目标为空的部分。已在用的完整库若出现意外导入，保持停写并复核。 |
| `protected_existing_data` | 标记异常、存在未能归属的旧回执，或缺少标记但已有记录。暂停并核查来源、目标表与历史备份。 |
| `protected_relocated` | 迁移记录不完整且现有路径证据不匹配，暂停并核查原目录和快照。 |

两个 `protected_*` 状态都会跳过有风险的导入。发布脚本使用严格模式，遇到保护状态以非零状态退出，不能继续重启。常规应用启动只告警并跳过该导入。不要清除、伪造或改写标记来强行重跑迁移。

确认脚本输出的快照与本次发布对应，核对 `integrity_check` 为 `ok`、`foreign_key_violations` 为 0。以本次快照为基准复核服务器配置和旧词库来源。下方示例沿用默认路径。

```bash
(
  set -Eeuo pipefail
  cd /www/wwwroot/learningcenter/app
  SNAPSHOT="$(readlink -f /www/wwwroot/learningcenter/backups/latest)"
  if [ -f "$SNAPSHOT/app.env" ]; then cmp -s "$SNAPSHOT/app.env" .env; fi
  if [ -f "$SNAPSHOT/server.log" ]; then cmp -s "$SNAPSHOT/server.log" server.log; fi
  /www/server/pyporject_evn/versions/3.11.15/bin/python3 \
    scripts/validate_persistent_data.py data \
    --verify-manifest "$SNAPSHOT/library-data-backup.json" \
    --require-file learning-center.sqlite3 \
    --require-file library_registry.json \
    --require-file library_archive.json
)
```

**重启前按主键逐行比对快照与迁移后的库。** 本次 v14 到 v14 的正常重复启动应保留业务行。重点核对活动和归档词库的 ID、词条 ID、正文、规范化内容、顺序、时间戳及 `sqlite_sequence`。核对 Todo 任务与历史、积分流水、练习报告、错题记录、MAP 进度、题库、阅读记录、聊天记录和家庭会议库。仅核对行数无法发现等量覆盖。对有计划的变更按 PR 核定差异，其余差异须先查清。对外只记录验证结论和必要统计。

### 3. 重启和验收

在宝塔 Python 项目管理器中启动 `app`，确认新 worker 正常。核对服务器 HEAD 仍为获准 SHA，检查以下两个健康接口的 `status` 均为 `healthy`，并确认公网入口跳转后能正常加载。

```bash
curl -fsS http://127.0.0.1:8088/health
curl -fsS https://jingsen.cc/learningcenter/health
curl -fsSL -o /dev/null https://jingsen.cc/learningcenter/
```

- 验收后台登录、活动及归档词库、Skills、Daily Reports、Todo 任务与历史、科目、评语和积分。核对孩子端题库、进度及错题显示范围。写入、答题、任务完成和撤销用隔离副本验证，避免污染真实记录。
- 检查启动日志和数据有无异常，全部通过后恢复流量，记录合并 SHA、快照位置和验收结果。健康异常先保持入口暂停并检查日志，避免反复重启。

## 失败处理与回退

- 失败后不要反复执行更新命令、清空数据或删除快照。记录失败阶段，核对本次快照目录。失败时 `latest` 可能仍指向上一次发布。JSON 损坏先保存原文件，再从已验证的正确快照恢复。
- **代码回退**通过独立 PR 撤销对应改动，保留最新业务库、配置、历史标记与日志。旧版按绝对路径判断是否导入，搬迁过或缺标记的库可能再次被旧文件覆盖。应先用隔离副本验证旧版对真实路径和标记的判断。无法证明安全时保留迁移保护修复，单独回退其他代码。不要直接用旧脚本更新或将旧代码指向现库试跑。
- **数据恢复**仅用于确认数据损坏且已核定恢复范围时。先停写并保全现状，核对具体快照，逐项确认快照后产生的真实记录已有保全和补回方案。优先恢复所需内容，不能为回退代码直接还原旧库。

### 经确认的完整数据快照恢复

以下示例仅用于默认目录和已核准的全量恢复。设置 `SNAPSHOT` 为具体发布快照的绝对路径，先核对清单和数据库，再移动当前目录。配置与日志另存现状，不自动回退口令、会话设置或日志。外置数据按对应恢复方案处理。

```bash
(
  set -Eeuo pipefail
  APP_DIR=/www/wwwroot/learningcenter/app
  BACKUP_ROOT=/www/wwwroot/learningcenter/backups
  : "${SNAPSHOT:?请指定核准恢复的发布快照绝对路径}"
  test "$(dirname "$(realpath "$SNAPSHOT")")" = "$BACKUP_ROOT/releases"
  PYTHON_BIN=/www/server/pyporject_evn/versions/3.11.15/bin/python3
  cd "$APP_DIR"
  verify_snapshot() {
    "$PYTHON_BIN" scripts/validate_persistent_data.py "$1" \
      --verify-manifest "$SNAPSHOT/data-manifest.json" \
      --verify-manifest "$SNAPSHOT/library-data-backup.json" \
      --require-file learning-center.sqlite3 \
      --require-file library_registry.json \
      --require-file library_archive.json
  }
  verify_snapshot "$SNAPSHOT/data"
  RECOVERY="$(mktemp -d "$BACKUP_ROOT/manual-recovery-XXXXXXXX")"
  if [ -f .env ]; then cp -a .env "$RECOVERY/app.env"; fi
  if [ -f server.log ]; then cp -a server.log "$RECOVERY/server.log"; fi
  mv data "$RECOVERY/data-before-restore"
  cp -a "$SNAPSHOT/data" data
  chown -R www:www data
  verify_snapshot data
)
```

保留 `manual-recovery-*` 中的原始数据。按前述流程复查标记、迁移前后差异、服务和业务页面后再开放写入。

## 环境变量

以下仅为占位示例。沿用服务器私有配置，禁止把真实值写入代码、日志、PR 或发布记录。

```env
OPENAI_API_KEY=<服务器已有密钥>
OPENAI_BASE_URL=<服务器已有网关地址>
MODEL_NAME=<默认模型>
MODEL_LIST_TIMEOUT=15
PORT=8088

ADMIN_PASSWORD=<独立强口令>
ADMIN_SESSION_SECRET=<长随机字符串>
ADMIN_SESSION_HOURS=12
ADMIN_COOKIE_SECURE=1

TODO_TIMEZONE=Asia/Shanghai
```

`OPENAI_BASE_URL` 可使用网关地址或带 `/v1` 的地址。未保存后台模型选择时使用 `MODEL_NAME`，默认配置下已保存的模型选择位于 SQLite 的 `model_settings` 表。

`TODO_DATA_DIR` 默认指向 `data/learning-todo/`，不要与词库或 Skills 目录混用。对话口令等其他私有配置同样沿用服务器现值。
