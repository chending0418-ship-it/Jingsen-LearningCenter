#!/usr/bin/env bash
set -Eeuo pipefail

# 可通过环境变量覆盖，便于测试或迁移服务器目录。
APP_DIR="${APP_DIR:-/www/wwwroot/learningcenter/app}"
BACKUP_ROOT="${BACKUP_ROOT:-/www/wwwroot/learningcenter/backups}"
BRANCH="${BRANCH:-deploy/tencent-learningcenter-path}"
EXPECTED_COMMIT="${EXPECTED_COMMIT:-}"
PYTHON_BIN="${PYTHON_BIN:-/www/server/pyporject_evn/versions/3.11.15/bin/python3}"
RUN_AS_USER="${RUN_AS_USER:-www}"
RUN_AS_GROUP="${RUN_AS_GROUP:-$RUN_AS_USER}"
HEALTH_URL="${HEALTH_URL:-http://127.0.0.1:8088/health}"
SKIP_DEPENDENCY_INSTALL="${SKIP_DEPENDENCY_INSTALL:-0}"
SKIP_HEALTH_CHECK="${SKIP_HEALTH_CHECK:-0}"
INITIALIZE_LIBRARY_ARCHIVE_IF_MISSING="${INITIALIZE_LIBRARY_ARCHIVE_IF_MISSING:-0}"
SQLITE_DB_RELATIVE="${SQLITE_DB_RELATIVE:-learning-center.sqlite3}"

DEPLOY_STAMP="$(date +%Y%m%d-%H%M%S)-$$"
SNAPSHOT_DIR="$BACKUP_ROOT/releases/$DEPLOY_STAMP"
DATA_SNAPSHOT="$SNAPSHOT_DIR/data"
ENV_SNAPSHOT="$SNAPSHOT_DIR/app.env"
LOG_SNAPSHOT="$SNAPSHOT_DIR/server.log"
SERVER_LOG_SAVED=0
DATA_MANIFEST="$SNAPSHOT_DIR/data-manifest.json"
LIBRARY_DATA_RECEIPT="$SNAPSHOT_DIR/library-data-backup.json"
LATEST_LINK="$BACKUP_ROOT/latest"
CODE_DATA_TEMP=""
CRITICAL_LIBRARY_FILES=("library_registry.json" "library_archive.json")

log() {
  echo "[update_safe] $*"
}

fail() {
  echo "[update_safe] 错误：$*" >&2
  exit 1
}

cleanup() {
  if [ -n "$CODE_DATA_TEMP" ] && [ -d "$CODE_DATA_TEMP" ]; then
    rm -rf "$CODE_DATA_TEMP"
  fi
}
trap cleanup EXIT

run_git() {
  if [ "$(id -un)" = "$RUN_AS_USER" ]; then
    git -C "$APP_DIR" "$@"
  elif command -v sudo >/dev/null 2>&1; then
    sudo -u "$RUN_AS_USER" -H git -C "$APP_DIR" "$@"
  else
    su -s /bin/bash "$RUN_AS_USER" -c "git -C '$APP_DIR' $*"
  fi
}

require_critical_library_files() {
  local root="$1"
  local label="$2"
  local relative
  for relative in "${CRITICAL_LIBRARY_FILES[@]}"; do
    [ -f "$root/$relative" ] || fail "$label 缺少关键词库数据: $root/$relative"
  done
}

initialize_library_archive_if_requested() {
  local archive_path="$APP_DIR/data/library_archive.json"
  if [ -f "$archive_path" ]; then
    return
  fi
  if [ "$INITIALIZE_LIBRARY_ARCHIVE_IF_MISSING" != "1" ]; then
    fail "缺少 ${archive_path}。若确认这是词库归档功能首次上线且从未产生归档数据，请仅本次使用 INITIALIZE_LIBRARY_ARCHIVE_IF_MISSING=1；否则应先从备份恢复。"
  fi
  "$PYTHON_BIN" - "$archive_path" <<'PY'
import json
import os
import sys
import tempfile
from pathlib import Path

target = Path(sys.argv[1])
target.parent.mkdir(parents=True, exist_ok=True)
descriptor, temporary_name = tempfile.mkstemp(prefix=".library-archive-init-", suffix=".json", dir=target.parent)
try:
    with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
        json.dump({"version": 1, "libraries": []}, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temporary_name, target)
finally:
    if os.path.exists(temporary_name):
        os.unlink(temporary_name)
PY
  log "已按首次上线选项初始化空归档文件: $archive_path"
}

