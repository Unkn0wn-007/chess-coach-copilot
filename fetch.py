import sqlite3

DB_PATH = "data/students.db"

conn = sqlite3.connect(DB_PATH)
cur = conn.cursor()

print("👥 Students:")
for row in cur.execute("SELECT id, name, rating, focus_area, goals FROM students"):
    print(row)

print("\n♟️ Repertoires:")
for row in cur.execute("SELECT id, student_id, name, fen, notes FROM repertoires"):
    print(row)

conn.close()
