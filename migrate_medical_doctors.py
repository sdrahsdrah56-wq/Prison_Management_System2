"""
Safe, standalone migration for the Prison Management System.

Adds ONLY:
  - doctors
  - doctor_shifts
and records the migration in the existing schema_migrations table.

Run from the project root:
    python migrate_medical_doctors.py

The script:
  - refuses to proceed if the database or expected migration table is missing;
  - refuses partial/pre-existing medical tables rather than guessing;
  - creates and verifies a timestamped SQLite backup first;
  - uses a transaction and preserves all existing tables and rows;
  - checks SQLite integrity and foreign keys after migration.

This script does not create doctor records or change existing medical_records.
"""

from datetime import datetime
from pathlib import Path
import sqlite3
import sys


DB_PATH = Path(__file__).resolve().parent / "prison_management.db"
BACKUP_DIR = Path(__file__).resolve().parent / "backups"
MIGRATION_NAME = "medical_doctors_shifts_v1"

EXPECTED_EXISTING_TABLES = {
    "audit_logs", "cells", "court_cases", "deaths", "employee_roles",
    "employees", "medical_records", "prison_movements", "prisoners",
    "releases", "roles", "schema_migrations", "visits",
}


def table_names(conn):
    rows = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table'"
    ).fetchall()
    return {row[0] for row in rows}


def row_counts(conn, names):
    counts = {}
    for name in sorted(names):
        # Table names come from sqlite_master, not user input.
        escaped = name.replace('"', '""')
        counts[name] = conn.execute(
            f'SELECT COUNT(*) FROM "{escaped}"'
        ).fetchone()[0]
    return counts


def make_verified_backup():
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = BACKUP_DIR / f"prison_management_before_medical_{stamp}.db"

    source = sqlite3.connect(str(DB_PATH))
    target = sqlite3.connect(str(backup_path))
    try:
        source.backup(target)
        result = target.execute("PRAGMA integrity_check").fetchone()[0]
        if result != "ok":
            raise RuntimeError(f"Backup integrity check failed: {result}")
    finally:
        target.close()
        source.close()

    if not backup_path.exists() or backup_path.stat().st_size == 0:
        raise RuntimeError("Backup file was not created correctly.")
    return backup_path


