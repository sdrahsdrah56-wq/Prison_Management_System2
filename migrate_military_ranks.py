from pathlib import Path
from datetime import datetime
import shutil
import sqlite3
import sys

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "prison_management.db"
BACKUP_DIR = BASE_DIR / "backups"
MIGRATION_NAME = "military_ranks_v1"


def main():
    if not DB_PATH.exists():
        raise SystemExit(f"Database not found: {DB_PATH}")

    BACKUP_DIR.mkdir(exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = BACKUP_DIR / f"prison_management_before_ranks_{stamp}.db"
    shutil.copy2(DB_PATH, backup_path)
    print(f"Backup created: {backup_path}")

    con = sqlite3.connect(DB_PATH)
    try:
        con.execute("PRAGMA foreign_keys = ON")

        existing = con.execute(
            "SELECT 1 FROM schema_migrations WHERE migration_name = ?",
            (MIGRATION_NAME,)
        ).fetchone()
        if existing:
            print("Migration already applied. No changes made.")
            return

        tables = {
            row[0] for row in con.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
        }
        if "military_personnel" not in tables or "schema_migrations" not in tables:
            raise RuntimeError("Required tables are missing; database was not changed.")

        columns = {
            row[1] for row in con.execute(
                "PRAGMA table_info(military_personnel)"
            ).fetchall()
        }
        if "rank_id" in columns:
            raise RuntimeError(
                "rank_id already exists but migration record is missing. "
                "Stopped safely; do not rerun or edit the database manually."
            )

        con.execute("BEGIN IMMEDIATE")

        con.execute("""
            CREATE TABLE military_ranks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                category TEXT NOT NULL
                    CHECK (category IN ('Officer', 'Enlisted')),
                sort_order INTEGER NOT NULL DEFAULT 0,
                is_active INTEGER NOT NULL DEFAULT 1
                    CHECK (is_active IN (0, 1)),
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(name, category)
            )
        """)

        # Preserve every existing non-empty rank as a managed rank.
        old_ranks = con.execute("""
            SELECT DISTINCT TRIM(rank), category
            FROM military_personnel
            WHERE rank IS NOT NULL AND TRIM(rank) <> ''
            ORDER BY category, TRIM(rank)
        """).fetchall()

        for rank_name, category in old_ranks:
            if category not in ("Officer", "Enlisted"):
                raise RuntimeError(
                    f"Unexpected military category {category!r}; stopped safely."
                )
            con.execute("""
                INSERT OR IGNORE INTO military_ranks
                    (name, category, sort_order, is_active)
                VALUES (?, ?, 0, 1)
            """, (rank_name, category))

        con.execute("""
            ALTER TABLE military_personnel
            ADD COLUMN rank_id INTEGER
            REFERENCES military_ranks(id) ON DELETE RESTRICT
        """)

        con.execute("""
            UPDATE military_personnel
            SET rank_id = (
                SELECT r.id
                FROM military_ranks AS r
                WHERE r.name = TRIM(military_personnel.rank)
                  AND r.category = military_personnel.category
                LIMIT 1
            )
            WHERE rank IS NOT NULL AND TRIM(rank) <> ''
        """)

        con.execute(
            "INSERT INTO schema_migrations (migration_name) VALUES (?)",
            (MIGRATION_NAME,)
        )

        con.commit()

        integrity = con.execute("PRAGMA integrity_check").fetchone()[0]
        foreign_keys = con.execute("PRAGMA foreign_key_check").fetchall()
        rank_count = con.execute("SELECT COUNT(*) FROM military_ranks").fetchone()[0]
        personnel_count = con.execute(
            "SELECT COUNT(*) FROM military_personnel"
        ).fetchone()[0]
        linked_count = con.execute(
            "SELECT COUNT(*) FROM military_personnel WHERE rank_id IS NOT NULL"
        ).fetchone()[0]

        print("Migration committed.")
        print(f"Military ranks created: {rank_count}")
        print(f"Military personnel preserved: {personnel_count}")
        print(f"Existing personnel linked to ranks: {linked_count}")
        print(f"Integrity: {integrity}")
        print(f"Foreign key violations: {foreign_keys}")
        print(f"Backup: {backup_path}")

        if integrity != "ok" or foreign_keys:
            print("WARNING: verification reported a problem. Keep the backup.")
            sys.exit(2)

    except Exception:
        con.rollback()
        raise
    finally:
        con.close()


if __name__ == "__main__":
    main()
