import json
import sqlite3
import time
from config import DB_PATH


def get_conn():
    return sqlite3.connect(DB_PATH)


def auto_upgrade_db():
    conn = get_conn()
    try:
        cur = conn.cursor()
        cur.execute(
            """CREATE TABLE IF NOT EXISTS devices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE,
                rate_single REAL,
                rate_multi REAL
            )"""
        )
        cur.execute(
            """CREATE TABLE IF NOT EXISTS menu_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT,
                price REAL,
                stock INTEGER
            )"""
        )
        cur.execute(
            """CREATE TABLE IF NOT EXISTS session_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                device_name TEXT,
                play_mode TEXT,
                start_time TEXT,
                end_time TEXT,
                duration TEXT,
                device_cost REAL DEFAULT 0.0,
                orders_cost REAL DEFAULT 0.0,
                total_cost REAL DEFAULT 0.0,
                orders_details TEXT,
                single_cost REAL DEFAULT 0.0,
                multi_cost REAL DEFAULT 0.0,
                username TEXT DEFAULT 'Cashier',
                is_closed INTEGER DEFAULT 0
            )"""
        )
        for col_sql in (
            "ALTER TABLE session_history ADD COLUMN single_cost REAL DEFAULT 0.0",
            "ALTER TABLE session_history ADD COLUMN multi_cost REAL DEFAULT 0.0",
            "ALTER TABLE session_history ADD COLUMN username TEXT DEFAULT 'Cashier'",
            "ALTER TABLE session_history ADD COLUMN is_closed INTEGER DEFAULT 0",
        ):
            try:
                cur.execute(col_sql)
            except sqlite3.OperationalError:
                pass

        cur.execute(
            """CREATE TABLE IF NOT EXISTS active_sessions (
                device_name TEXT PRIMARY KEY,
                play_mode TEXT,
                session_start_str TEXT,
                accumulated_time REAL,
                cost_single REAL,
                cost_multi REAL,
                orders_json TEXT,
                time_limit REAL,
                state TEXT,
                current_rate REAL,
                last_sync_time REAL
            )"""
        )
        cur.execute(
            """CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE,
                password TEXT,
                role TEXT
            )"""
        )
        cur.execute("SELECT count(*) FROM users")
        if cur.fetchone()[0] == 0:
            cur.execute(
                "INSERT INTO users (username, password, role) VALUES ('admin', 'admin', 'Admin')"
            )
        cur.execute(
            """CREATE TABLE IF NOT EXISTS expenses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                description TEXT,
                amount REAL,
                date_str TEXT,
                username TEXT,
                is_closed INTEGER DEFAULT 0
            )"""
        )
        conn.commit()
    finally:
        conn.close()


# ==========================================
# Devices
# ==========================================
def get_devices():
    conn = get_conn()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id, name, rate_single, rate_multi FROM devices ORDER BY id ASC")
        return cur.fetchall()
    except Exception:
        return []
    finally:
        conn.close()


def device_name_exists(name):
    conn = get_conn()
    try:
        cur = conn.cursor()
        cur.execute("SELECT 1 FROM devices WHERE LOWER(TRIM(name)) = LOWER(?)", (name,))
        return cur.fetchone() is not None
    finally:
        conn.close()


def add_device_db(name, rate_single, rate_multi):
    conn = get_conn()
    try:
        conn.execute(
            "INSERT INTO devices (name, rate_single, rate_multi) VALUES (?, ?, ?)",
            (name, rate_single, rate_multi),
        )
        conn.commit()
    finally:
        conn.close()


def get_device_name_by_id(device_id):
    conn = get_conn()
    try:
        cur = conn.cursor()
        cur.execute("SELECT name FROM devices WHERE id = ?", (device_id,))
        row = cur.fetchone()
        return row[0] if row else None
    finally:
        conn.close()


def delete_device_db(device_id):
    conn = get_conn()
    try:
        conn.execute("DELETE FROM devices WHERE id = ?", (device_id,))
        conn.commit()
    finally:
        conn.close()


def update_device_db(device_id, rate_single, rate_multi):
    conn = get_conn()
    try:
        conn.execute(
            "UPDATE devices SET rate_single = ?, rate_multi = ? WHERE id = ?",
            (rate_single, rate_multi, device_id),
        )
        conn.commit()
    finally:
        conn.close()


