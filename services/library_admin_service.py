"""
词库管理服务模块（SQLite 持久化版）
词库元数据与每一条词条都存为数据库记录。
"""

import hashlib
import json
import os
import random
import sqlite3
import threading
import uuid
from datetime import datetime
from functools import cached_property
from typing import Dict, Any, List, Optional

from config import config
from database import LibraryRepository, SQLiteDatabase, database_for_data_root


ALLOWED_LIBRARY_TYPES = {
    "chinese": {"word_discrim", "conj_fill", "idiom_fill"}
}


class LibraryAdminService:
    """词库管理服务（SQLite 持久化）"""

    def __init__(self):
        self.data_dir = config.DATA_DIR
        self.registry_path = os.path.join(self.data_dir, "library_registry.json")
        self.archive_path = os.path.join(self.data_dir, "library_archive.json")
        self._lock = threading.RLock()

    @cached_property
    def _database(self) -> SQLiteDatabase:
        return database_for_data_root(self.data_dir)

    @cached_property
    def _repository(self) -> LibraryRepository:
        return LibraryRepository(self._database)

    def _now(self) -> str:
        return datetime.utcnow().isoformat() + "Z"

    def _read_registry_unlocked(self, *, for_practice: bool = False) -> Dict[str, Any]:
        data = self._repository.read_registry(for_practice=for_practice)
        if not isinstance(data, dict):
            return {"version": 1, "libraries": []}
        data.setdefault("version", 1)
        data.setdefault("libraries", [])
        if not isinstance(data["libraries"], list):
            data["libraries"] = []
        return data

    def _read_archive_unlocked(self) -> Dict[str, Any]:
        data = self._repository.read_archive()
        if not isinstance(data, dict):
            return {"version": 1, "libraries": []}
        data.setdefault("version", 1)
        data.setdefault("libraries", [])
        if not isinstance(data["libraries"], list):
            data["libraries"] = []
        return data

    def _validate_library_type(self, subject: str, library_type: Optional[str]) -> None:
        if subject == "english" or library_type is None:
            return
        allowed = ALLOWED_LIBRARY_TYPES.get(subject, set())
        if library_type not in allowed:
            allowed_text = "/".join(sorted(allowed)) if allowed else "无"
            raise ValueError(f"{subject} 学科不支持词库类型 {library_type}，仅支持: {allowed_text}")

    def _clean_items(self, items: List[str]) -> List[str]:
        cleaned = [x.strip() for x in items if x and x.strip()]
        if not cleaned:
            raise ValueError("词条不能为空，至少需要 1 条")
        return cleaned

    def _library_with_count(
        self, row: Dict[str, Any], *, archived: bool = False, total_items: int | None = None,
    ) -> Dict[str, Any]:
        subject = row["subject"]
        if total_items is None:
            items = row.get("items", []) if archived else self._repository.get_active_items(row["id"])
            total_items = len(items)
        return {
            "id": row["id"],
            "subject": subject,
            "name": row["name"],
            "file_name": row["file_name"],
            "enabled": False if archived else bool(row.get("enabled")),
            "archived": archived,
            "archived_at": row.get("archived_at") if archived else None,
            "library_type": None if subject == "english" else row.get("library_type"),
            "total_items": total_items,
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
        }

    def _find_library_by_id(self, libraries: List[Dict[str, Any]], library_id: str) -> Optional[Dict[str, Any]]:
        for lib in libraries:
            if lib.get("id") == library_id:
                return lib
        return None

    def _find_library_by_name(self, libraries: List[Dict[str, Any]], name: str) -> Optional[Dict[str, Any]]:
        for lib in libraries:
            if lib.get("name") == name:
                return lib
        return None

    def _find_library_by_file_name(self, libraries: List[Dict[str, Any]], file_name: str) -> Optional[Dict[str, Any]]:
        for lib in libraries:
            if lib.get("file_name") == file_name:
                return lib
        return None

    def list_libraries(
        self,
        subject: Optional[str] = None,
        include_disabled: bool = True,
        include_archived: bool = False,
    ) -> List[Dict[str, Any]]:
        with self._lock:
            registry = self._read_registry_unlocked()
            rows = sorted(registry.get("libraries", []), key=lambda x: x.get("created_at", ""))
            if subject:
                rows = [x for x in rows if x.get("subject") == subject]
            if not include_disabled:
                rows = [x for x in rows if bool(x.get("enabled"))]
            result = [self._library_with_count(row) for row in rows]
            if include_archived:
                archived_rows = self._read_archive_unlocked().get("libraries", [])
                if subject:
                    archived_rows = [row for row in archived_rows if row.get("subject") == subject]
                result.extend(self._library_with_count(row, archived=True) for row in archived_rows)
            return result

    def get_library(self, library_id: str) -> Dict[str, Any]:
        with self._lock:
            registry = self._read_registry_unlocked()
            row = self._find_library_by_id(registry.get("libraries", []), library_id)
            archived = False
            if not row:
                row = self._find_library_by_id(self._read_archive_unlocked().get("libraries", []), library_id)
                archived = bool(row)
            if not row:
                raise ValueError("词库不存在")

            items = list(row.get("items", [])) if archived else self._repository.get_active_items(row["id"])
            result = self._library_with_count(row, archived=archived, total_items=len(items))
            result["items"] = items
            return result

    def create_library(
        self,
        subject: str,
        name: str,
        items: List[str],
        enabled: bool = True,
        library_type: Optional[str] = None,
    ) -> Dict[str, Any]:
        if subject not in ["english", "chinese"]:
            raise ValueError("subject 仅支持 english 或 chinese")

        if subject == "english":
            library_type = None
        self._validate_library_type(subject, library_type)
        cleaned = self._clean_items(items)

        with self._lock:
            now = self._now()
            entry = {
                "id": uuid.uuid4().hex,
                "subject": subject,
                "name": name,
                "file_name": name,
                "enabled": enabled,
                "library_type": library_type,
                "items": cleaned,
                "created_at": now,
                "updated_at": now,
            }
            with self._database.transaction() as connection:
                self._repository.insert_library(connection, entry)
            return self.get_library(entry["id"])

    def _prepare_library_merge(
        self, connection: sqlite3.Connection, sources: List[Dict[str, str]], name: str, enabled: bool
    ) -> Dict[str, Any]:
        name = name.strip()
        if not name or len(name) > 120:
            raise ValueError("请填写 1–120 字的词库名称")
        if name in {".", ".."} or any(char in name for char in "/\\") or any(ord(char) < 32 for char in name):
            raise ValueError("词库名称不能包含路径分隔符或控制字符")
        if len(sources) < 2:
            raise ValueError("请至少选择两个英语词库")
        source_ids = [source["library_id"] for source in sources]
        if len(set(source_ids)) != len(source_ids):
            raise ValueError("不能重复选择同一个词库")
        if any(source["action"] not in {"keep", "disable", "archive"} for source in sources):
            raise ValueError("原词库处理方式仅支持保留现状、停用或归档")
        if self._repository.library_name_exists(connection, name):
            raise ValueError("词库名称已存在（含已归档词库），请使用新名称")

        rows, summaries, items, seen = [], [], [], set()
        total_source_items = 0
        for source in sources:
            row = self._repository.get_merge_source(connection, source["library_id"])
            if row["subject"] != "english":
                raise ValueError("只能合并英语词库")
            if row["archived"]:
                raise ValueError(f"词库「{row['name']}」已归档，请先取消归档再合并")
            rows.append(row)
            summaries.append({
                "library_id": row["id"], "name": row["name"], "enabled": row["enabled"],
                "total_items": len(row["items"]), "action": source["action"],
            })
            for raw in row["items"]:
                item = raw.strip()
                if not item:
                    continue
                total_source_items += 1
                key = item.casefold()
                if key not in seen:
                    seen.add(key)
                    items.append(item)
        if not items:
            raise ValueError("所选词库没有可合并的词条")

        # Bind the preview to both the chosen settings and a consistent source snapshot.
        fingerprint = json.dumps(
            {"name": name, "enabled": enabled, "sources": sources, "rows": rows},
            ensure_ascii=False, sort_keys=True,
        )
        return {
            "name": name, "enabled": enabled, "sources": summaries, "items": items,
            "total_source_items": total_source_items, "total_items": len(items),
            "duplicate_count": total_source_items - len(items),
            "preview_token": hashlib.sha256(fingerprint.encode("utf-8")).hexdigest(),
        }

    def preview_library_merge(
        self, sources: List[Dict[str, str]], name: str, enabled: bool = True
    ) -> Dict[str, Any]:
        with self._lock, self._database.read() as connection:
            connection.execute("BEGIN")
            return self._prepare_library_merge(connection, sources, name, enabled)

    def merge_libraries(
        self, sources: List[Dict[str, str]], name: str, preview_token: str, enabled: bool = True
    ) -> Dict[str, Any]:
        with self._lock, self._database.transaction() as connection:
            preview = self._prepare_library_merge(connection, sources, name, enabled)
            if preview_token != preview["preview_token"]:
                raise ValueError("词库内容、状态或合并设置已变化，请重新预览后再合并")
            now = self._now()
            entry = {
                "id": uuid.uuid4().hex, "subject": "english", "name": preview["name"],
                "file_name": preview["name"], "enabled": enabled, "library_type": None,
                "created_at": now, "updated_at": now, "items": preview["items"],
            }
            self._repository.save_library_merge(connection, entry, sources)
            return {
                **entry, "archived": False, "archived_at": None,
                "total_items": preview["total_items"], "source_count": len(sources),
                "duplicate_count": preview["duplicate_count"],
            }

    def update_library(
        self,
        library_id: str,
        name: Optional[str] = None,
        library_type: Optional[str] = None,
    ) -> Dict[str, Any]:
        with self._lock:
            registry = self._read_registry_unlocked()
            libraries = registry.get("libraries", [])
            target = self._find_library_by_id(libraries, library_id)
            if not target:
                if self._find_library_by_id(self._read_archive_unlocked().get("libraries", []), library_id):
                    raise ValueError("归档词库需先取消归档，才能编辑")
                raise ValueError("词库不存在")

            if target["subject"] == "english":
                target["library_type"] = None
            elif library_type is not None:
                self._validate_library_type(target["subject"], library_type)
                target["library_type"] = library_type

            updated = self._repository.update_metadata(
                library_id, name or None, target.get("library_type"), self._now()
            )
            return self._library_with_count(updated, total_items=updated["total_items"])

    def set_library_enabled(self, library_id: str, enabled: bool) -> Dict[str, Any]:
        with self._lock:
            updated = self._repository.set_enabled(library_id, enabled, self._now())
            return self._library_with_count(updated, total_items=updated["total_items"])

    def set_library_archived(self, library_id: str, archived: bool) -> Dict[str, Any]:
        with self._lock:
            updated = self._repository.set_archived(library_id, archived, self._now())
            return self._library_with_count(
                updated, archived=updated["archived"], total_items=updated["total_items"]
            )

    def replace_library_items(self, library_id: str, items: List[str]) -> Dict[str, Any]:
        cleaned = self._clean_items(items)
        with self._lock:
            updated = self._repository.replace_library_items(library_id, cleaned, self._now())
            result = self._library_with_count(updated, total_items=updated["total_items"])
            result["items"] = cleaned
            return result

    def get_enabled_library_names(self, subject: str, library_type: Optional[str] = None) -> List[str]:
        with self._lock:
            registry = self._read_registry_unlocked()
            enabled_rows = [
                x for x in registry.get("libraries", [])
                if x.get("subject") == subject
                and bool(x.get("enabled"))
                and len(self._repository.get_active_items(x["id"])) > 0
            ]

            if library_type and subject != "english":
                typed = [x for x in enabled_rows if x.get("library_type") == library_type]
                if typed:
                    enabled_rows = typed

            enabled_rows = sorted(enabled_rows, key=lambda x: x.get("created_at", ""))
            return [x["name"] for x in enabled_rows]

    def resolve_enabled_library(
        self,
        subject: str,
        requested_library: Optional[str] = None,
        library_type: Optional[str] = None,
    ) -> Dict[str, Any]:
        with self._lock:
            registry = self._read_registry_unlocked(for_practice=True)
            libraries = registry.get("libraries", [])

            if requested_library:
                target = self._find_library_by_name(libraries, requested_library)
                if not target or target.get("subject") != subject:
                    archived_target = self._find_library_by_name(
                        self._read_archive_unlocked().get("libraries", []), requested_library
                    )
                    if archived_target and archived_target.get("subject") == subject:
                        raise ValueError(f"词库已归档: {requested_library}")
                    raise ValueError(f"词库不存在: {requested_library}")
                if not target.get("enabled"):
                    raise ValueError(f"词库未启用: {requested_library}")
                if not self._repository.get_active_items(target["id"]):
                    raise ValueError(f"词库为空或文件不存在: {requested_library}")
                if subject != "english" and library_type and target.get("library_type") and target.get("library_type") != library_type:
                    raise ValueError(f"词库类型不匹配: {requested_library} 不支持 {library_type}")
                return self._library_with_count(target)

            enabled_rows = [
                x for x in libraries
                if x.get("subject") == subject
                and bool(x.get("enabled"))
                and len(self._repository.get_active_items(x["id"])) > 0
            ]
            enabled_rows = sorted(enabled_rows, key=lambda x: x.get("created_at", ""))

            if not enabled_rows:
                raise ValueError(f"{subject} 学科暂无启用且非空词库")

            if library_type and subject != "english":
                typed = [x for x in enabled_rows if x.get("library_type") == library_type]
                if typed:
                    return self._library_with_count(typed[0])

            return self._library_with_count(enabled_rows[0])

    def get_random_library_items(self, file_name: str, count: int) -> List[str]:
        items = self.get_library_items(file_name)

        if not items:
            return []

        safe_count = min(count, len(items))
        return random.sample(items, safe_count)

    def _find_active_library(self, key: str) -> Optional[Dict[str, Any]]:
        libraries = self._read_registry_unlocked(for_practice=True)["libraries"]
        return self._find_library_by_file_name(libraries, key) or self._find_library_by_name(libraries, key)

    def get_library_items(self, file_name: str) -> List[str]:
        with self._lock:
            lib = self._find_active_library(file_name)
            if not lib:
                return []
            return self._repository.get_active_items(lib["id"])

    def get_public_library_info(self, file_name: str) -> Dict[str, Any]:
        with self._lock:
            lib = self._find_active_library(file_name)
            if not lib:
                raise ValueError("词库不存在")

            total_words = len(self._repository.get_active_items(lib["id"]))
            file_path = str(self._database.path)

        return {
            "name": lib["name"],
            "total_words": total_words,
            "is_cached": False,
            "file_path": file_path,
        }


_library_admin_service_instance: Optional[LibraryAdminService] = None


def get_library_admin_service() -> LibraryAdminService:
    global _library_admin_service_instance
    if _library_admin_service_instance is None:
        _library_admin_service_instance = LibraryAdminService()
    return _library_admin_service_instance
