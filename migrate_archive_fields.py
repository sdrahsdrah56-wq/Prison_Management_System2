"""
Safe, standalone archive migration for Prison Management System.
Run from the project root:
    python migrate_archive_fields.py

This script:
- Creates and verifies a fresh SQLite backup before changing anything.
- Adds only missing archive columns to the existing prisoners table.
- Records the migration in schema_migrations.
- Verifies integrity, foreign keys, and row counts.
It does NOT create tables, delete records, or modify related tables.
"""

from pathlib import Path
import sqlite3
import datetime
import sys

BASE_DIR = Path(__file__).resolve().parent
DATABASE_PATH = BASE_DIR / "prison_management.db"
BACKUP_DIR = BASE_DIR / "backups"
MIGRATION_NAME = "prisoner_archive_fields_v1"

NEW_COLUMNS = {
    "is_archived": "INTEGER NOT NULL DEFAULT 0",
    "archived_at": "TEXT",
    "archive_reason": "TEXT",
    "previous_status": "TEXT",
}


def connect_readonly(path: Path):
    return sqlite3.connect(f"file:{path.as_posix()}?mode=ro", uri=True)


def table_exists(conn, table_name):
    row = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
        (table_name,),
    ).fetchone()
    return row is not None


def main():
    if not DATABASE_PATH.is_file():
        raise RuntimeError(f"Database not found: {DATABASE_PATH}")

    BACKUP_DIR.mkdir(exist_ok=True)

    # Open the original database and perform pre-flight checks.
    conn = sqlite3.connect(str(DATABASE_PATH), timeout=30)
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        required = ("prisoners", "schema_migrations")
        missing_tables = [t for t in required if not table_exists(conn, t)]
        if missing_tables:
            raise RuntimeError(f"Required tables are missing: {missing_tables}")

        migration_cols = {
            row[1] for row in conn.execute("PRAGMA table_info(schema_migrations)")
        }
        if not {"migration_name", "applied_at"}.issubset(migration_cols):
            raise RuntimeError(
                "Unexpected schema_migrations structure; no changes were made."
            )

        prisoner_cols_before = {
            row[1] for row in conn.execute("PRAGMA table_info(prisoners)")
        }
        if "id" not in prisoner_cols_before or "status" not in prisoner_cols_before:
            raise RuntimeError(
                "Unexpected prisoners table structure; no changes were made."
            )

        integrity = conn.execute("PRAGMA integrity_check").fetchone()[0]
        if integrity != "ok":
            raise RuntimeError(f"Database integrity check failed: {integrity}")

        fk_errors = conn.execute("PRAGMA foreign_key_check").fetchall()
        if fk_errors:
            raise RuntimeError(
                f"Foreign-key check failed before migration: {fk_errors[:10]}"
            )

        # Record row counts for every existing user table for post-checks.
        table_names = [
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master "
                "WHERE type='table' AND name NOT LIKE 'sqlite_%' "
                "ORDER BY name"
            )
        ]
        row_counts_before = {
            name: conn.execute(f'SELECT COUNT(*) FROM "{name}"').fetchone()[0]
            for name in table_names
        }

        existing_records = conn.execute(
            "SELECT COUNT(*) FROM schema_migrations WHERE migration_name=?",
            (MIGRATION_NAME,),
        ).fetchone()[0]
        if existing_records > 1:
            raise RuntimeError(
                "Duplicate archive migration records found; no changes were made."
            )

        # Create a fresh verified backup immediately before migration.
        stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path = BACKUP_DIR / f"prison_management_pre_archive_migration_{stamp}.db"
        backup_conn = sqlite3.connect(str(backup_path))
        try:
            conn.backup(backup_conn)
            backup_conn.commit()
        finally:
            backup_conn.close()

        check_conn = connect_readonly(backup_path)
        try:
            backup_integrity = check_conn.execute("PRAGMA integrity_check").fetchone()[0]
            backup_prisoners = check_conn.execute(
                "SELECT COUNT(*) FROM prisoners"
            ).fetchone()[0]
        finally:
            check_conn.close()

        if backup_integrity != "ok":
            raise RuntimeError(
                f"Backup verification failed ({backup_integrity}); original unchanged."
            )
        if backup_prisoners != row_counts_before["prisoners"]:
            raise RuntimeError(
                "Backup prisoner count differs from source; original unchanged."
            )

        print(f"Verified backup: {backup_path}")
        print(f"Backup integrity: {backup_integrity}")
        print(f"Prisoner count before migration: {row_counts_before['prisoners']}")

        # Apply only the four requested columns, in a single transaction.
        conn.execute("BEGIN IMMEDIATE")
        current_cols = {
            row[1] for row in conn.execute("PRAGMA table_info(prisoners)")
        }
        added = []
        for column, definition in NEW_COLUMNS.items():
            if column not in current_cols:
                conn.execute(
                    f'ALTER TABLE prisoners ADD COLUMN "{column}" {definition}'
                )
                added.append(column)

        migration_count = conn.execute(
            "SELECT COUNT(*) FROM schema_migrations WHERE migration_name=?",
            (MIGRATION_NAME,),
        ).fetchone()[0]
        if migration_count == 0:
            conn.execute(
                "INSERT INTO schema_migrations (migration_name, applied_at) "
                "VALUES (?, ?)",
                (
                    MIGRATION_NAME,
                    datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                ),
            )

        # Ensure all requested columns now exist before committing.
        final_cols = {
            row[1] for row in conn.execute("PRAGMA table_info(prisoners)")
        }
        missing = set(NEW_COLUMNS) - final_cols
        if missing:
            raise RuntimeError(f"Archive columns missing after ALTER TABLE: {missing}")

        conn.commit()

        # Post-migration verification.
        integrity_after = conn.execute("PRAGMA integrity_check").fetchone()[0]
        fk_errors_after = conn.execute("PRAGMA foreign_key_check").fetchall()
        row_counts_after = {
            name: conn.execute(f'SELECT COUNT(*) FROM "{name}"').fetchone()[0]
            for name in table_names
        }

        if integrity_after != "ok":
            raise RuntimeError(
                f"Post-migration integrity check failed: {integrity_after}. "
                f"Keep the verified backup."
            )
        if fk_errors_after:
            raise RuntimeError(
                f"Post-migration foreign-key check failed: {fk_errors_after[:10]}. "
                f"Keep the verified backup."
            )
        changed_counts = {
            name: (row_counts_before[name], row_counts_after[name])
            for name in table_names
            if row_counts_before[name] != row_counts_after[name]
        }
        if changed_counts:
            raise RuntimeError(
                f"Unexpected table row-count changes: {changed_counts}. "
                f"Keep the verified backup."
            )

        print("Migration completed successfully.")
        print("Added columns:", added if added else "None (already present)")
        print("Migration record:", MIGRATION_NAME)
        print("Database integrity:", integrity_after)
        print("Foreign-key check: passed")
        print("Existing table row counts: unchanged")
        print("No prisoner records were deleted or rewritten.")

    except Exception:
        if conn.in_transaction:
            conn.rollback()
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        print("Do not continue to application code changes until reviewed.")
        sys.exit(1)