# ==========================================
# Menu & Inventory
# ==========================================
def get_menu_items():
    conn = get_conn()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id, name, price, stock FROM menu_items")
        return cur.fetchall()
    except Exception:
        return []
    finally:
        conn.close()


def add_menu_item_db(name, price, stock):
    conn = get_conn()
    try:
        conn.execute(
            "INSERT INTO menu_items (name, price, stock) VALUES (?, ?, ?)",
            (name, price, stock),
        )
        conn.commit()
    finally:
        conn.close()


def delete_menu_item_db(item_id):
    conn = get_conn()
    try:
        conn.execute("DELETE FROM menu_items WHERE id = ?", (item_id,))
        conn.commit()
    finally:
        conn.close()


def update_menu_item_db(item_id, name, price, stock):
    conn = get_conn()
    try:
        conn.execute(
            "UPDATE menu_items SET name = ?, price = ?, stock = ? WHERE id = ?",
            (name, price, stock, item_id),
        )
        conn.commit()
    finally:
        conn.close()


def decrement_stock_atomic(item_id):
    """ينقص المخزون بمقدار 1 فقط إذا كان متاحاً، ويعيد True عند النجاح."""
    conn = get_conn()
    try:
        cur = conn.execute(
            "UPDATE menu_items SET stock = stock - 1 WHERE id = ? AND stock > 0",
            (item_id,),
        )
        conn.commit()
        return cur.rowcount > 0
    finally:
        conn.close()


def increment_stock(item_id, qty=1):
    conn = get_conn()
    try:
        conn.execute(
            "UPDATE menu_items SET stock = stock + ? WHERE id = ?",
            (qty, item_id),
        )
        conn.commit()
    finally:
        conn.close()


def restore_inventory_bulk(orders_list):
    if not orders_list:
        return
    conn = get_conn()
    try:
        for itm in orders_list:
            conn.execute(
                "UPDATE menu_items SET stock = stock + 1 WHERE id = ?",
                (itm["id"],),
            )
        conn.commit()
    finally:
        conn.close()


