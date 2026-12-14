import json
import re
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator
from uuid import uuid4


PROJECT_ID = re.compile(r"^[0-9a-f]{32}$")
ASSET_PATH = re.compile(r"^[a-z0-9_\-]{1,60}(/[a-z0-9_\-]{1,80}){0,2}\.(png|svg|ico|pdf|json|txt)$")
CONTENT_TYPES = {
    "png": "image/png", "svg": "image/svg+xml", "ico": "image/x-icon",
    "pdf": "application/pdf", "json": "application/json", "txt": "text/plain; charset=utf-8",
}


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def new_id() -> str:
    return uuid4().hex


class ProjectNotFound(KeyError):
    """Proyek atau aset yang diminta tidak ada."""


class Database:
    def __init__(self, path: Path):
        self.path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as connection:
            connection.executescript("""
                PRAGMA journal_mode=WAL;
                CREATE TABLE IF NOT EXISTS projects (
                    id TEXT PRIMARY KEY, created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL, state TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT, project_id TEXT NOT NULL,
                    timestamp TEXT NOT NULL, agent TEXT NOT NULL,
                    event TEXT NOT NULL, detail TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS events_project ON events(project_id, id);
            """)

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.path, timeout=30)
        connection.row_factory = sqlite3.Row
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    def create(self, state: dict) -> None:
        with self.connect() as connection:
            connection.execute(
                "INSERT INTO projects(id,created_at,updated_at,state) VALUES (?,?,?,?)",
                (state["id"], state["dibuat"], utc_now(), json.dumps(state, ensure_ascii=False)),
            )

    def load(self, project_id: str) -> dict:
        if not PROJECT_ID.fullmatch(project_id):
            raise ProjectNotFound("Proyek tidak ditemukan.")
        with self.connect() as connection:
            row = connection.execute("SELECT state FROM projects WHERE id=?", (project_id,)).fetchone()
        if row is None:
            raise ProjectNotFound("Proyek tidak ditemukan.")
        return json.loads(row["state"])

    def save(self, state: dict) -> None:
        with self.connect() as connection:
            changed = connection.execute(
                "UPDATE projects SET state=?, updated_at=? WHERE id=?",
                (json.dumps(state, ensure_ascii=False), utc_now(), state["id"]),
            ).rowcount
        if not changed:
            raise ProjectNotFound("Proyek tidak ditemukan.")

    def delete(self, project_id: str) -> None:
        self.load(project_id)
        with self.connect() as connection:
            connection.execute("DELETE FROM events WHERE project_id=?", (project_id,))
            connection.execute("DELETE FROM projects WHERE id=?", (project_id,))

    def all(self) -> list[dict]:
        with self.connect() as connection:
            rows = connection.execute(
                "SELECT state FROM projects ORDER BY created_at DESC, rowid DESC"
            ).fetchall()
        return [json.loads(row["state"]) for row in rows]

    def event(self, project_id: str, agent: str, event: str, detail: dict | None = None) -> None:
        with self.connect() as connection:
            connection.execute(
                "INSERT INTO events(project_id,timestamp,agent,event,detail) VALUES (?,?,?,?,?)",
                (project_id, utc_now(), agent, event, json.dumps(detail or {}, ensure_ascii=False)),
            )

    def events(self, project_id: str) -> list[dict]:
        self.load(project_id)
        with self.connect() as connection:
            rows = connection.execute(
                "SELECT timestamp,agent,event,detail FROM events WHERE project_id=? ORDER BY id",
                (project_id,),
            ).fetchall()
        return [
            {"waktu": row["timestamp"], "agent": row["agent"], "peristiwa": row["event"],
             "rincian": json.loads(row["detail"])}
            for row in rows
        ]

    def backup(self, suffix: str) -> Path:
        """Salinan utuh basis data (aman untuk mode WAL). Tidak menimpa salinan yang sudah ada."""
        target = self.path.with_name(self.path.name + suffix)
        if not target.exists():
            source, destination = sqlite3.connect(self.path), sqlite3.connect(target)
            try:
                source.backup(destination)
            finally:
                destination.close()
                source.close()
        return target

    def rewrite_events(self, rename: dict[str, str], drop_agents: set[str], drop_events: set[str]) -> None:
        with self.connect() as connection:
            for old, new in rename.items():
                connection.execute("UPDATE events SET agent=? WHERE agent=?", (new, old))
            for agent in drop_agents:
                connection.execute("DELETE FROM events WHERE agent=?", (agent,))
            for event in drop_events:
                connection.execute("DELETE FROM events WHERE event=?", (event,))


class AssetStore:
    """Penyimpanan berkas per proyek dengan jalur yang divalidasi ketat."""

    def __init__(self, base: Path):
        self.base = base
        base.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def check(project_id: str, path: str) -> None:
        if not PROJECT_ID.fullmatch(project_id) or not ASSET_PATH.fullmatch(path):
            raise ProjectNotFound("Aset tidak ditemukan.")

    def _resolve(self, project_id: str, path: str) -> Path:
        self.check(project_id, path)
        root = (self.base / project_id).resolve()
        target = (root / path).resolve()
        if root not in target.parents:
            raise ProjectNotFound("Aset tidak ditemukan.")
        return target

    def save(self, project_id: str, path: str, data: bytes | str) -> str:
        target = self._resolve(project_id, path)
        target.parent.mkdir(parents=True, exist_ok=True)
        payload = data.encode("utf-8") if isinstance(data, str) else data
        temporary = target.with_name(target.name + ".tmp")
        temporary.write_bytes(payload)
        temporary.replace(target)
        return path

    def read(self, project_id: str, path: str) -> bytes:
        target = self._resolve(project_id, path)
        if not target.is_file():
            raise ProjectNotFound("Aset tidak ditemukan.")
        return target.read_bytes()

    def exists(self, project_id: str, path: str) -> bool:
        try:
            return self._resolve(project_id, path).is_file()
        except ProjectNotFound:
            return False

    def files(self, project_id: str, folders: tuple[str, ...]) -> list[str]:
        """Daftar berkas valid pada subfolder tertentu."""
        if not PROJECT_ID.fullmatch(project_id):
            return []
        root = (self.base / project_id).resolve()
        found: list[str] = []
        for folder in folders:
            directory = root / folder
            if directory.is_dir():
                for item in sorted(directory.iterdir()):
                    relative = f"{folder}/{item.name}"
                    if item.is_file() and ASSET_PATH.fullmatch(relative):
                        found.append(relative)
        return found

    def remove_project(self, project_id: str) -> None:
        if not PROJECT_ID.fullmatch(project_id):
            return
        import shutil
        root = (self.base / project_id).resolve()
        if root.parent == self.base.resolve() and root.exists():
            shutil.rmtree(root)

    def clear_prefix(self, project_id: str, folder: str) -> None:
        """Menghapus satu subfolder aset proyek, misalnya hasil ekspor lama."""
        if not PROJECT_ID.fullmatch(project_id) or not re.fullmatch(r"[a-z0-9_\-]{1,60}", folder):
            return
        import shutil
        root = (self.base / project_id).resolve()
        target = (root / folder).resolve()
        if target.parent == root and target.exists():
            shutil.rmtree(target)
