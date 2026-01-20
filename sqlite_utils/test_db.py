import sqlite3
import os

print("Current working directory:", os.getcwd())
print("Database exists:", os.path.isfile("chatbot.db"))

def list_tables():
    conn = sqlite3.connect("chatbot.db")
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = cursor.fetchall()
    conn.close()
    print("📋 Tables in chatbot.db:")
    for table in tables:
        print("-", table[0])

list_tables()
