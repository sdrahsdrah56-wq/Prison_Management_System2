from pathlib import Path
from datetime import datetime
import sqlite3
import sys

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "prison_management.db"
BACKUP_DIR = BASE_DIR / "backups"
MIGRATION_NAME = "military_personnel_v1"

def stop(message):
    print(f"\nSTOP: {message}")
    sys.exit(1)

if not DB_PATH.exists():
    stop(f"Database not found: {DB_PATH}")

BACKUP_DIR.mkdir(exist_ok=True)
stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
BACKUP_PATH = BACKUP_DIR / f"prison_management_before_military_{stamp}.db"

source = sqlite3.connect(DB_PATH)
backup = sqlite3.connect(BACKUP_PATH)
try:
    source.backup(backup)
finally:
    backup.close()

# Verify the backup can be opened and passes SQLite integrity check.
check_backup = sqlite3.connect(BACKUP_PATH)
try:
    backup_integrity = check_backup.execute("PRAGMA integrity_check").fetchone()[0]
finally:
    check_backup.close()

if backup_integrity != "ok":
    stop(f"Backup integrity check failed: {backup_integrity}")

print(f"Backup created: {BACKUP_PATH}")

conn = sqlite3.connect(DB_PATH)
conn.execute("PRAGMA foreign_keys = ON")

try:
    tables = {
        row[0] for row in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()
    }

    if "employees" not in tables or "schema_migrations" not in tables:
        stop("Required tables employees/schema_migrations were not found.")

    if "military_personnel" in tables:
        stop("Table military_personnel already exists. No changes were made.")

    existing_migration = conn.execute(
        "SELECT 1 FROM schema_migrations WHERE migration_name = ?",
        (MIGRATION_NAME,)
    ).fetchone()
    if existing_migration:
        stop("Migration record already exists but table is missing. Manual review required.")

    employee_count_before = conn.execute(
        "SELECT COUNT(*) FROM employees"
    ).fetchone()[0]

    conn.execute("BEGIN IMMEDIATE")

    conn.execute("""
        CREATE TABLE military_personnel (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            employee_id INTEGER NOT NULL UNIQUE,
            military_number TEXT UNIQUE,
            rank TEXT,
            category TEXT NOT NULL
                CHECK (category IN ('Officer', 'Enlisted')),
            department TEXT,
            position TEXT,
            status TEXT NOT NULL DEFAULT 'Active'
                CHECK (status IN ('Active', 'Inactive')),
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (employee_id)
                REFERENCES employees(id)
                ON UPDATE CASCADE
                ON DELETE RESTRICT
        )
    """)

    conn.execute("""
        CREATE INDEX ix_military_personnel_category
        ON military_personnel(category)
    """)

    conn.execute("""
        CREATE INDEX ix_military_personnel_status
        ON military_personnel(status)
    """)

    conn.execute("""
        INSERT INTO schema_migrations (migration_name)
        VALUES (?)
    """, (MIGRATION_NAME,))

    conn.commit()

    # Read-only verification after commit.
    tables_after = {
        row[0] for row in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()
    }
    employee_count_after = conn.execute(
        "SELECT COUNT(*) FROM employees"
    ).fetchone()[0]
    integrity = conn.execute("PRAGMA integrity_check").fetchone()[0]
    foreign_key_errors = conn.execute("PRAGMA foreign_key_check").fetchall()
    migration = conn.execute(
        "SELECT migration_name FROM schema_migrations WHERE migration_name = ?",
        (MIGRATION_NAME,)
    ).fetchone()

    if "military_personnel" not in tables_after:
        stop("Verification failed: military_personnel table is missing.")
    if employee_count_after != employee_count_before:
        stop("Verification failed: employees count changed.")
    if integrity != "ok":
        stop(f"Database integrity check failed: {integrity}")
    if foreign_key_errors:
        stop(f"Foreign key check failed: {foreign_key_errors}")
    if not migration:
        stop("Migration record was not found after commit.")

    print("\nSUCCESS: military_personnel table created and verified.")
    print(f"Employees before/after: {employee_count_before}/{employee_count_after}")
    print(f"Migration: {MIGRATION_NAME}")
    print(f"Integrity: {integrity}")
    print(f"Foreign keys: {foreign_key_errors}")
    print(f"Backup: {BACKUP_PATH}")

except Exception:
    if conn.in_transaction:
        conn.rollback()
    raise
finally:
    conn.close()
