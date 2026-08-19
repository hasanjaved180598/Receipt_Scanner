
import sqlite3
import os
from datetime import datetime

DB_PATH = os.path.join("data", "expenses.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS expenses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    vendor TEXT NOT NULL,
    amount REAL NOT NULL,
    date TEXT NOT NULL,
    category TEXT NOT NULL,
    raw_text TEXT,
    created_at TEXT NOT NULL
);
"""


def get_connection():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_connection()
    conn.execute(SCHEMA)
    conn.commit()
    conn.close()


def create_expense(vendor: str, amount: float, date: str, category: str, raw_text: str) -> int:
    conn = get_connection()
    cursor = conn.execute(
        """INSERT INTO expenses (vendor, amount, date, category, raw_text, created_at)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (vendor, amount, date, category, raw_text, datetime.utcnow().isoformat()),
    )
    conn.commit()
    expense_id = cursor.lastrowid
    conn.close()
    return expense_id


def update_expense(expense_id: int, vendor: str, amount: float, date: str, category: str):
    conn = get_connection()
    conn.execute(
        "UPDATE expenses SET vendor = ?, amount = ?, date = ?, category = ? WHERE id = ?",
        (vendor, amount, date, category, expense_id),
    )
    conn.commit()
    conn.close()


def delete_expense(expense_id: int):
    conn = get_connection()
    conn.execute("DELETE FROM expenses WHERE id = ?", (expense_id,))
    conn.commit()
    conn.close()


def list_expenses(category: str = None) -> list:
    conn = get_connection()
    if category:
        rows = conn.execute("SELECT * FROM expenses WHERE category = ? ORDER BY date DESC",
                             (category,)).fetchall()
    else:
        rows = conn.execute("SELECT * FROM expenses ORDER BY date DESC").fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_category_summary() -> list:
    conn = get_connection()
    rows = conn.execute(
        "SELECT category, SUM(amount) as total, COUNT(*) as count FROM expenses GROUP BY category ORDER BY total DESC"
    ).fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_monthly_summary() -> list:
    conn = get_connection()
    rows = conn.execute(
        """SELECT strftime('%Y-%m', date) as month, SUM(amount) as total
           FROM expenses GROUP BY month ORDER BY month ASC"""
    ).fetchall()
    conn.close()
    return [dict(row) for row in rows]


if __name__ == "__main__":
    init_db()
    print(f"Database initialized at {DB_PATH}")
