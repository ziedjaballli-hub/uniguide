import sqlite3

c = sqlite3.connect("uniguide.db")
tables = c.execute("select name from sqlite_master where type='table'").fetchall()
for (t,) in tables:
    cur = c.execute(f"select * from {t}")
    rows = cur.fetchall()
    print("\n=== TABLE :", t, "-", len(rows), "ligne(s)")
    print([d[0] for d in cur.description])
    for r in rows[:10]:
        print(r)