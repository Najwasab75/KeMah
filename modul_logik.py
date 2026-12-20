
import sqlite3
import tempfile
from pathlib import Path

# LOKASI DATABASE
DB_NAME = Path(tempfile.gettempdir()) / "kemah.db"


# KONEKSI DATABASE
def get_db():
    conn = sqlite3.connect(str(DB_NAME))
    conn.row_factory = sqlite3.Row
    return conn


# MEMBUAT TABEL JIKA BELUM ADA
def init_db():
    with get_db() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL
            )
        """)

        db.execute("""
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                kind TEXT NOT NULL,
                amount INTEGER NOT NULL,
                category TEXT,
                note TEXT,
                transaction_date TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(user_id) REFERENCES users(id)
            )
        """)


# FORMAT RUPIAH
def rupiah(value):
    return f"Rp{value:,.0f}".replace(",", ".")


# MENGHITUNG RINGKASAN KEUANGAN
def hitung_ringkasan(rows):
    income = sum(
        row["amount"] for row in rows if row["kind"] == "income"
    )

    expense = sum(
        row["amount"] for row in rows if row["kind"] == "expense"
    )

    balance = income - expense

    return income, expense, balance
