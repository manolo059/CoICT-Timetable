import os
import psycopg2
from werkzeug.security import generate_password_hash

print("--- Setting up CoICT Database Schema (PostgreSQL) ---")

db_url = os.environ.get('DATABASE_URL', 'postgresql://username:password@localhost/coict_app')
conn = psycopg2.connect(db_url)
cursor = conn.cursor()

cursor.execute('DROP TABLE IF EXISTS timetable')
cursor.execute('DROP TABLE IF EXISTS users')

cursor.execute('''
    CREATE TABLE users (
        id SERIAL PRIMARY KEY,
        username TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        phone_number TEXT NOT NULL -- Stores numbers in international format (e.g., +2557XXXXXXXX)
    )
''')

cursor.execute('''
    CREATE TABLE timetable (
        id SERIAL PRIMARY KEY,
        user_id INTEGER NOT NULL REFERENCES users (id),
        day TEXT NOT NULL,
        time_slot TEXT NOT NULL,
        class_info TEXT NOT NULL
    )
''')

# Mock data for testing - remove or change these before going fully live
cursor.execute(
    "INSERT INTO users (username, password, phone_number) VALUES (%s, %s, %s)",
    ("student_alpha", generate_password_hash("pass123"), "+255700000001")
)
cursor.execute(
    "INSERT INTO users (username, password, phone_number) VALUES (%s, %s, %s)",
    ("student_beta", generate_password_hash("pass456"), "+255700000002")
)

conn.commit()
conn.close()
print("--- Database created successfully ---")