write_library_backup_receipt() {
  "$PYTHON_BIN" - "$DATA_SNAPSHOT" "$LIBRARY_DATA_RECEIPT" <<'PY'
import hashlib
import json
import sys
from pathlib import Path

root = Path(sys.argv[1])
receipt_path = Path(sys.argv[2])
files = []
# This receipt protects the two human-recoverable library sources specifically.
# The full manifest already covers SQLite before migrations run, while opening the
# database may legitimately change SQLite's file-level checksum after deployment.
candidates = ["library_registry.json", "library_archive.json"]
for relative in candidates:
    path = root / relative
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    files.append({"path": relative, "size": path.stat().st_size, "sha256": digest})
receipt_path.write_text(
    json.dumps({"version": 1, "root": "data", "files": files}, ensure_ascii=False, indent=2) + "\n",
    encoding="utf-8",
)
PY
}

snapshot_sqlite_database() {
  local source="$APP_DIR/data/$SQLITE_DB_RELATIVE"
  local target="$DATA_SNAPSHOT/$SQLITE_DB_RELATIVE"
  if [ ! -f "$source" ]; then
    return 0
  fi
  "$PYTHON_BIN" - "$source" "$target" <<'PY'
import sqlite3
import sys
from pathlib import Path
source, target = map(Path, sys.argv[1:])
target.unlink(missing_ok=True)
with sqlite3.connect(source) as source_db, sqlite3.connect(target) as target_db:
    source_db.backup(target_db)
    assert target_db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
for suffix in ("-wal", "-shm"):
    Path(str(target) + suffix).unlink(missing_ok=True)
PY
  log "已创建一致性 SQLite 快照: $target"
}

# 首次取消跟踪时 reset --hard 会移除旧版 server.log，.gitignore 无法保护它。
# 停写后在仓库外留存独立副本。再次部署时原日志通常还在，原位核对，不截断。
protect_server_log() {
  "$PYTHON_BIN" - "$1" "$2" <<'PY'
import os
import shutil
import stat
import sys
import tempfile
from pathlib import Path

source, target = map(Path, sys.argv[1:])

def open_log(path):
    if not stat.S_ISREG(path.lstat().st_mode):
        raise SystemExit(f"拒绝处理符号链接或非普通文件: {path}")
    return os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb")

def verify(original, copy):
    original.seek(0)
    copy.seek(0)
    for block in iter(lambda: original.read(1024 * 1024), b""):
        if copy.read(len(block)) != block:
            raise SystemExit("server.log 内容不一致，停止更新")
    if copy.read(1):
        raise SystemExit("server.log 长度不一致，停止更新")

with open_log(source) as original:
    if os.path.lexists(target):
        with open_log(target) as current:
            verify(original, current)
            os.fchmod(current.fileno(), 0o600)
    else:
        with tempfile.NamedTemporaryFile(dir=target.parent) as temporary:
            shutil.copyfileobj(original, temporary)
            temporary.flush()
            os.fsync(temporary.fileno())
            verify(original, temporary)
            # 只在目标仍不存在时发布已核验的 0600 文件，绝不跟随或覆盖链接。
            os.link(temporary.name, target)
PY
}

log "开始安全更新：代码与服务器数据分离"
[ -d "$APP_DIR" ] || fail "项目目录不存在: $APP_DIR"
[ -d "$APP_DIR/.git" ] || fail "$APP_DIR 不是 Git 项目"
[ -x "$PYTHON_BIN" ] || fail "Python 不可执行: $PYTHON_BIN"

