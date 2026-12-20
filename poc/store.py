"""Durable local records and transaction boundaries."""

import json
import sqlite3
from contextlib import contextmanager


def encoded(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False)


class Store:
    def __init__(self, path):
        self.db = sqlite3.connect(path, isolation_level=None, timeout=10)
        self.db.row_factory = sqlite3.Row
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY, title TEXT NOT NULL CHECK(length(trim(title)) > 0),
                completed INTEGER NOT NULL DEFAULT 0 CHECK(completed IN (0,1))
            );
            CREATE TABLE IF NOT EXISTS reminders (
                id INTEGER PRIMARY KEY, title TEXT NOT NULL, date TEXT NOT NULL, time TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS preferences (key TEXT PRIMARY KEY, value TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS context (key TEXT PRIMARY KEY, value TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS actions (
                id TEXT PRIMARY KEY, payload TEXT NOT NULL, state TEXT NOT NULL,
                approved TEXT, result TEXT
            );
        """)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.db.close()

    @contextmanager
    def transaction(self):
        self.db.execute("BEGIN IMMEDIATE")
        try:
            yield
            self.db.commit()
        except BaseException:
            self.db.rollback()
            raise

    def context(self, key):
        row = self.db.execute("SELECT value FROM context WHERE key=?", (key,)).fetchone()
        return json.loads(row["value"]) if row else None

    def set_context(self, key, value):
        self.db.execute(
            "INSERT INTO context VALUES (?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            (key, encoded(value)),
        )

    def task_reference(self, reference):
        if reference.casefold() in {"it", "last task", "دي", "ديك", "آخر مهمة"}:
            return self.context("last_task")
        rows = self.db.execute(
            "SELECT id FROM tasks WHERE title=? COLLATE NOCASE", (reference,)
        ).fetchall()
        return rows[0]["id"] if len(rows) == 1 else None

    def local(self, intent, values):
        if intent == "list_tasks":
            return {"tasks": [dict(r) for r in self.db.execute("SELECT * FROM tasks ORDER BY id")]}
        if intent == "create_task":
            cursor = self.db.execute("INSERT INTO tasks(title) VALUES (?)", (values["task_title"],))
            self.set_context("last_task", cursor.lastrowid)
            return {"task_id": cursor.lastrowid, "title": values["task_title"]}
        if intent in {"update_task", "complete_task", "delete_task"}:
            task_id = values["reference"]
            statements = {
                "update_task": (
                    "UPDATE tasks SET title=? WHERE id=?",
                    (values.get("task_title"), task_id),
                ),
                "complete_task": ("UPDATE tasks SET completed=1 WHERE id=?", (task_id,)),
                "delete_task": ("DELETE FROM tasks WHERE id=?", (task_id,)),
            }
            query, args = statements[intent]
            if self.db.execute(query, args).rowcount != 1:
                raise ValueError("task_not_found")
            return {"task_id": task_id}
        if intent == "set_reminder":
            cursor = self.db.execute(
                "INSERT INTO reminders(title,date,time) VALUES (?,?,?)",
                (values["task_title"], values["date_expression"], values["time_expression"]),
            )
            return {"reminder_id": cursor.lastrowid}
        if intent == "save_preference":
            if self.context("memory_disabled"):
                raise ValueError("memory_disabled")
            self.db.execute(
                "INSERT INTO preferences VALUES (?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                (values["preference_key"], values["preference_value"]),
            )
            return {"key": values["preference_key"]}
        if intent == "get_preferences":
            return {
                "preferences": dict(
                    self.db.execute("SELECT key,value FROM preferences ORDER BY key")
                )
            }
        if intent == "disable_memory":
            self.db.execute("DELETE FROM preferences")
            self.set_context("memory_disabled", True)
            return {"memory_disabled": True}
        if intent == "draft_email":
            return {"subject": values["email_subject"], "body": values.get("email_body", "")}
        if intent == "generate_study_plan":
            return {
                "subject": values["subject"],
                "steps": ["Review notes", "Practice", "Check recall"],
            }
        raise ValueError("unknown_local_action")
