# database.py
import sqlite3
from config import DB_NAME, COLUMNS

def setup_database():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    # Orders Table
    cols_def = []
    for col in COLUMNS:
        if col == "ID":
            cols_def.append(f'"{col}" TEXT PRIMARY KEY')
        else:
            cols_def.append(f'"{col}" TEXT')
    cursor.execute(f"CREATE TABLE IF NOT EXISTS orders ({', '.join(cols_def)})")
    
    # Notifications Table
    create_notif_sql = """
    CREATE TABLE IF NOT EXISTS notifications (
        order_id TEXT, 
        stage TEXT, 
        PRIMARY KEY (order_id, stage)
    )
    """
    cursor.execute(create_notif_sql)
    conn.commit()
    conn.close()

def get_all_orders():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM orders")
    rows = cursor.fetchall()
    conn.close()
    return rows

def insert_order(clean_row_values):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    placeholders = ", ".join(["?"] * len(COLUMNS))
    cursor.execute(f"INSERT INTO orders VALUES ({placeholders})", clean_row_values)
    conn.commit()
    conn.close()

def update_order(db_id, clean_row_values):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    set_clauses = ", ".join([f'"{col}" = ?' for col in COLUMNS])
    params = list(clean_row_values) + [db_id]
    cursor.execute(f"UPDATE orders SET {set_clauses} WHERE \"ID\" = ?", params)
    conn.commit()
    conn.close()

def delete_order(db_id):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute('DELETE FROM orders WHERE "ID" = ?', (db_id,))
    conn.commit()
    conn.close()

def get_confirmed_notifications():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM notifications")
    rows = cursor.fetchall()
    conn.close()
    return set(rows)

def save_confirmed_notifications(pending_notifs):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    for n in pending_notifs:
        cursor.execute("INSERT OR IGNORE INTO notifications VALUES (?, ?)", (n['id'], n['stage']))
    conn.commit()
    conn.close()