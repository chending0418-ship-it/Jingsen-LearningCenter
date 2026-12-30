import getpass
import grp
import json
import os
import shutil
import sqlite3
import stat
import subprocess
import sys
from contextlib import closing
from pathlib import Path

import pytest


SCRIPT_PATH = Path(__file__).resolve().parents[1] / "update_safe.sh"


def _deployment_env(app_dir: Path, backup_root: Path) -> dict[str, str]:
    return {
        "PATH": os.environ["PATH"],
        "HOME": str(app_dir.parent),
        "GIT_ALLOW_PROTOCOL": "file",
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": os.devnull,
        "PYTHONDONTWRITEBYTECODE": "1",
        "APP_DIR": str(app_dir),
        "BACKUP_ROOT": str(backup_root),
        "PYTHON_BIN": sys.executable,
        "RUN_AS_USER": getpass.getuser(),
        "RUN_AS_GROUP": grp.getgrgid(os.getgid()).gr_name,
        "SKIP_DEPENDENCY_INSTALL": "1",
        "SKIP_HEALTH_CHECK": "1",
    }


def _minimal_app(tmp_path: Path) -> tuple[Path, Path]:
    app_dir = tmp_path / "app"
    backup_root = tmp_path / "backups"
    (app_dir / ".git").mkdir(parents=True)
    (app_dir / "data").mkdir()
    (app_dir / "data" / "library_registry.json").write_text(
        json.dumps({"version": 1, "libraries": []}),
        encoding="utf-8",
    )
    return app_dir, backup_root


