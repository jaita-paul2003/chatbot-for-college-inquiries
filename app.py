from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3, re
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = 'your_secret_key'

# ------------------- Database Initialization -------------------
def init_db():
    conn = sqlite3.connect('database.db')
    c = conn.cursor()

    # Users table
    c.execute('''CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE,
                    password TEXT,
                    email TEXT)''')

    # Chatbot responses (keyword-based)
    c.execute('''CREATE TABLE IF NOT EXISTS bot_responses (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    keyword TEXT UNIQUE,
                    response TEXT NOT NULL)''')

    # Chat history
    c.execute('''CREATE TABLE IF NOT EXISTS chat_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT,
                message TEXT,
                response TEXT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP)''')

    conn.commit()
    conn.close()

# ------------------- Password Security -------------------
def is_strong_password(password):
    if (len(password) < 8 or
        not re.search(r"[A-Z]", password) or
        not re.search(r"[a-z]", password) or
        not re.search(r"[0-9]", password) or
        not re.search(r"[@$!%*?&#]", password)):
        return False
    return True

# ------------------- Routes -------------------
@app.route('/')
def home():
    return render_template('home.html')

# ------------------- Signup -------------------
@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        email = request.form['email']

        if not is_strong_password(password):
            flash("Password must be at least 8 characters long, include uppercase, lowercase, number, and special character.")
            return redirect(url_for('signup'))

        hashed_password = generate_password_hash(password)

        conn = sqlite3.connect('database.db')
        c = conn.cursor()
        try:
            c.execute("INSERT INTO users (username, password, email) VALUES (?, ?, ?)",
                      (username, hashed_password, email))
            conn.commit()
            flash('Account created. Please log in.')
            return redirect(url_for('login'))
        except:
            flash('Username already exists.')
        conn.close()
    return render_template('signup.html')

# ------------------- Login -------------------
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        conn = sqlite3.connect('database.db')
        c = conn.cursor()
        c.execute("SELECT password FROM users WHERE username=?", (username,))
        user = c.fetchone()
        conn.close()
        if user and check_password_hash(user[0], password):
            session['username'] = username
            return redirect(url_for('chatbot'))
        else:
            flash('Invalid credentials.')
    return render_template('login.html')

# ------------------- Forgot Password -------------------
@app.route('/forgot', methods=['GET', 'POST'])
def forgot():
    if request.method == 'POST':
        email = request.form['email']
        new_password = request.form['new_password']

        if not is_strong_password(new_password):
            flash("Password must be at least 8 characters long, include uppercase, lowercase, number, and special character.")
            return redirect(url_for('forgot'))

        hashed_password = generate_password_hash(new_password)

        conn = sqlite3.connect('database.db')
        c = conn.cursor()
        c.execute("UPDATE users SET password=? WHERE email=?", (hashed_password, email))
        conn.commit()
        if c.rowcount > 0:
            flash('Password updated. Please log in.')
            return redirect(url_for('login'))
        else:
            flash('Email not found.')
        conn.close()
    return render_template('forgot_password.html')

# ------------------- Change Password -------------------
@app.route('/change', methods=['GET', 'POST'])
def change():
    if request.method == 'POST':
        username = session.get('username')
        old = request.form['old']
        new = request.form['new']

        if not is_strong_password(new):
            flash("Password must be at least 8 characters long, include uppercase, lowercase, number, and special character.")
            return redirect(url_for('change'))

        conn = sqlite3.connect('database.db')
        c = conn.cursor()
        c.execute("SELECT password FROM users WHERE username=?", (username,))
        user = c.fetchone()
        if user and check_password_hash(user[0], old):
            hashed_new = generate_password_hash(new)
            c.execute("UPDATE users SET password=? WHERE username=?", (hashed_new, username))
            conn.commit()
            flash('Password changed.')
        else:
            flash('Incorrect old password.')
        conn.close()
    return render_template('change_password.html')

# ------------------- Chatbot Page -------------------
@app.route('/chatbot')
def chatbot():
    if 'username' in session:
        return render_template('chatbot.html')
    return redirect(url_for('login'))

# ------------------- Chatbot Reply -------------------
@app.route('/get', methods=['POST'])
def get_bot_response():
    if 'username' not in session:
        return "Please log in to use the chatbot."
    
    username = session['username']
    msg = request.form['msg'].lower()
    
    conn = sqlite3.connect('database.db')
    c = conn.cursor()
    
    # ✅ Fetch all keyword-based responses
    c.execute("SELECT keyword, response FROM bot_responses")
    responses = c.fetchall()

    bot_response = "Sorry, I didn't understand that. Please contact admin."
    for keyword, response in responses:
        if keyword in msg:   # ✅ keyword match
            bot_response = response
            break
    
    # Save chat history
    c.execute("INSERT INTO chat_history (username, message, response) VALUES (?, ?, ?)",
              (username, msg, bot_response))
    conn.commit()
    conn.close()

    return bot_response

# ------------------- Chat History -------------------
@app.route('/history')
def history():
    if 'username' not in session:
        return redirect(url_for('login'))
    
    username = session['username']
    conn = sqlite3.connect('database.db')
    c = conn.cursor()
    c.execute("SELECT message, response, timestamp FROM chat_history WHERE username = ? ORDER BY timestamp DESC", (username,))
    chats = c.fetchall()
    conn.close()

    return render_template('history.html', chats=chats)

# ------------------- Logout -------------------
@app.route('/logout')
def logout():
    session.pop('username', None)
    flash('Logged out successfully.')
    return redirect(url_for('login'))

# ------------------- Run -------------------
if __name__ == '__main__':
    init_db()
    app.run(debug=True)

