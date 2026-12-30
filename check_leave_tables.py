import sqlite3

db = sqlite3.connect(
    "file:prison_management.db?mode=ro",
    uri=True
)

names = db.execute("""
    SELECT name
    FROM sqlite_master
    WHERE type = 'table'
      AND (
        name LIKE '%leave%'
        OR name LIKE '%vacation%'
        OR name LIKE '%permission%'
      )
    ORDER BY name
""").fetchall()

print("TABLES:", names)

for row in names:
    name = row[0]
    print("\nTABLE:", name)
    print("COLUMNS:", [
        col[1] for col in db.execute(
            'PRAGMA table_info("' + name + '")'
        )
    ])

db.close()
