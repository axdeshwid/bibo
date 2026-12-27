"""SQLite benchmark baseline: insert 2,000 rows in one transaction and read 200 pages of 50 rows."""

import sqlite3

connection = sqlite3.connect(":memory:")
connection.execute(
    "CREATE TABLE items (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, value INTEGER NOT NULL)"
)
with connection:
    for i in range(2000):
        connection.execute("INSERT INTO items (name, value) VALUES (?, ?)", ("item" + str(i), i))

page_total = 0
first = ""
last = 0
for i in range(200):
    rows = connection.execute(
        "SELECT id, name, value FROM items WHERE value >= ? ORDER BY id LIMIT 50", (0,)
    ).fetchall()
    page_total += len(rows)
    if i == 0:
        first = rows[0][1]
        last = rows[-1][2]
summary = connection.execute("SELECT count(*) AS n, sum(value) AS total FROM items").fetchone()
last_id = connection.execute("SELECT last_insert_rowid()").fetchone()[0]
print(summary[0], summary[1], page_total, first, last, last_id)
connection.close()
