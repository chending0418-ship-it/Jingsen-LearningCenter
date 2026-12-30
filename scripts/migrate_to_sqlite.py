#!/usr/bin/env python3
"""Run the idempotent legacy JSON/TXT to SQLite migration."""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from database import database_for_data_root, migrate_legacy_data

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--require-safe-import", action="store_true",
        help="Stop deployment when prior import history needs review.",
    )
    args = parser.parse_args()
    result = migrate_legacy_data()
    database = database_for_data_root()
    with database.read() as connection:
        result["record_counts"] = {
            table: connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            for table in (
                "libraries", "library_items", "skills", "practice_reports",
                "generation_jobs",
                "todo_subjects", "todo_templates", "todo_tasks", "todo_task_history",
                "todo_reports", "points_ledger", "todo_family_schedule", "todo_family_schedule_labels",
            )
        }
        result["integrity_check"] = connection.execute("PRAGMA integrity_check").fetchone()[0]
        result["foreign_key_violations"] = len(connection.execute("PRAGMA foreign_key_check").fetchall())
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if result["integrity_check"] != "ok" or result["foreign_key_violations"]:
        sys.exit("SQLite consistency check failed.")
    if args.require_safe_import and any(
        result[key].startswith("protected_") for key in ("status", "todo_status")
    ):
        sys.exit("Legacy import skipped for safety. Check migration history before continuing.")