def main():
    print("Prison Management System — Medical tables migration")
    print(f"Database: {DB_PATH}")

    if not DB_PATH.exists():
        raise RuntimeError("Database file not found. No changes were made.")

    conn = sqlite3.connect(str(DB_PATH), timeout=30)
    conn.execute("PRAGMA foreign_keys = ON")

    try:
        existing = table_names(conn)
        missing = EXPECTED_EXISTING_TABLES - existing
        if missing:
            raise RuntimeError(
                "Expected existing tables are missing: "
                + ", ".join(sorted(missing))
                + ". No changes were made."
            )

        applied = conn.execute(
            "SELECT COUNT(*) FROM schema_migrations WHERE migration_name = ?",
            (MIGRATION_NAME,),
        ).fetchone()[0]

        medical_tables = {"doctors", "doctor_shifts"}
        present_medical = medical_tables & existing

        if applied:
            if present_medical == medical_tables:
                print("This migration is already applied. Nothing to do.")
                return
            raise RuntimeError(
                "Migration is recorded, but one or both medical tables are "
                "missing. Manual inspection is required. No changes were made."
            )

        if present_medical:
            raise RuntimeError(
                "One or both target tables already exist without this migration "
                "record. To avoid overwriting or guessing, no changes were made."
            )

        existing_counts_before = row_counts(conn, EXPECTED_EXISTING_TABLES)
        print("\nExisting table row counts checked.")
        print("Creating and verifying a backup before any database change...")

        backup_path = make_verified_backup()
        print(f"Verified backup: {backup_path}")

        try:
            conn.execute("BEGIN IMMEDIATE")

            conn.execute("""
                CREATE TABLE doctors (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    full_name TEXT NOT NULL,
                    specialty TEXT,
                    phone TEXT,
                    license_number TEXT,
                    status TEXT NOT NULL DEFAULT 'Active'
                        CHECK (status IN ('Active', 'Inactive')),
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    CHECK (length(trim(full_name)) > 0)
                )
            """)

            conn.execute("""
                CREATE TABLE doctor_shifts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    doctor_id INTEGER NOT NULL,
                    day_of_week INTEGER NOT NULL
                        CHECK (day_of_week BETWEEN 0 AND 6),
                    shift_name TEXT NOT NULL,
                    start_time TEXT NOT NULL,
                    end_time TEXT NOT NULL,
                    effective_from TEXT NOT NULL,
                    effective_to TEXT,
                    status TEXT NOT NULL DEFAULT 'Active'
                        CHECK (status IN ('Active', 'Cancelled')),
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (doctor_id)
                        REFERENCES doctors(id) ON DELETE RESTRICT,
                    CHECK (length(trim(shift_name)) > 0),
                    CHECK (
                        length(start_time) = 5
                        AND start_time GLOB '[0-2][0-9]:[0-5][0-9]'
                        AND substr(start_time, 1, 2) BETWEEN '00' AND '23'
                    ),
                    CHECK (
                        length(end_time) = 5
                        AND end_time GLOB '[0-2][0-9]:[0-5][0-9]'
                        AND substr(end_time, 1, 2) BETWEEN '00' AND '23'
                    ),
                    CHECK (start_time <> end_time),
                    CHECK (
                        effective_to IS NULL
                        OR effective_to >= effective_from
                    )
                )
            """)

            conn.execute("""
                CREATE INDEX idx_doctor_shifts_doctor_day
                ON doctor_shifts (doctor_id, day_of_week, status)
            """)
            conn.execute("""
                CREATE INDEX idx_doctor_shifts_effective_dates
                ON doctor_shifts (effective_from, effective_to)
            """)

            conn.execute(
                """
                INSERT INTO schema_migrations (migration_name, applied_at)
                VALUES (?, CURRENT_TIMESTAMP)
                """,
                (MIGRATION_NAME,),
            )

            # Verify expected objects and relational integrity before commit.
            now_tables = table_names(conn)
            if not medical_tables.issubset(now_tables):
                raise RuntimeError("One or both new tables were not created.")

            fk_errors = conn.execute("PRAGMA foreign_key_check").fetchall()
            if fk_errors:
                raise RuntimeError(
                    f"Foreign-key check failed: {fk_errors[:5]}"
                )

            integrity = conn.execute("PRAGMA integrity_check").fetchone()[0]
            if integrity != "ok":
                raise RuntimeError(f"Integrity check failed: {integrity}")

            conn.commit()

        except Exception:
            conn.rollback()
            raise

        # Verify that all pre-existing tables retain their row counts.
        existing_counts_after = row_counts(conn, EXPECTED_EXISTING_TABLES)
        changed = {
            name: (existing_counts_before[name], existing_counts_after[name])
            for name in EXPECTED_EXISTING_TABLES
            if existing_counts_before[name] != existing_counts_after[name]
        }
        if changed:
            raise RuntimeError(
                "A pre-existing table row count changed unexpectedly: "
                + repr(changed)
                + f". A pre-migration backup is available at {backup_path}"
            )

        print("\nSUCCESS: migration completed.")
        print("Added tables: doctors, doctor_shifts")
        print("Existing table row counts: unchanged")
        print("SQLite integrity: ok")
        print("Foreign-key check: passed")
        print(f"Backup: {backup_path}")
        print("\nNo doctor records were inserted.")
        print("No existing medical_records were modified.")

    finally:
        conn.close()


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"\nSTOPPED: {exc}")
        print("Do not rerun repeatedly; send this output for review.")
        sys.exit(1)
