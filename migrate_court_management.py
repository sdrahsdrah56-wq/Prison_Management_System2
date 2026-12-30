"""Safe, backup-first migration for the court-management module.

Run from the project root:
    python migrate_court_management.py

This script modifies only prison_management.db after creating a timestamped backup.
It is idempotent and records its completion in schema_migrations.
"""
from __future__ import annotations

import sqlite3
from datetime import datetime
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "prison_management.db"
BACKUP_DIR = BASE_DIR / "backups"
MIGRATION_NAME = "court_management_v1"

NEW_CASE_COLUMNS = {
    "case_type": "TEXT",
    "registration_date": "TEXT",
    "referring_authority": "TEXT",
    "sentence_type": "TEXT",
    "sentence_duration": "TEXT",
    "execution_status": "TEXT NOT NULL DEFAULT 'Pending'",
}

CREATE_STATEMENTS = [
    """
    CREATE TABLE IF NOT EXISTS court_hearings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        case_id INTEGER NOT NULL,
        hearing_date TEXT NOT NULL,
        hearing_time TEXT,
        court_name TEXT,
        judge_name TEXT,
        chamber TEXT,
        hearing_type TEXT,
        outcome TEXT,
        next_hearing_date TEXT,
        status TEXT NOT NULL DEFAULT 'Scheduled',
        notes TEXT,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (case_id) REFERENCES court_cases(id) ON DELETE RESTRICT
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS court_appeals (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        case_id INTEGER NOT NULL,
        appeal_number TEXT,
        appeal_type TEXT,
        appeal_date TEXT NOT NULL,
        appeal_court TEXT,
        status TEXT NOT NULL DEFAULT 'Pending',
        decision TEXT,
        decision_date TEXT,
        notes TEXT,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (case_id) REFERENCES court_cases(id) ON DELETE RESTRICT
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS court_documents (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        case_id INTEGER NOT NULL,
        document_type TEXT,
        title TEXT NOT NULL,
        file_path TEXT NOT NULL,
        document_date TEXT,
        notes TEXT,
        uploaded_by INTEGER,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (case_id) REFERENCES court_cases(id) ON DELETE RESTRICT,
        FOREIGN KEY (uploaded_by) REFERENCES employees(id) ON DELETE SET NULL
    )
    """,
]

INDEX_STATEMENTS = [
    "CREATE INDEX IF NOT EXISTS ix_court_cases_case_number ON court_cases(case_number)",
    "CREATE INDEX IF NOT EXISTS ix_court_hearings_case_id ON court_hearings(case_id)",
    "CREATE INDEX IF NOT EXISTS ix_court_hearings_date ON court_hearings(hearing_date)",
    "CREATE INDEX IF NOT EXISTS ix_court_appeals_case_id ON court_appeals(case_id)",
    "CREATE INDEX IF NOT EXISTS ix_court_documents_case_id ON court_documents(case_id)",
]


def table_exists(conn: sqlite3.Connection, table_name: str) -> bool:
    row = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
        (table_name,),
    ).fetchone()
    return row is not None


def main() -> int:
    if not DB_PATH.is_file():
        print(f"ERROR: Database not found: {DB_PATH}")
        return 1

    # Validate expected base tables before making a backup or any change.
    with sqlite3.connect(f"file:{DB_PATH.as_posix()}?mode=ro", uri=True) as check_db:
        for required in ("prisoners", "employees", "court_cases"):
            if not table_exists(check_db, required):
                print(f"ERROR: Required table is missing: {required}")
                return 1
        if table_exists(check_db, "schema_migrations"):
            applied = check_db.execute(
                "SELECT 1 FROM schema_migrations WHERE migration_name=?",
                (MIGRATION_NAME,),
            ).fetchone()
            if applied:
                print(f"Already applied: {MIGRATION_NAME}. No changes made.")
                return 0

    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = BACKUP_DIR / f"prison_management_before_court_{stamp}.db"

    # SQLite's backup API creates a consistent backup, including while WAL is in use.
    with sqlite3.connect(DB_PATH) as source, sqlite3.connect(backup_path) as target:
        source.backup(target)

    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        conn.execute("BEGIN IMMEDIATE")

        if not table_exists(conn, "schema_migrations"):
            conn.execute(
                """CREATE TABLE schema_migrations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    migration_name TEXT NOT NULL UNIQUE,
                    applied_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )"""
            )

        applied = conn.execute(
            "SELECT 1 FROM schema_migrations WHERE migration_name=?",
            (MIGRATION_NAME,),
        ).fetchone()
        if applied:
            conn.rollback()
            print(f"Already applied: {MIGRATION_NAME}. No schema changes made.")
            print(f"Backup created: {backup_path}")
            return 0

        existing_columns = {
            row[1] for row in conn.execute("PRAGMA table_info(court_cases)").fetchall()
        }
        for column_name, column_definition in NEW_CASE_COLUMNS.items():
            if column_name not in existing_columns:
                conn.execute(
                    f"ALTER TABLE court_cases ADD COLUMN {column_name} {column_definition}"
                )

        for statement in CREATE_STATEMENTS:
            conn.execute(statement)
        for statement in INDEX_STATEMENTS:
            conn.execute(statement)

        fk_errors = conn.execute("PRAGMA foreign_key_check").fetchall()
        if fk_errors:
            raise RuntimeError(f"Foreign-key check failed: {fk_errors}")

        conn.execute(
            "INSERT INTO schema_migrations (migration_name) VALUES (?)",
            (MIGRATION_NAME,),
        )
        integrity = conn.execute("PRAGMA integrity_check").fetchone()[0]
        if integrity != "ok":
            raise RuntimeError(f"Integrity check returned: {integrity}")
        conn.commit()

        print("Migration completed successfully:", MIGRATION_NAME)
        print("Backup:", backup_path)
        print("New tables: court_hearings, court_appeals, court_documents")
        print("Added columns:", ", ".join(NEW_CASE_COLUMNS))
        print("Integrity check:", integrity)
        print("Foreign-key check: OK")
        return 0
    except Exception as exc:
        conn.rollback()
        print("ERROR: Migration was rolled back.")
        print(str(exc))
        print("The original backup is preserved at:", backup_path)
        return 1
    finally:
        conn.close()


if __name__ == "__main__":
    raise SystemExit(main())
