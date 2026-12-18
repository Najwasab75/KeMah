
import streamlit as st
import sqlite3
from pathlib import Path
from datetime import date
from werkzeug.security import generate_password_hash, check_password_hash

# KONFIGURASI HALAMAN
st.set_page_config(
    page_title="KeMah - Keuangan Mahasiswa",
    page_icon="💰",
    layout="wide"
)

# LOKASI DATABASE ASLI
BASE_DIR = Path(__file__).parent
DB_NAME = BASE_DIR / "KeMah_Bootstrap_Flask_Starter" / "kemah.db"


# KONEKSI DATABASE
def get_db():
    conn = sqlite3.connect(DB_NAME)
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


init_db()


# FORMAT RUPIAH
def rupiah(value):
    return f"Rp{value:,.0f}".replace(",", ".")


# SESSION LOGIN
if "user_id" not in st.session_state:
    st.session_state.user_id = None

if "user_name" not in st.session_state:
    st.session_state.user_name = ""


# JUDUL APLIKASI
st.title("💰 KeMah")
st.caption("Keuangan Mahasiswa - Kelola pemasukan dan pengeluaranmu.")
st.divider()


# HALAMAN LOGIN DAN REGISTER
if st.session_state.user_id is None:

    login_tab, register_tab = st.tabs(["Login", "Register"])

    with login_tab:
        st.subheader("Selamat Datang Kembali")

        with st.form("login_form"):
            email = st.text_input("Email")
            password = st.text_input("Kata Sandi", type="password")
            login_button = st.form_submit_button(
                "Masuk",
                use_container_width=True
            )

        if login_button:
            with get_db() as db:
                user = db.execute(
                    "SELECT * FROM users WHERE email = ?",
                    (email.strip().lower(),)
                ).fetchone()

            if user and check_password_hash(user["password"], password):
                st.session_state.user_id = user["id"]
                st.session_state.user_name = user["name"]
                st.rerun()
            else:
                st.error("Email atau kata sandi belum sesuai.")

    with register_tab:
        st.subheader("Buat Akun KeMah")

        with st.form("register_form"):
            name = st.text_input("Nama Lengkap")
            new_email = st.text_input("Email")
            new_password = st.text_input(
                "Kata Sandi (minimal 6 karakter)",
                type="password"
            )
            register_button = st.form_submit_button(
                "Daftar",
                use_container_width=True
            )

        if register_button:
            if not name.strip() or not new_email.strip():
                st.error("Nama dan email wajib diisi.")
            elif len(new_password) < 6:
                st.error("Kata sandi minimal 6 karakter.")
            else:
                try:
                    with get_db() as db:
                        cursor = db.execute(
                            """INSERT INTO users(name, email, password)
                               VALUES (?, ?, ?)""",
                            (
                                name.strip(),
                                new_email.strip().lower(),
                                generate_password_hash(new_password)
                            )
                        )
                        st.session_state.user_id = cursor.lastrowid
                        st.session_state.user_name = name.strip()

                    st.success("Registrasi berhasil!")
                    st.rerun()

                except sqlite3.IntegrityError:
                    st.error("Email sudah terdaftar.")


# HALAMAN UTAMA SETELAH LOGIN
else:

    with st.sidebar:
        st.title("💰 KeMah")
        st.write(f"Halo, **{st.session_state.user_name}**!")
        st.divider()

        menu = st.radio(
            "Menu Navigasi",
            [
                "Dashboard",
                "Tambah Pemasukan",
                "Tambah Pengeluaran",
                "Riwayat Transaksi"
            ]
        )

        st.divider()

        if st.button("Keluar", use_container_width=True):
            st.session_state.user_id = None
            st.session_state.user_name = ""
            st.rerun()

    # MENGAMBIL DATA TRANSAKSI
    with get_db() as db:
        rows = db.execute(
            """SELECT * FROM transactions
               WHERE user_id = ?
               ORDER BY transaction_date DESC, id DESC""",
            (st.session_state.user_id,)
        ).fetchall()

    income = sum(
        row["amount"] for row in rows if row["kind"] == "income"
    )

    expense = sum(
        row["amount"] for row in rows if row["kind"] == "expense"
    )

    balance = income - expense

    # DASHBOARD
    if menu == "Dashboard":
        st.header("Dashboard Keuangan")
        st.write(f"Halo, {st.session_state.user_name}!")
        st.caption(date.today().strftime("%d-%m-%Y"))

        col1, col2, col3 = st.columns(3)

        col1.metric("Total Saldo", rupiah(balance))
        col2.metric("Total Pemasukan", rupiah(income))
        col3.metric("Total Pengeluaran", rupiah(expense))

        st.divider()
        st.subheader("Transaksi Terbaru")

        if rows:
            recent = [
                {
                    "Tanggal": row["transaction_date"],
                    "Jenis": "Pemasukan" if row["kind"] == "income" else "Pengeluaran",
                    "Kategori": row["category"],
                    "Catatan": row["note"],
                    "Nominal": rupiah(row["amount"])
                }
                for row in rows[:5]
            ]
            st.dataframe(recent, use_container_width=True)
        else:
            st.info("Belum ada transaksi. Yuk, catat transaksi pertamamu!")

    # FORM PEMASUKAN DAN PENGELUARAN
    elif menu in ["Tambah Pemasukan", "Tambah Pengeluaran"]:

        kind = "income" if menu == "Tambah Pemasukan" else "expense"

        st.header("➕ " + menu)

        with st.form("transaction_form"):
            amount = st.number_input(
                "Nominal (Rp)",
                min_value=0,
                step=1000
            )

            category = st.text_input("Kategori")
            note = st.text_area("Catatan")
            tx_date = st.date_input("Tanggal", value=date.today())

            save_button = st.form_submit_button(
                "Simpan Transaksi",
                use_container_width=True
            )

        if save_button:
            if amount <= 0:
                st.error("Nominal harus lebih dari 0.")
            elif not category.strip():
                st.error("Kategori wajib diisi.")
            else:
                with get_db() as db:
                    db.execute(
                        """INSERT INTO transactions
                           (user_id, kind, amount, category, note, transaction_date)
                           VALUES (?, ?, ?, ?, ?, ?)""",
                        (
                            st.session_state.user_id,
                            kind,
                            int(amount),
                            category.strip(),
                            note.strip(),
                            tx_date.isoformat()
                        )
                    )

                st.success("Transaksi berhasil disimpan!")
                st.rerun()

    # RIWAYAT TRANSAKSI
    elif menu == "Riwayat Transaksi":

        st.header("📋 Riwayat Transaksi")

        if rows:
            history = [
                {
                    "Tanggal": row["transaction_date"],
                    "Jenis": "Pemasukan" if row["kind"] == "income" else "Pengeluaran",
                    "Kategori": row["category"],
                    "Catatan": row["note"],
                    "Nominal": rupiah(row["amount"])
                }
                for row in rows
            ]

            st.dataframe(history, use_container_width=True)

        else:
            st.info("Belum ada riwayat transaksi.")
