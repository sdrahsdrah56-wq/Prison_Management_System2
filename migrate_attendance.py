"""Safe additive migration for employee attendance records.

Creates attendance_records linked to employees and (optionally) scheduled
employee shifts. The existing database, employees, and doctor_shifts are not
modified except for the additive table/indexes and migration registry entry.
A SQLite backup is created before any write.
"""
from __future__ import annotations

import sqlite3
from datetime import datetime
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "prison_management.db"
BACKUP_DIR = BASE_DIR / "backups"
MIGRATION_NAME = "employee_attendance_v1"
NEW_TABLES = {"attendance_records"}


def _table_exists(conn: sqlite3.Connection, name: str) -> bool:
    return conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)
    ).fetchone() is not None


def _backup_database(db_path: Path) -> Path:
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = BACKUP_DIR / f"prison_management_before_attendance_{stamp}.db"
    source = sqlite3.connect(str(db_path))
    destination = sqlite3.connect(str(backup_path))
    try:
        source.backup(destination)
    finally:
        destination.close()
        source.close()
    return backup_path


def migrate() -> None:
    if not DB_PATH.is_file():
        raise FileNotFoundError(f"Database not found: {DB_PATH}")

    conn = sqlite3.connect(str(DB_PATH), timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    backup_path: Path | None = None

    try:
        for required in ("employees", "employee_shifts", "schema_migrations"):
            if not _table_exists(conn, required):
                raise RuntimeError(
                    f"Required table '{required}' is missing. No database changes were made."
                )

        migration_columns = {
            row["name"] for row in conn.execute("PRAGMA table_info(schema_migrations)")
        }
        if not {"migration_name", "applied_at"}.issubset(migration_columns):
            raise RuntimeError(
                "schema_migrations has an unexpected structure. No database changes were made."
            )

        applied = conn.execute(
            "SELECT 1 FROM schema_migrations WHERE migration_name = ?",
            (MIGRATION_NAME,),
        ).fetchone()
        present = {name for name in NEW_TABLES if _table_exists(conn, name)}

        if applied:
            if present == NEW_TABLES:
                print(f"Migration already applied: {MIGRATION_NAME}")
                print("No database changes were made.")
                return
            raise RuntimeError(
                "Migration is recorded but attendance_records is missing. "
                "No changes were made; inspect/restore the backup before continuing."
            )

        if present:
            raise RuntimeError(
                "attendance_records exists but the migration is not registered. "
                "No changes were made; inspect the table before continuing."
            )

        backup_path = _backup_database(DB_PATH)
        print(f"Backup: {backup_path}")

        conn.execute("BEGIN IMMEDIATE")
        conn.execute("""
            CREATE TABLE attendance_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                employee_id INTEGER NOT NULL,
                employee_shift_id INTEGER,
                attendance_date TEXT NOT NULL,
                check_in_time TEXT,
                check_out_time TEXT,
                status TEXT NOT NULL DEFAULT 'Present'
                    CHECK (status IN ('Present', 'Late', 'Absent', 'Excused', 'OnLeave')),
                late_minutes INTEGER NOT NULL DEFAULT 0 CHECK (late_minutes >= 0),
                worked_minutes INTEGER NOT NULL DEFAULT 0 CHECK (worked_minutes >= 0),
                absence_reason TEXT,
                notes TEXT,
                recorded_by INTEGER,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT,
                FOREIGN KEY (employee_id)
                    REFERENCES employees(id) ON DELETE RESTRICT,
                FOREIGN KEY (employee_shift_id)
                    REFERENCES employee_shifts(id) ON DELETE RESTRICT,
                FOREIGN KEY (recorded_by)
                    REFERENCES employees(id) ON DELETE SET NULL
            )
        """)

        # One attendance row per scheduled shift. For ad-hoc attendance rows
        # without a shift link, permit only one row per employee and date.
        conn.execute("""
            CREATE UNIQUE INDEX uq_attendance_employee_shift
            ON attendance_records(employee_shift_id)
            WHERE employee_shift_id IS NOT NULL
        """)
        conn.execute("""
            CREATE UNIQUE INDEX uq_attendance_employee_date_unlinked
            ON attendance_records(employee_id, attendance_date)
            WHERE employee_shift_id IS NULL
        """)
        conn.execute("""
            CREATE INDEX idx_attendance_date_status
            ON attendance_records(attendance_date, status)
        """)
        conn.execute("""
            CREATE INDEX idx_attendance_employee_date
            ON attendance_records(employee_id, attendance_date)
        """)

        conn.execute(
            "INSERT INTO schema_migrations (migration_name, applied_at) VALUES (?, CURRENT_TIMESTAMP)",
            (MIGRATION_NAME,),
        )
        conn.commit()

        integrity = conn.execute("PRAGMA integrity_check").fetchone()[0]
        fk_errors = conn.execute("PRAGMA foreign_key_check").fetchall()
        if integrity != "ok" or fk_errors:
            raise RuntimeError(
                f"Post-migration validation failed: integrity={integrity}; "
                f"foreign-key violations={len(fk_errors)}. Backup: {backup_path}"
            )

        print(f"Migration completed successfully: {MIGRATION_NAME}")
        print("New table: attendance_records")
        print("Statuses: Present, Late, Absent, Excused, OnLeave")
        print("Integrity check: ok")
        print("Foreign-key check: OK")

    except Exception:
        if conn.in_transaction:
            conn.rollback()
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    try:
        migrate()
    except Exception as exc:
        print(f"MIGRATION FAILED: {exc}")
        raise
