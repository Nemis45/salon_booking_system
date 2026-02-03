import sqlite3
import os

def migrate():
    # 1. Locate the correct database file
    # Priority 1: instance folder (Flask's default)
    # Priority 2: root folder
    if os.path.exists("instance/database.db"):
        db_path = "instance/database.db"
    else:
        db_path = "database.db"

    print(f"--- Database Migration Started ---")
    print(f"Targeting: {os.path.abspath(db_path)}")

    if not os.path.exists(db_path):
        print(f"❌ Error: Database file not found at {db_path}!")
        return

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # Helper function to check if a column exists
    def column_exists(table, column):
        cursor.execute(f"PRAGMA table_info({table})")
        columns = [info[1] for info in cursor.fetchall()]
        return column in columns

    # --- Update: Appointments Table ---
    
    # Add 'status'
    if not column_exists('appointments', 'status'):
        cursor.execute("ALTER TABLE appointments ADD COLUMN status TEXT DEFAULT 'upcoming'")
        print("✅ Added 'status' to appointments.")
    else:
        print("ℹ️ 'status' column already exists.")

    # Add 'payment_method'
    if not column_exists('appointments', 'payment_method'):
        cursor.execute("ALTER TABLE appointments ADD COLUMN payment_method TEXT DEFAULT 'Cash at Salon'")
        print("✅ Added 'payment_method' to appointments.")
    else:
        print("ℹ️ 'payment_method' column already exists.")

    # --- Update: Users Table ---

    # Add 'is_admin'
    if not column_exists('users', 'is_admin'):
        cursor.execute("ALTER TABLE users ADD COLUMN is_admin INTEGER DEFAULT 0")
        print("✅ Added 'is_admin' to users.")
    else:
        print("ℹ️ 'is_admin' column already exists.")

    conn.commit()
    conn.close()
    print("--- Migration Complete ---")

if __name__ == "__main__":
    migrate()