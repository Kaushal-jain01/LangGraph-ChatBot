import sqlite3
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # up one level from sqlite_utils
DB_PATH = os.path.join(BASE_DIR, "chatbot.db")

def connect_db():
    """Connect to the SQLite database and return connection and cursor."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    return conn, cursor

# def create_thread_title_table():
#     """Create the thread_titles table if it doesn't already exist."""
#     conn, cursor = connect_db()
#     cursor.execute("""
#         CREATE TABLE IF NOT EXISTS thread_titles (
#             thread_id TEXT PRIMARY KEY,
#             title TEXT NOT NULL
#         )
#     """)
#     conn.commit()
#     conn.close()
#     print("✅ thread_titles table created (if it didn't already exist).")

def create_threads_table():
    """Create the threads table if it doesn't already exist."""
    conn, cursor = connect_db()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS mtd_threads (
            thread_id TEXT PRIMARY KEY,
            title TEXT,
            user_id TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()
    print("✅ threads table created (if it didn't already exist).")


def insert_thread_metadata(thread_id, user_id):
    """Insert a new thread without a title."""
    conn, cursor = connect_db()
    cursor.execute("""
        INSERT INTO mtd_threads (thread_id, user_id)
        VALUES (?, ?)
    """, (thread_id, user_id))
    conn.commit()
    conn.close()
    print(f"🆕 Inserted thread {thread_id} for user {user_id}")

def update_thread_title(thread_id, title):
    """Update the title of a specific thread."""
    conn, cursor = connect_db()
    cursor.execute("""
        UPDATE mtd_threads
        SET title = ?, updated_at = CURRENT_TIMESTAMP
        WHERE thread_id = ?
    """, (title, thread_id))
    conn.commit()
    conn.close()
    print(f"✏️ Updated title for thread {thread_id}")

def touch_thread(thread_id):
    """Update only the 'updated_at' timestamp of the thread."""
    conn, cursor = connect_db()
    cursor.execute("""
        UPDATE mtd_threads
        SET updated_at = CURRENT_TIMESTAMP
        WHERE thread_id = ?
    """, (thread_id,))
    conn.commit()
    conn.close()
    print(f"🔄 Touched thread {thread_id} (updated_at)")

def get_thread_title(thread_id):
    """Fetch the title of a specific thread by its ID."""
    conn, cursor = connect_db()
    cursor.execute("""
        SELECT title FROM mtd_threads WHERE thread_id = ?
    """, (thread_id,))
    row = cursor.fetchone()
    conn.close()

    if row:
        return row[0]  # could be None if title is NULL
    else:
        return None
    
def get_threads_by_userid(user_id):
    """Fetch all thread IDs for a given user, sorted by last updated."""
    conn, cursor = connect_db()
    cursor.execute("""
        SELECT thread_id FROM mtd_threads
        WHERE user_id = ?
        ORDER BY updated_at DESC
    """, (user_id,))
    rows = cursor.fetchall()
    conn.close()

    return [row[0] for row in rows]

def get_thread_updated_at(thread_id):
    conn, cursor = connect_db()
    cursor.execute("SELECT updated_at FROM mtd_threads WHERE thread_id = ?", (thread_id,))
    row = cursor.fetchone()
    conn.close()
    if row and row[0]:
        return row[0]  # timestamp string
    return "1970-01-01 00:00:00"  # fallback old date

# def insert_thread_title(thread_id, title):
#     """
#     Update the title of an existing thread.
#     Does not insert a new thread — assumes thread exists.
#     """
#     conn, cursor = connect_db()
#     cursor.execute("""
#         UPDATE mtd_threads
#         SET title = ?, updated_at = CURRENT_TIMESTAMP
#         WHERE thread_id = ?
#     """, (title, thread_id))
#     conn.commit()
#     conn.close()
#     print(f"✏️ Updated title for thread {thread_id}")


def delete_all_data():
    """Delete all data from all tables (schema is preserved)."""
    conn, cursor = connect_db()

    # Get all table names
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = cursor.fetchall()

    for (table,) in tables:
        print(f"🗑️ Deleting all rows from table: {table}")
        cursor.execute(f"DELETE FROM {table};")

    conn.commit()
    conn.close()
    print("✅ All data deleted from all tables (schemas preserved).")

def show_tables():
    """Debug function to show all tables in the DB."""
    conn, cursor = connect_db()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = cursor.fetchall()
    conn.close()

    if tables:
        print("📋 Tables in database:")
        for (table,) in tables:
            print(f" - {table}")
    else:
        print("⚠️ No tables found in the database.")

# def get_thread_title(thread_id):
#     conn = sqlite3.connect(DB_PATH)
#     cursor = conn.cursor()
#     cursor.execute("SELECT title FROM thread_titles WHERE thread_id = ?", (thread_id,))
#     result = cursor.fetchone()
#     conn.close()
#     return result[0] if result else thread_id  # fallback to thread_id if no title




# def insert_into_thread_title(thread_id, thread_title):
#     # Insert the result into the SQLite DB
#     conn = sqlite3.connect(DB_PATH)
#     cursor = conn.cursor()

#     cursor.execute("""
#         INSERT OR REPLACE INTO thread_titles (thread_id, title)
#         VALUES (?, ?)
#     """, (thread_id, thread_title))

#     conn.commit()
#     conn.close()

if __name__ == "__main__":
    print(f"📁 Using database at: {os.path.abspath(DB_PATH)}")

    # Uncomment the line below if you want to delete all data first
    delete_all_data()

    # Create the table
    # create_thread_title_table()

    create_threads_table()

    # Show tables for verification
    show_tables()
