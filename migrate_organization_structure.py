from pathlib import Path
from datetime import datetime
import sqlite3
import sys

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "prison_management.db"
MIGRATION_NAME = "organization_structure_v1"


def table_exists(connection, name):
    return connection.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)
    ).fetchone() is not None


def run_migration():
    if not DB_PATH.exists():
        raise FileNotFoundError(f"Database not found: {DB_PATH}")

    connection = sqlite3.connect(DB_PATH)
    connection.execute("PRAGMA foreign_keys = ON")

    try:
        if not table_exists(connection, "schema_migrations"):
            raise RuntimeError("schema_migrations table is missing; refusing to guess the migration history.")

        migration_columns = {
            row[1] for row in connection.execute("PRAGMA table_info(schema_migrations)")
        }
        if not {"migration_name", "applied_at"}.issubset(migration_columns):
            raise RuntimeError("schema_migrations has an unexpected schema; no changes were made.")

        already_applied = connection.execute(
            "SELECT 1 FROM schema_migrations WHERE migration_name=?", (MIGRATION_NAME,)
        ).fetchone()
        if already_applied:
            print(f"Migration already applied: {MIGRATION_NAME}")
            print("No database changes were made.")
            return

        if not table_exists(connection, "employees"):
            raise RuntimeError("employees table is missing; no changes were made.")

        # Validate any pre-existing partial tables before touching the database.
        expected_columns = {
            "organization_units": {
                "id", "name", "unit_type", "parent_id", "manager_employee_id",
                "description", "is_active", "created_at",
            },
            "employee_assignments": {
                "id", "employee_id", "unit_id", "job_title", "direct_manager_id",
                "start_date", "end_date", "is_current", "notes", "created_at",
            },
        }
        for table_name, expected in expected_columns.items():
            if table_exists(connection, table_name):
                present = {row[1] for row in connection.execute(f'PRAGMA table_info("{table_name}")')}
                if not expected.issubset(present):
                    raise RuntimeError(
                        f"Existing table {table_name} does not match the expected structure. "
                        "No changes were made; manual review is required."
                    )

        backup_dir = BASE_DIR / "backups"
        backup_dir.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path = backup_dir / f"prison_management_before_org_{timestamp}.db"
        backup_connection = sqlite3.connect(backup_path)
        try:
            connection.backup(backup_connection)
        finally:
            backup_connection.close()

        try:
            connection.execute("BEGIN IMMEDIATE")
            connection.execute("""
                CREATE TABLE IF NOT EXISTS organization_units (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    unit_type TEXT NOT NULL CHECK (
                        unit_type IN ('الإدارة', 'مديرية', 'قسم', 'شعبة', 'وحدة')
                    ),
                    parent_id INTEGER NULL,
                    manager_employee_id INTEGER NULL,
                    description TEXT,
                    is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (parent_id) REFERENCES organization_units(id) ON DELETE RESTRICT,
                    FOREIGN KEY (manager_employee_id) REFERENCES employees(id) ON DELETE SET NULL
                )
            """)
            connection.execute("""
                CREATE TABLE IF NOT EXISTS employee_assignments (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    employee_id INTEGER NOT NULL,
                    unit_id INTEGER NOT NULL,
                    job_title TEXT,
                    direct_manager_id INTEGER NULL,
                    start_date TEXT NOT NULL,
                    end_date TEXT,
                    is_current INTEGER NOT NULL DEFAULT 1 CHECK (is_current IN (0, 1)),
                    notes TEXT,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (employee_id) REFERENCES employees(id) ON DELETE RESTRICT,
                    FOREIGN KEY (unit_id) REFERENCES organization_units(id) ON DELETE RESTRICT,
                    FOREIGN KEY (direct_manager_id) REFERENCES employees(id) ON DELETE SET NULL,
                    CHECK (end_date IS NULL OR end_date >= start_date)
                )
            """)
            connection.execute("""
                CREATE UNIQUE INDEX IF NOT EXISTS ux_org_unit_root_name
                ON organization_units(name) WHERE parent_id IS NULL
            """)
            connection.execute("""
                CREATE UNIQUE INDEX IF NOT EXISTS ux_org_unit_child_name
                ON organization_units(name, parent_id) WHERE parent_id IS NOT NULL
            """)
            connection.execute("""
                CREATE UNIQUE INDEX IF NOT EXISTS ux_employee_one_current_assignment
                ON employee_assignments(employee_id) WHERE is_current = 1
            """)
            connection.execute("""
                CREATE INDEX IF NOT EXISTS ix_employee_assignments_unit_current
                ON employee_assignments(unit_id, is_current)
            """)

            # Create one neutral root node. Existing employees are deliberately not assigned automatically.
            connection.execute("""
                INSERT INTO organization_units (name, unit_type, description, is_active)
                SELECT 'إدارة السجن', 'الإدارة', 'الجذر الرئيسي للهيكل التنظيمي', 1
                WHERE NOT EXISTS (
                    SELECT 1 FROM organization_units
                    WHERE parent_id IS NULL AND name='إدارة السجن'
                )
            """)
            connection.execute(
                "INSERT INTO schema_migrations (migration_name, applied_at) VALUES (?, CURRENT_TIMESTAMP)",
                (MIGRATION_NAME,),
            )
            connection.commit()
        except Exception:
            connection.rollback()
            raise

        integrity = connection.execute("PRAGMA integrity_check").fetchone()[0]
        foreign_key_issues = connection.execute("PRAGMA foreign_key_check").fetchall()
        print(f"Migration completed successfully: {MIGRATION_NAME}")
        print(f"Backup: {backup_path}")
        print("New tables: organization_units, employee_assignments")
        print("Indexes: unique active assignment per employee; unique unit names within parent")
        print(f"Integrity check: {integrity}")
        print(f"Foreign-key check: {'OK' if not foreign_key_issues else foreign_key_issues}")
        print("Existing employees and role tables were not modified.")
        if integrity != "ok" or foreign_key_issues:
            raise RuntimeError("Post-migration database checks reported a problem. Keep the backup and stop using the app until reviewed.")
    finally:
        connection.close()


if __name__ == "__main__":
    try:
        run_migration()
    except Exception as exc:
        print(f"MIGRATION FAILED: {exc}")
        sys.exit(1)
