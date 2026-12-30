"""
Safe, additive migration for employee shift scheduling.

Creates:
  - employee_shift_types
  - employee_shifts
  - employee_shift_swap_requests

This script:
  - Uses the project's existing prison_management.db.
  - Creates a timestamped SQLite backup before changing the database.
  - Refuses to proceed if the migration is partly present but unregistered.
  - Does not modify employees, doctor_shifts, or existing employee assignments.
  - Records the migration in schema_migrations.
"""

from __future__ import annotations

import sqlite3
from datetime import datetime
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "prison_management.db"
BACKUP_DIR = BASE_DIR / "backups"
MIGRATION_NAME = "employee_shifts_v1"

NEW_TABLES = {
    "employee_shift_types",
    "employee_shifts",
    "employee_shift_swap_requests",
}


def table_exists(conn: sqlite3.Connection, name: str) -> bool:
    return conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
        (name,),
    ).fetchone() is not None


def create_backup() -> Path:
    if not DB_PATH.exists():
        raise FileNotFoundError(f"Database not found: {DB_PATH}")

    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = BACKUP_DIR / f"prison_management_before_employee_shifts_{stamp}.db"

    source = sqlite3.connect(str(DB_PATH))
    destination = sqlite3.connect(str(backup_path))
    try:
        source.backup(destination)
    finally:
        destination.close()
        source.close()

    return backup_path


def migrate() -> None:
    if not DB_PATH.exists():
        raise FileNotFoundError(f"Database not found: {DB_PATH}")

    conn = sqlite3.connect(str(DB_PATH), timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")

    try:
        if not table_exists(conn, "employees"):
            raise RuntimeError("Required table 'employees' was not found.")

        if not table_exists(conn, "schema_migrations"):
            raise RuntimeError(
                "Table 'schema_migrations' was not found. "
                "No changes were made; inspect the database before proceeding."
            )

        migration_columns = {
            row["name"] for row in conn.execute("PRAGMA table_info(schema_migrations)")
        }
        required_migration_columns = {"migration_name", "applied_at"}
        if not required_migration_columns.issubset(migration_columns):
            raise RuntimeError(
                "schema_migrations has an unexpected structure. No changes were made."
            )

        already_applied = conn.execute(
            "SELECT 1 FROM schema_migrations WHERE migration_name = ?",
            (MIGRATION_NAME,),
        ).fetchone()

        present_tables = {
            name for name in NEW_TABLES if table_exists(conn, name)
        }

        if already_applied:
            if present_tables == NEW_TABLES:
                print(f"Migration already applied: {MIGRATION_NAME}")
                print("No database changes were made.")
                return
            raise RuntimeError(
                "Migration is recorded but one or more expected tables are missing. "
                "No changes were made; restore/inspect the backup before continuing."
            )

        if present_tables:
            raise RuntimeError(
                "Some employee-shift tables already exist but the migration is not "
                f"registered: {sorted(present_tables)}. No changes were made."
            )

        backup_path = create_backup()
        print(f"Backup: {backup_path}")

        conn.execute("BEGIN IMMEDIATE")

        conn.execute("""
            CREATE TABLE employee_shift_types (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                start_time TEXT NOT NULL,
                end_time TEXT NOT NULL,
                is_active INTEGER NOT NULL DEFAULT 1
                    CHECK (is_active IN (0, 1)),
                notes TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)

        conn.execute("""
            CREATE TABLE employee_shifts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                employee_id INTEGER NOT NULL,
                shift_type_id INTEGER,
                shift_date TEXT NOT NULL,
                start_time TEXT NOT NULL,
                end_time TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'Scheduled'
                    CHECK (status IN ('Scheduled', 'Completed', 'Cancelled')),
                created_by INTEGER,
                notes TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (employee_id)
                    REFERENCES employees(id) ON DELETE RESTRICT,
                FOREIGN KEY (shift_type_id)
                    REFERENCES employee_shift_types(id) ON DELETE RESTRICT,
                FOREIGN KEY (created_by)
                    REFERENCES employees(id) ON DELETE SET NULL,
                UNIQUE (employee_id, shift_date, start_time)
            )
        """)

        conn.execute("""
            CREATE TABLE employee_shift_swap_requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                shift_id INTEGER NOT NULL,
                requested_employee_id INTEGER NOT NULL,
                reason TEXT,
                status TEXT NOT NULL DEFAULT 'Pending'
                    CHECK (status IN ('Pending', 'Approved', 'Rejected', 'Cancelled')),
                reviewed_by INTEGER,
                reviewed_at TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (shift_id)
                    REFERENCES employee_shifts(id) ON DELETE RESTRICT,
                FOREIGN KEY (requested_employee_id)
                    REFERENCES employees(id) ON DELETE RESTRICT,
                FOREIGN KEY (reviewed_by)
                    REFERENCES employees(id) ON DELETE SET NULL
            )
        """)

        conn.execute("""
            CREATE INDEX idx_employee_shifts_date
            ON employee_shifts(shift_date, status)
        """)
        conn.execute("""
            CREATE INDEX idx_employee_shifts_employee_date
            ON employee_shifts(employee_id, shift_date)
        """)
        conn.execute("""
            CREATE INDEX idx_employee_shift_swaps_status
            ON employee_shift_swap_requests(status, created_at)
        """)
        conn.execute("""
            CREATE UNIQUE INDEX uq_employee_shift_pending_swap
            ON employee_shift_swap_requests(shift_id)
            WHERE status = 'Pending'
        """)

        conn.execute(
            """
            INSERT INTO schema_migrations (migration_name, applied_at)
            VALUES (?, CURRENT_TIMESTAMP)
            """,
            (MIGRATION_NAME,),
        )

        conn.commit()

        integrity = conn.execute("PRAGMA integrity_check").fetchone()[0]
        fk_violations = conn.execute("PRAGMA foreign_key_check").fetchall()

        if integrity != "ok" or fk_violations:
            raise RuntimeError(
                f"Post-migration validation failed: integrity={integrity}, "
                f"foreign_key_violations={len(fk_violations)}. "
                f"Backup is available at: {backup_path}"
            )

        print(f"Migration completed successfully: {MIGRATION_NAME}")
        print("New tables: " + ", ".join(sorted(NEW_TABLES)))
        print("Indexes: employee shift date, employee/date, swap status, pending swap")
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