if [ -n "$EXPECTED_COMMIT" ] && ! [[ "$EXPECTED_COMMIT" =~ ^[0-9a-f]{40}$ ]]; then
  fail "EXPECTED_COMMIT 必须是完整的 40 位小写提交 SHA"
fi

cd "$APP_DIR"
mkdir -p "$BACKUP_ROOT/releases"
mkdir -m 700 "$SNAPSHOT_DIR"

# 归档功能首次上线时允许显式创建空文件；之后缺失必须视为数据事故并停止部署。
if [ ! -f "data/$SQLITE_DB_RELATIVE" ]; then
  [ -f "data/library_registry.json" ] || fail "缺少活动词库注册文件: $APP_DIR/data/library_registry.json"
  initialize_library_archive_if_requested
  require_critical_library_files "$APP_DIR/data" "发布前检查"
fi

# 1. 发布前对整个 data 做不可覆盖的版本化快照。
if [ -d "data" ]; then
  cp -a "data" "$DATA_SNAPSHOT"
  log "已快照全部服务器数据: $DATA_SNAPSHOT"
else
  mkdir -p "$DATA_SNAPSHOT"
  log "当前没有 data，已记录空数据快照"
fi

snapshot_sqlite_database

if [ ! -f "$DATA_SNAPSHOT/$SQLITE_DB_RELATIVE" ]; then
  require_critical_library_files "$DATA_SNAPSHOT" "发布前快照"
fi
write_library_backup_receipt
log "词库专项 SHA-256 备份凭据: $LIBRARY_DATA_RECEIPT"

if [ -f ".env" ]; then
  cp -a ".env" "$ENV_SNAPSHOT"
  chmod 600 "$ENV_SNAPSHOT"
  log "已快照 .env"
fi

if [ -e server.log ] || [ -L server.log ]; then
  protect_server_log "$APP_DIR/server.log" "$LOG_SNAPSHOT"
  SERVER_LOG_SAVED=1
  log "已在发布快照中备份并核验 server.log"
fi

if [ -f "scripts/validate_persistent_data.py" ]; then
  "$PYTHON_BIN" scripts/validate_persistent_data.py "$DATA_SNAPSHOT" --manifest-out "$DATA_MANIFEST"
else
  # 首次升级到新部署方案时，至少先验证所有 JSON 可解析。
  "$PYTHON_BIN" - "$DATA_SNAPSHOT" "$DATA_MANIFEST" <<'PY'
import hashlib
import json
import sys
from pathlib import Path

root = Path(sys.argv[1])
manifest_path = Path(sys.argv[2])
files = []
for path in sorted(item for item in root.rglob("*") if item.is_file()):
    relative = path.relative_to(root).as_posix()
    if path.suffix == ".json":
        with path.open("r", encoding="utf-8") as handle:
            json.load(handle)
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    files.append({"path": relative, "size": path.stat().st_size, "sha256": digest})
manifest_path.write_text(
    json.dumps({"version": 1, "root": "data", "files": files}, ensure_ascii=False, indent=2) + "\n",
    encoding="utf-8",
)
PY
fi

ln -sfn "$SNAPSHOT_DIR" "$LATEST_LINK"
log "最新快照链接: $LATEST_LINK"

# 2. 同步代码。真实数据已在 APP_DIR 外部完成快照。
log "同步远端分支: $BRANCH"
# 远端分支不存在时直接失败，不能沿用上一次 fetch 留下的跟踪引用。
run_git fetch origin "refs/heads/$BRANCH:refs/remotes/origin/$BRANCH"
if [ "$SERVER_LOG_SAVED" = 1 ]; then
  # fetch 期间若有追加或轮转，不能用旧快照覆盖更新的日志。
  protect_server_log "$APP_DIR/server.log" "$LOG_SNAPSHOT"
elif [ -e server.log ] || [ -L server.log ]; then
  fail "备份后出现新的 server.log，请确认已停写"
