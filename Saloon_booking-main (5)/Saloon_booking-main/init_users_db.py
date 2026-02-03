import sqlite3

conn = sqlite3.connect("database.db")
cursor = conn.cursor()

# Delete old users table (this removes all data in it)
cursor.execute("DROP TABLE IF EXISTS users")

# Create the new table with phone column
cursor.execute("""
CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    phone TEXT UNIQUE NOT NULL,
    password TEXT NOT NULL
)
""")

conn.commit()
conn.close()
print("Users table recreated with phone column!")