# ==========================================
# Active Sessions
# ==========================================
def save_active_session(
    device_name,
    play_mode,
    session_start_str,
    accumulated_time,
    cost_single,
    cost_multi,
    orders_list,
    time_limit,
    state,
    current_rate,
):
    conn = get_conn()
    try:
        orders_json = json.dumps(orders_list, ensure_ascii=False)
        conn.execute(
            """REPLACE INTO active_sessions (
                device_name, play_mode, session_start_str, accumulated_time,
                cost_single, cost_multi, orders_json, time_limit,
                state, current_rate, last_sync_time
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                device_name,
                play_mode,
                session_start_str,
                accumulated_time,
                cost_single,
                cost_multi,
                orders_json,
                time_limit,
                state,
                current_rate,
                time.time(),
            ),
        )
        conn.commit()
    finally:
        conn.close()


def clear_active_session(device_name):
    conn = get_conn()
    try:
        conn.execute("DELETE FROM active_sessions WHERE device_name = ?", (device_name,))
        conn.commit()
    finally:
        conn.close()


def get_active_sessions():
    conn = get_conn()
    try:
        cur = conn.cursor()
        cur.execute(
            """SELECT device_name, play_mode, session_start_str, accumulated_time,
                      cost_single, cost_multi, orders_json, time_limit,
                      state, current_rate, last_sync_time
               FROM active_sessions
               WHERE state IN ('RUNNING', 'PAUSED')"""
        )
        return cur.fetchall()
    except Exception:
        return []
    finally:
        conn.close()


def get_active_device_names():
    conn = get_conn()
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT device_name FROM active_sessions WHERE state IN ('RUNNING', 'PAUSED')"
        )
        return {row[0] for row in cur.fetchall()}
    finally:
        conn.close()


def is_device_active_in_db(device_name):
    conn = get_conn()
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT 1 FROM active_sessions WHERE device_name = ? AND state IN ('RUNNING', 'PAUSED')",
            (device_name,),
        )
        return cur.fetchone() is not None
    finally:
        conn.close()


# ==========================================
# Session History & Shift Closing
# ==========================================
def record_session_history(
    device_name,
    play_mode,
    start_time,
    end_time,
    duration,
    device_cost,
    orders_cost,
    total_cost,
    orders_list,
    single_cost,
    multi_cost,
    username,
):
    conn = get_conn()
    try:
        orders_json = json.dumps(orders_list, ensure_ascii=False)
        conn.execute(
            """INSERT INTO session_history (
                device_name, play_mode, start_time, end_time, duration,
                device_cost, orders_cost, total_cost, orders_details,
                single_cost, multi_cost, username, is_closed
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0)""",
            (
                device_name,
                play_mode,
                start_time,
                end_time,
                duration,
                device_cost,
                orders_cost,
                total_cost,
                orders_json,
                single_cost,
                multi_cost,
                username,
            ),
        )
        conn.commit()
    finally:
        conn.close()


def get_history_rows(date_like=None):
    conn = get_conn()
    try:
        cur = conn.cursor()
        query = (
            "SELECT id, device_name, play_mode, start_time, end_time, "
            "device_cost, orders_cost, total_cost, orders_details, username "
            "FROM session_history"
        )
        params = []
        if date_like:
            query += " WHERE start_time LIKE ?"
            params.append(f"%{date_like}%")
        query += " ORDER BY id DESC"
        cur.execute(query, params)
        return cur.fetchall()
    finally:
        conn.close()


def get_history_for_export(only_open=False):
    conn = get_conn()
    try:
        cur = conn.cursor()
        if only_open:
            cur.execute("SELECT * FROM session_history WHERE is_closed = 0 ORDER BY id DESC")
        else:
            cur.execute("SELECT * FROM session_history ORDER BY id DESC")
        rows = cur.fetchall()
        names = [desc[0] for desc in cur.description] if cur.description else []
        return names, rows
    finally:
        conn.close()


def delete_history_invoice(invoice_id):
    conn = get_conn()
    try:
        conn.execute("DELETE FROM session_history WHERE id = ?", (invoice_id,))
        conn.commit()
    finally:
        conn.close()


def clear_all_history():
    conn = get_conn()
    try:
        conn.execute("DELETE FROM session_history")
        conn.commit()
    finally:
        conn.close()


def get_open_shift_totals():
    conn = get_conn()
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT SUM(device_cost), SUM(orders_cost), SUM(total_cost) "
            "FROM session_history WHERE is_closed = 0"
        )
        res = cur.fetchone()
        d_cost = res[0] or 0
        o_cost = res[1] or 0
        t_cost = res[2] or 0
        cur.execute("SELECT SUM(amount) FROM expenses WHERE is_closed = 0")
        e_cost = cur.fetchone()[0] or 0
        return d_cost, o_cost, t_cost, e_cost
    finally:
        conn.close()


def close_open_shift():
    conn = get_conn()
    try:
        conn.execute("UPDATE session_history SET is_closed = 1 WHERE is_closed = 0")
        conn.execute("UPDATE expenses SET is_closed = 1 WHERE is_closed = 0")
        conn.commit()
    finally:
        conn.close()


# ==========================================
# Expenses
# ==========================================
def get_open_expenses():
    conn = get_conn()
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT id, description, amount, date_str, username "
            "FROM expenses WHERE is_closed = 0 ORDER BY id DESC"
        )
        return cur.fetchall()
    finally:
        conn.close()


def add_expense_db(description, amount, date_str, username):
    conn = get_conn()
    try:
        conn.execute(
            "INSERT INTO expenses (description, amount, date_str, username) VALUES (?, ?, ?, ?)",
            (description, amount, date_str, username),
        )
        conn.commit()
    finally:
        conn.close()


def delete_expense_db(expense_id):
    conn = get_conn()
    try:
        conn.execute("DELETE FROM expenses WHERE id = ?", (expense_id,))
        conn.commit()
    finally:
        conn.close()


# ==========================================
# Users
# ==========================================
def authenticate_user(username, password):
    conn = get_conn()
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT role FROM users WHERE username = ? AND password = ?",
            (username, password),
        )
        row = cur.fetchone()
        return row[0] if row else None
    finally:
        conn.close()


def get_users():
    conn = get_conn()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id, username, role FROM users")
        return cur.fetchall()
    finally:
        conn.close()


def add_user_db(username, password, role):
    conn = get_conn()
    try:
        conn.execute(
            "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
            (username, password, role),
        )
        conn.commit()
    finally:
        conn.close()


def delete_user_db(user_id):
    conn = get_conn()
    try:
        conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
        conn.commit()
    finally:
        conn.close()
