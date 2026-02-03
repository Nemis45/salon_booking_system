import sqlite3
import os

db_path = 'database.db'

print(f"Checking for database at: {os.path.abspath(db_path)}")

if not os.path.exists(db_path):
    print("❌ Error: database.db file not found in this folder!")
else:
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        print("Attempting to add column...")
        cursor.execute("ALTER TABLE appointments ADD COLUMN payment_method TEXT DEFAULT 'Cash';")
        
        conn.commit()
        conn.close()
        print("✅ Success: 'payment_method' column added successfully!")
    except sqlite3.OperationalError as e:
        if "duplicate column name" in str(e).lower():
            print("⚠️ Note: The column already exists. You are good to go!")
        else:
            print(f"❌ SQL Error: {e}")
    except Exception as e:
        print(f"❌ General Error: {e}")