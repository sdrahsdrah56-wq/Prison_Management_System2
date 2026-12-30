"""
Additive SQLite migration for employee leave management.

Creates:
  - employee_leave_types
  - employee_leave_balances
  - employee_leave_requests

Safety:
  - Uses the project's existing prison_management.db.
  - Makes a timestamped backup before modifying the database.
  - Does not alter employees, attendance, shifts, roles, or existing records.
  - Refuses to continue if only part of this migration's tables already exists.
  - Is safe to re-run after a successful migration.
  - Does not invent or assign annual leave entitlements.
"""

from __future__ import annotations

import sqlite3
from datetime import datetime
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "prison_management.db"
BACKUP_DIR = BASE_DIR / "backups"
MIGRATION_NAME = "employee_leaves_v1"

NEW_TABLES = {
    "employee_leave_types",
    "employee_leave_balances",
    "employee_leave_requests",
}

DEFAULT_LEAVE_TYPES = [
    ("سنوية", "Unspecified", 0, "تحدد سياسة الأجر والرصيد من الإدارة."),
    ("مرضية", "Unspecified", 0, "تحدد متطلبات المستندات وسياسة الأجر من الإدارة."),
    ("اضطرارية", "Unspecified", 0, "تحدد سياسة الأجر والاعتماد من الإدارة."),
    ("رسمية", "Unspecified", 0, "تحدد سياسة الأجر والاعتماد من الإدارة."),
    ("خاصة", "Unspecified", 0, "تحدد سياسة الأجر والاعتماد من الإدارة."),
]


def _table_exists(conn: sqlite3.Connection, name: str) -> bool:
    return conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
        (name,),
    ).fetchone() is not None


def _create_backup() -> Path:
    if not DB_PATH.exists():
        raise FileNotFoundError(f"Database not found: {DB_PATH}")

    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = BACKUP_DIR / f"prison_management_before_employee_leaves_{stamp}.db"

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
        if not _table_exists(conn, "employees"):
            raise RuntimeError("Required table 'employees' was not found.")

        if not _table_exists(conn, "schema_migrations"):
            raise RuntimeError(
                "Required table 'schema_migrations' was not found. "
                "No changes were made."
            )

        tracker_columns = {
            row["name"]
            for row in conn.execute("PRAGMA table_info(schema_migrations)")
        }
        if not {"migration_name", "applied_at"}.issubset(tracker_columns):
            raise RuntimeError(
                "Unexpected schema_migrations structure. No changes were made."
            )

        already_applied = conn.execute(
            "SELECT 1 FROM schema_migrations WHERE migration_name = ?",
            (MIGRATION_NAME,),
        ).fetchone()

        present_tables = {
            name for name in NEW_TABLES if _table_exists(conn, name)
        }

        if already_applied:
            if present_tables == NEW_TABLES:
                print(f"Migration already applied: {MIGRATION_NAME}")
                print("No database changes were made.")
                return
            raise RuntimeError(
                "Migration is registered but one or more expected tables are missing. "
                "No changes were made; inspect the database and backup."
            )

        if present_tables:
            raise RuntimeError(
                "Some leave tables already exist without a migration record: "
                f"{sorted(present_tables)}. No changes were made."
            )

        backup_path = _create_backup()
        print(f"Backup: {backup_path}")

        conn.execute("BEGIN IMMEDIATE")

        conn.execute("""
            CREATE TABLE employee_leave_types (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                pay_policy TEXT NOT NULL DEFAULT 'Unspecified'
                    CHECK (pay_policy IN ('Unspecified', 'Paid', 'Unpaid')),
                requires_attachment INTEGER NOT NULL DEFAULT 0
                    CHECK (requires_attachment IN (0, 1)),
                is_active INTEGER NOT NULL DEFAULT 1
                    CHECK (is_active IN (0, 1)),
                notes TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)

        conn.execute("""
            CREATE TABLE employee_leave_balances (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                employee_id INTEGER NOT NULL,
                leave_type_id INTEGER NOT NULL,
                balance_year INTEGER NOT NULL,
                allocated_days REAL NOT NULL DEFAULT 0
                    CHECK (allocated_days >= 0),
                adjustment_days REAL NOT NULL DEFAULT 0,
                notes TEXT,
                created_by INTEGER,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT,
                FOREIGN KEY (employee_id)
                    REFERENCES employees(id) ON DELETE RESTRICT,
                FOREIGN KEY (leave_type_id)
                    REFERENCES employee_leave_types(id) ON DELETE RESTRICT,
                FOREIGN KEY (created_by)
                    REFERENCES employees(id) ON DELETE SET NULL,
                UNIQUE (employee_id, leave_type_id, balance_year)
            )
        """)

        conn.execute("""
            CREATE TABLE employee_leave_requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                employee_id INTEGER NOT NULL,
                leave_type_id INTEGER NOT NULL,
                start_date TEXT NOT NULL,
                end_date TEXT NOT NULL,
                requested_days REAL NOT NULL
                    CHECK (requested_days > 0),
                reason TEXT,
                attachment_path TEXT,
                status TEXT NOT NULL DEFAULT 'Pending'
                    CHECK (status IN (
                        'Pending', 'Approved', 'Rejected', 'Cancelled'
                    )),
                submitted_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                reviewed_by INTEGER,
                reviewed_at TEXT,
                reviewer_notes TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT,
                CHECK (end_date >= start_date),
                FOREIGN KEY (employee_id)
                    REFERENCES employees(id) ON DELETE RESTRICT,
                FOREIGN KEY (leave_type_id)
                    REFERENCES employee_leave_types(id) ON DELETE RESTRICT,
                FOREIGN KEY (reviewed_by)
                    REFERENCES employees(id) ON DELETE SET NULL
            )
        """)

        conn.execute("""
            CREATE INDEX idx_leave_requests_employee_dates
            ON employee_leave_requests(employee_id, start_date, end_date)
        """)
        conn.execute("""
            CREATE INDEX idx_leave_requests_status_dates
            ON employee_leave_requests(status, start_date, end_date)
        """)
        conn.execute("""
            CREATE INDEX idx_leave_balances_employee_year
            ON employee_leave_balances(employee_id, balance_year)
        """)

        conn.executemany(
            """
            INSERT INTO employee_leave_types
                (name, pay_policy, requires_attachment, is_active, notes)
            VALUES (?, ?, ?, 1, ?)
            """,
            DEFAULT_LEAVE_TYPES,
        )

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
                f"Backup: {backup_path}"
            )

        print(f"Migration completed successfully: {MIGRATION_NAME}")
        print("New tables: " + ", ".join(sorted(NEW_TABLES)))
        print("Seeded leave types: " + ", ".join(item[0] for item in DEFAULT_LEAVE_TYPES))
        print("No leave balances or employee requests were created.")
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
