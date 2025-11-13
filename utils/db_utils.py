import sqlite3
import os

DB_PATH = os.path.join("data", "students.db")
os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)

def init_db():
    """Ensure DB and tables exist."""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
    CREATE TABLE IF NOT EXISTS students (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        rating INTEGER,
        focus_area TEXT,
        goals TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)
    c.execute("""
    CREATE TABLE IF NOT EXISTS repertoires (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER NOT NULL,
        name TEXT,
        fen TEXT,
        notes TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (student_id) REFERENCES students (id)
    )
    """)
    conn.commit()
    conn.close()

def add_student(name, rating, focus_area, goals):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute(
        "INSERT INTO students (name, rating, focus_area, goals) VALUES (?, ?, ?, ?)",
        (name, rating, focus_area, goals),
    )
    conn.commit()
    conn.close()

def get_students():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute(
        "SELECT id, name, rating, focus_area, goals, created_at FROM students ORDER BY id DESC"
    )
    rows = c.fetchall()
    conn.close()
    return rows

def delete_student(student_id):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("DELETE FROM repertoires WHERE student_id=?", (student_id,))
    c.execute("DELETE FROM students WHERE id=?", (student_id,))
    conn.commit()
    conn.close()
    
def add_repertoire(student_id, name, fen, notes):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute(
        "INSERT INTO repertoires (student_id, name, fen, notes) VALUES (?, ?, ?, ?)",
        (student_id, name, fen, notes),
    )
    conn.commit()
    conn.close()


def get_repertoires(student_id):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute(
        "SELECT id, name, fen, notes, created_at FROM repertoires WHERE student_id=? ORDER BY id DESC",
        (student_id,),
    )
    rows = c.fetchall()
    conn.close()
    return rows


def delete_repertoire(rep_id):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("DELETE FROM repertoires WHERE id=?", (rep_id,))
    conn.commit()
    conn.close()
