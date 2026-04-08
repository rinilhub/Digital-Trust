import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import os
import re

DB_PATH = 'digital_trust.db'

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    # User table
    c.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            full_name TEXT,
            email TEXT,
            phone TEXT,
            role TEXT DEFAULT 'user',
            status TEXT DEFAULT 'pending',
            show_tutorial INTEGER DEFAULT 1,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # Add columns if they don't exist (for existing databases)
    try:
        c.execute("ALTER TABLE users ADD COLUMN full_name TEXT")
    except sqlite3.OperationalError:
        pass
    try:
        c.execute("ALTER TABLE users ADD COLUMN email TEXT")
    except sqlite3.OperationalError:
        pass
    try:
        c.execute("ALTER TABLE users ADD COLUMN phone TEXT")
    except sqlite3.OperationalError:
        pass
    try:
        c.execute("ALTER TABLE users ADD COLUMN show_tutorial INTEGER DEFAULT 1")
    except sqlite3.OperationalError:
        pass
    try:
        c.execute("ALTER TABLE users ADD COLUMN status TEXT DEFAULT 'approved'")
    except sqlite3.OperationalError:
        pass
    
    # Ensure existing users without status are set to 'approved'
    c.execute("UPDATE users SET status = 'approved' WHERE status IS NULL")
    
    # Activity table
    c.execute('''
        CREATE TABLE IF NOT EXISTS activities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            action TEXT NOT NULL,
            details TEXT,
            doc_id TEXT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')

    # Create default admin if not exists
    admin_exists = c.execute("SELECT * FROM users WHERE username = 'admin'").fetchone()
    if not admin_exists:
        admin_pass = generate_password_hash('admin123')
        c.execute("INSERT INTO users (username, password_hash, role, status) VALUES (?, ?, ?, ?)", 
                  ('admin', admin_pass, 'admin', 'approved'))
    
    conn.commit()
    conn.close()

def validate_email(email):
    """Validate email format. Returns True if valid."""
    if not email:
        return False
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return bool(re.match(pattern, email))

def validate_phone(phone):
    """Validate phone number. Must be digits with optional + prefix, 10-15 digits."""
    if not phone:
        return False
    cleaned = phone.replace(' ', '').replace('-', '').replace('(', '').replace(')', '')
    pattern = r'^\+?[0-9]{10,15}$'
    return bool(re.match(pattern, cleaned))

def add_user(username, password, full_name=None, email=None, phone=None, role='user', status='pending'):
    try:
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        password_hash = generate_password_hash(password)
        c.execute("INSERT INTO users (username, password_hash, full_name, email, phone, role, status, show_tutorial) VALUES (?, ?, ?, ?, ?, ?, ?, ?)", 
                  (username, password_hash, full_name, email, phone, role, status, 1))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()

def get_user(username):
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    user = c.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
    conn.close()
    return user

def get_user_by_id(user_id):
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    user = c.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    conn.close()
    return user

def log_activity(user_id, action, details=None, doc_id=None):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("INSERT INTO activities (user_id, action, details, doc_id) VALUES (?, ?, ?, ?)", 
              (user_id, action, details, doc_id))
    conn.commit()
    conn.close()

def get_user_activities(user_id):
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    activities = c.execute("SELECT * FROM activities WHERE user_id = ? ORDER BY timestamp DESC", (user_id,)).fetchall()
    conn.close()
    return activities

def get_all_users():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    users = c.execute("SELECT * FROM users").fetchall()
    conn.close()
    return users

def get_pending_users():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    users = c.execute("SELECT * FROM users WHERE status = 'pending' ORDER BY created_at DESC").fetchall()
    conn.close()
    return users

def approve_user(user_id):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("UPDATE users SET status = 'approved' WHERE id = ?", (user_id,))
    conn.commit()
    conn.close()

def reject_user(user_id):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("UPDATE users SET status = 'rejected' WHERE id = ?", (user_id,))
    conn.commit()
    conn.close()

def get_all_activities():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    activities = c.execute('''
        SELECT a.*, u.username 
        FROM activities a 
        LEFT JOIN users u ON a.user_id = u.id 
        ORDER BY a.timestamp DESC
    ''').fetchall()
    conn.close()
    return activities

def update_user_role(user_id, new_role):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("UPDATE users SET role = ? WHERE id = ?", (new_role, user_id))
    conn.commit()
    conn.close()

def update_tutorial_seen(user_id):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("UPDATE users SET show_tutorial = 0 WHERE id = ?", (user_id,))
    conn.commit()
    conn.close()

def delete_user(user_id):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("DELETE FROM activities WHERE user_id = ?", (user_id,))
    c.execute("DELETE FROM users WHERE id = ?", (user_id,))
    conn.commit()
    conn.close()

def get_analytics_summary():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    
    # Simple daily aggregation
    stats = c.execute('''
        SELECT DATE(timestamp) as date, 
               SUM(CASE WHEN action = 'UPLOAD' THEN 1 ELSE 0 END) as uploads,
               SUM(CASE WHEN action LIKE 'VERIFY%' THEN 1 ELSE 0 END) as verifies
        FROM activities 
        GROUP BY DATE(timestamp)
        ORDER BY DATE(timestamp) ASC
        LIMIT 30
    ''').fetchall()
    
    # Overall pie chart data
    totals = c.execute('''
        SELECT action, COUNT(*) as count 
        FROM activities 
        GROUP BY action
    ''').fetchall()
    
    conn.close()
    return {'daily': stats, 'totals': totals}

def get_user_documents(user_id):
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    # Find all successful uploads for this user
    docs = c.execute('''
        SELECT * FROM activities 
        WHERE user_id = ? AND action = 'UPLOAD'
        ORDER BY timestamp DESC
    ''', (user_id,)).fetchall()
    conn.close()
    return docs

if __name__ == '__main__':
    init_db()