def test_update_safe_stops_before_git_when_archive_is_missing(tmp_path):
    app_dir, backup_root = _minimal_app(tmp_path)

    result = subprocess.run(
        ["bash", str(SCRIPT_PATH)],
        env=_deployment_env(app_dir, backup_root),
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode != 0
    assert "library_archive.json" in result.stderr
    assert "INITIALIZE_LIBRARY_ARCHIVE_IF_MISSING=1" in result.stderr
    assert not (app_dir / "data" / "library_archive.json").exists()


def test_first_archive_initialization_is_backed_up_before_git_sync(tmp_path):
    app_dir, backup_root = _minimal_app(tmp_path)
    environment = _deployment_env(app_dir, backup_root)
    environment["INITIALIZE_LIBRARY_ARCHIVE_IF_MISSING"] = "1"

    result = subprocess.run(
        ["bash", str(SCRIPT_PATH)],
        env=environment,
        capture_output=True,
        text=True,
        check=False,
    )

    # 这个最小测试仓库没有真实 Git 元数据，脚本应在完成快照后停在 fetch。
    assert result.returncode != 0
    archive_payload = json.loads(
        (app_dir / "data" / "library_archive.json").read_text(encoding="utf-8")
    )
    assert archive_payload == {"version": 1, "libraries": []}

    releases = list((backup_root / "releases").iterdir())
    assert len(releases) == 1
    snapshot = releases[0]
    assert (snapshot / "data" / "library_registry.json").is_file()
    assert (snapshot / "data" / "library_archive.json").is_file()
    receipt = json.loads((snapshot / "library-data-backup.json").read_text(encoding="utf-8"))
    assert {item["path"] for item in receipt["files"]} == {
        "library_registry.json",
        "library_archive.json",
    }


@pytest.mark.parametrize("dangling", [False, True])
def test_server_log_symlink_blocks_update_before_git(tmp_path, dangling):
    app, backups = _minimal_app(tmp_path)
    (app / "data/library_archive.json").write_text("{}")
    outside = tmp_path / "outside"
    if not dangling:
        outside.write_bytes(b"private fixture")
    (app / "server.log").symlink_to(outside)

    result = subprocess.run(
        ["bash", str(SCRIPT_PATH)], env=_deployment_env(app, backups),
        capture_output=True, text=True, check=False,
    )
    assert result.returncode != 0
    assert "server.log" in result.stderr and "同步远端分支" not in result.stdout
    assert not (backups / "latest").is_symlink()
    assert not list(backups.glob("releases/*/server.log"))
    assert (app / "server.log").is_symlink()
    if dangling:
        assert not outside.exists()
    else:
        assert outside.read_bytes() == b"private fixture"


def test_server_log_changed_during_fetch_stops_before_checkout(tmp_path):
    app, backups = _minimal_app(tmp_path)
    (app / "data/library_archive.json").write_text("{}")
    (app / "server.log").write_bytes(b"initial")
    # Simulate a worker writing during the fetch, before the first destructive Git step.
    git_stub = tmp_path / "git"
    git_stub.write_text(
        '#!/bin/sh\n'
        'if [ "$3" = fetch ]; then printf appended >> server.log; else touch unexpected; fi\n'
    )
    git_stub.chmod(0o700)
    env = _deployment_env(app, backups)
    env["PATH"] = str(tmp_path) + os.pathsep + env["PATH"]
    result = subprocess.run(
        ["bash", str(SCRIPT_PATH)], env=env, capture_output=True, text=True, check=False,
    )
    assert result.returncode != 0 and "server.log" in result.stderr
    assert not (app / "unexpected").exists()
    assert (backups / "latest/server.log").read_bytes() == b"initial"
    assert (app / "server.log").read_bytes() == b"initialappended"


@pytest.fixture
def local_release(tmp_path):
    """Run the release script against an entirely local Git history and synthetic data."""
    origin, app, backups = (tmp_path / name for name in ("origin", "app", "backups"))
    env = _deployment_env(app, backups)
    env["BRANCH"] = "test-release"

    def git(root, *args):
        return subprocess.run(
            ["git", "-c", "user.name=Test", "-c", "user.email=test@example.invalid", *args],
            cwd=root, env=env, check=True, capture_output=True, text=True,
        ).stdout.strip()

    git(tmp_path, "init", "-b", env["BRANCH"], str(origin))
    (origin / ".gitignore").write_text("*.log\n.env\ndata/\n")
    (origin / "server.log").write_bytes(b"old tracked placeholder")
    (origin / "scripts").mkdir()
    for name in ("merge_missing_data.py", "validate_persistent_data.py"):
        shutil.copyfile(SCRIPT_PATH.parent / "scripts" / name, origin / "scripts" / name)
    # Exercise the real snapshot and manifest code, without loading the application.
    (origin / "scripts/migrate_to_sqlite.py").write_text(
        "import os, sys\n"
        "print('fixture migration', *sys.argv[1:])\n"
        "sys.exit(int(os.environ.get('FIXTURE_MIGRATION_STATUS', '0')))\n"
    )
    (origin / "main.py").write_text("from types import SimpleNamespace\napp = SimpleNamespace(title='fixture')\n")
    (origin / "services").mkdir()
    (origin / "services/__init__.py").touch()
    (origin / "services/learning_todo_service.py").write_text(
        "from types import SimpleNamespace\n"
        "def get_learning_todo_service():\n"
        "    return SimpleNamespace(validate_storage=lambda: print('fixture todo'))\n"
    )
    git(origin, "add", ".")
    git(origin, "add", "-f", "server.log")
    git(origin, "commit", "-m", "Old release")
    git(tmp_path, "clone", str(origin), str(app))
    git(origin, "rm", "server.log")
    git(origin, "commit", "-m", "Stop tracking runtime logs")

    (app / ".env").write_bytes(b"FIXTURE=yes\n")
    data = app / "data"
    data.mkdir()
    for name in ("library_registry.json", "library_archive.json"):
        (data / name).write_text('{"libraries": []}')
    db = data / "learning-center.sqlite3"
    with closing(sqlite3.connect(db)) as conn:
        conn.execute("CREATE TABLE example AS SELECT 17 AS value")
        conn.commit()

    return origin, app, backups, env, git


def test_server_log_survives_untracking_and_later_updates(local_release):
    origin, app, backups, env, git = local_release
    db = app / "data/learning-center.sqlite3"
    log = app / "server.log"
    for iteration in range(2):
        content = b"synthetic log\x00\xff" + bytes([iteration])
        log.write_bytes(content)
        log.chmod(0o644)
        inode = log.stat().st_ino
        result = subprocess.run(
            ["bash", str(SCRIPT_PATH)], env=env, capture_output=True, text=True, check=True,
        )
        assert "fixture migration --require-safe-import" in result.stdout and "fixture todo" in result.stdout
        assert git(app, "rev-parse", "HEAD") == git(origin, "rev-parse", "HEAD")
        assert git(app, "ls-files", "server.log") == ""
        assert git(app, "check-ignore", "server.log") == "server.log"
        snapshot = (backups / "latest").resolve()
        saved = snapshot / "server.log"
        assert stat.S_IMODE(snapshot.stat().st_mode) == 0o700
        assert stat.S_IMODE(saved.stat().st_mode) == stat.S_IMODE(log.stat().st_mode) == 0o600
        assert not saved.samefile(log)
        assert log.read_bytes() == saved.read_bytes() == content
        assert (app / ".env").read_bytes() == (snapshot / "app.env").read_bytes() == b"FIXTURE=yes\n"
        for path in (db, snapshot / "data" / db.name):
            with closing(sqlite3.connect(path)) as conn:
                assert conn.execute("SELECT value FROM example").fetchall() == [(17,)]
        if iteration:
            assert log.stat().st_ino == inode
            assert previous.read_bytes() == b"synthetic log\x00\xff\x00"
        previous = saved


@pytest.mark.parametrize("short_sha", [False, True])
def test_wrong_or_abbreviated_expected_commit_stops_before_checkout(local_release, short_sha):
    origin, app, _, env, git = local_release
    old = git(app, "rev-parse", "HEAD")
    approved = git(origin, "rev-parse", "HEAD")
    env["EXPECTED_COMMIT"] = approved[:12] if short_sha else old
    git(app, "checkout", "-b", "before-release")
    (app / "server.log").write_bytes(b"before checkout")

    result = subprocess.run(
        ["bash", str(SCRIPT_PATH)], env=env, capture_output=True, text=True, check=False,
    )
    assert result.returncode != 0 and "EXPECTED_COMMIT" in result.stderr
    assert git(app, "branch", "--show-current") == "before-release"
    assert git(app, "rev-parse", "HEAD") == old
    assert (app / "server.log").read_bytes() == b"before checkout"
    assert "fixture migration" not in result.stdout and "fixture todo" not in result.stdout
    if not short_sha:
        assert approved in result.stderr and old in result.stderr
        assert git(app, "rev-parse", "origin/test-release") == approved


def test_release_resets_to_verified_commit_even_if_tracking_ref_moves(local_release):
    origin, app, _, env, git = local_release
    approved = env["EXPECTED_COMMIT"] = git(origin, "rev-parse", "HEAD")
    git(app, "fetch", "origin")
    later = git(app, "commit-tree", f"{approved}^{{tree}}", "-p", approved, "-m", "Unreviewed follow-up")
    # Simulate a concurrent fetch after the comparison but before reset.
    hook = app / ".git/hooks/post-checkout"
    hook.write_text(f"#!/bin/sh\ngit update-ref refs/remotes/origin/test-release {later}\n")
    hook.chmod(0o700)
    result = subprocess.run(
        ["bash", str(SCRIPT_PATH)], env=env, capture_output=True, text=True, check=True,
    )
    assert git(app, "rev-parse", "origin/test-release") == later
    assert git(app, "rev-parse", "HEAD") == approved
    assert "fixture migration --require-safe-import" in result.stdout
    assert "fixture todo" in result.stdout


def test_failed_safe_migration_stops_before_app_and_todo_check(local_release):
    origin, app, backups, env, git = local_release
    env["EXPECTED_COMMIT"] = git(origin, "rev-parse", "HEAD")
    env["FIXTURE_MIGRATION_STATUS"] = "42"
    result = subprocess.run(
        ["bash", str(SCRIPT_PATH)], env=env, capture_output=True, text=True, check=False,
    )
    assert result.returncode == 42
    assert "fixture migration --require-safe-import" in result.stdout
    assert "执行应用导入" not in result.stdout and "fixture todo" not in result.stdout
    assert "安全更新完成" not in result.stdout
    assert (backups / "latest/data/learning-center.sqlite3").is_file()
    assert (app / "server.log").read_bytes() == (backups / "latest/server.log").read_bytes()