fi
# 固定本次核验的提交，避免其他 fetch 在 checkout 后推进远端跟踪引用。
TARGET_COMMIT="$(run_git rev-parse --verify "refs/remotes/origin/$BRANCH^{commit}")"
if [ -n "$EXPECTED_COMMIT" ] && [ "$TARGET_COMMIT" != "$EXPECTED_COMMIT" ]; then
  fail "远端 $BRANCH 为 $TARGET_COMMIT，与 EXPECTED_COMMIT=$EXPECTED_COMMIT 不符，停止更新"
fi
log "本次发布提交: $TARGET_COMMIT"
run_git checkout "$BRANCH"
run_git reset --hard "$TARGET_COMMIT"
[ "$(run_git rev-parse --verify HEAD)" = "$TARGET_COMMIT" ] || fail "更新后的 HEAD 与核验提交不符"

# 暂存新代码版本自带的数据种子，恢复真实数据后只补缺，不覆盖。
CODE_DATA_TEMP="$(mktemp -d "$BACKUP_ROOT/.code-data.XXXXXX")"
if [ -d "data" ]; then
  cp -a "data/." "$CODE_DATA_TEMP/"
fi

run_git clean -fd -e .env -e server.log

# 3. 原样恢复发布前的整个 data；词库、Skills、Reports、Todo 一起恢复。
rm -rf "$APP_DIR/data"
cp -a "$DATA_SNAPSHOT" "$APP_DIR/data"
log "已恢复发布前服务器 data"

# 新版本新增的种子文件只在服务器数据中不存在时补入。
if [ -d "$CODE_DATA_TEMP" ]; then
  "$PYTHON_BIN" scripts/merge_missing_data.py "$CODE_DATA_TEMP" "$APP_DIR/data"
fi

if [ -f "$ENV_SNAPSHOT" ]; then
  cp -a "$ENV_SNAPSHOT" "$APP_DIR/.env"
  log "已恢复 .env"
fi

if [ "$SERVER_LOG_SAVED" = 1 ]; then
  protect_server_log "$LOG_SNAPSHOT" "$APP_DIR/server.log"
  log "已保留并核验 server.log"
fi

# 4. 清单校验保证发布前已有的每个数据文件都还在且内容未变化。
"$PYTHON_BIN" scripts/validate_persistent_data.py \
  "$APP_DIR/data" \
  --verify-manifest "$DATA_MANIFEST" \
  --verify-manifest "$LIBRARY_DATA_RECEIPT"
log "持久数据清单验证通过"

chown -R "$RUN_AS_USER:$RUN_AS_GROUP" "$APP_DIR"

if [ "$SKIP_DEPENDENCY_INSTALL" != "1" ]; then
  log "安装/更新依赖"
  "$PYTHON_BIN" -m pip install -r requirements.txt
else
  log "已按配置跳过依赖安装"
fi

# 显式执行 SQLite 结构升级和首次旧数据导入，再单独核实应用导入与 Todo 存储。
log "执行 SQLite 结构升级与旧数据迁移检查"
"$PYTHON_BIN" scripts/migrate_to_sqlite.py --require-safe-import

log "执行应用导入和 Todo 存储校验"
"$PYTHON_BIN" -c "from main import app; from services.learning_todo_service import get_learning_todo_service; get_learning_todo_service().validate_storage(); print(app.title)"
# 上面的导入可能创建新版新增的数据文件；再次统一归属，确保 Gunicorn 的 www
# worker 可以立即读取和后续原子写入。
chown -R "$RUN_AS_USER:$RUN_AS_GROUP" "$APP_DIR"
log "已校正应用导入后新增文件的归属"
"$PYTHON_BIN" scripts/validate_persistent_data.py \
  "$APP_DIR/data" \
  --require-file "$SQLITE_DB_RELATIVE"

# 这里检查当前进程是否仍可用；代码更新后仍需在宝塔重启 Python 项目。
if [ "$SKIP_HEALTH_CHECK" != "1" ]; then
  log "检查当前服务健康状态"
  curl -fsS "$HEALTH_URL"
  echo
else
  log "已按配置跳过当前进程健康检查"
fi

log "安全更新完成，快照保留在: $SNAPSHOT_DIR"
log "请在宝塔重启 Python 项目，然后再次运行健康检查和页面验收。"
