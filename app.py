from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3

app = Flask(__name__)
app.secret_key = 'your_secret_key'

def init_db():
    conn = sqlite3.connect('database.db')
    c = conn.cursor()

    # Create users table
    c.execute('''CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE,
                    password TEXT,
                    email TEXT)''')

    # Create bot_responses table
    c.execute('''CREATE TABLE IF NOT EXISTS bot_responses (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    keyword TEXT UNIQUE,
                    response TEXT NOT NULL)''')
    
    # Create chat_history table
    c.execute('''CREATE TABLE IF NOT EXISTS chat_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT,
                message TEXT,
                response TEXT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP)''')

    # Insert predefined responses
    responses = [
        ("admission", "Admissions are open from June to August. You can apply online through our official website."),
        ("courses", "We offer BCA, B.Sc, B.Com, and many other undergraduate and postgraduate courses."),
        ("course", "We offer BCA, B.Sc, B.Com, and many other undergraduate and postgraduate courses."),
        ("fees", "Fee structure varies by course. Visit our fee section on the website or contact the admin office."),
        ("fee", "Fee structure varies by course. Visit our fee section on the website or contact the admin office."),
        ("hostel", "Yes, we have hostel for girls with all basic amenities."),
        ("contact", "You can contact us at +91-9876543210 or email us at agc.ac.in"),
        ("library", "Our library has over 50,000 books and digital resources. Open from 9 AM to 8 PM."),
        ("placement", "We have an active placement cell. Top companies visit our campus every year."),
        ("job", "We have an active placement cell. Top companies visit our campus every year."),
        ("location", "We are located at Dr. Anjali Roy Sarani, P.O. Asansol-4, Dist. Paschim Burdwan, West Bengal, PIN - 713304."),
        ("address", "We are located at Dr. Anjali Roy Sarani, P.O. Asansol-4, Dist. Paschim Burdwan, West Bengal, PIN - 713304."),
        ("website", "https://asansolgirlscollege.ac.in/"),
        ("thank", "You're welcome! Let me know if you have more questions.")
    ]
    c.executemany("INSERT OR IGNORE INTO bot_responses (keyword, response) VALUES (?, ?)", responses)

    conn.commit()
    conn.close()

@app.route('/')
def home():
    return render_template('home.html')

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        email = request.form['email']
        conn = sqlite3.connect('database.db')
        c = conn.cursor()
        try:
            c.execute("INSERT INTO users (username, password, email) VALUES (?, ?, ?)", (username, password, email))
            conn.commit()
            flash('Account created. Please log in.')
            return redirect(url_for('login'))
        except:
            flash('Username already exists.')
        conn.close()
    return render_template('signup.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        conn = sqlite3.connect('database.db')
        c = conn.cursor()
        c.execute("SELECT * FROM users WHERE username=? AND password=?", (username, password))
        user = c.fetchone()
        conn.close()
        if user:
            session['username'] = username
            return redirect(url_for('chatbot'))
        else:
            flash('Invalid credentials.')
    return render_template('login.html')

@app.route('/forgot', methods=['GET', 'POST'])
def forgot():
    if request.method == 'POST':
        email = request.form['email']
        new_password = request.form['new_password']
        conn = sqlite3.connect('database.db')
        c = conn.cursor()
        c.execute("UPDATE users SET password=? WHERE email=?", (new_password, email))
        conn.commit()
        if c.rowcount > 0:
            flash('Password updated. Please log in.')
            return redirect(url_for('login'))
        else:
            flash('Email not found.')
        conn.close()
    return render_template('forgot_password.html')

@app.route('/change', methods=['GET', 'POST'])
def change():
    if request.method == 'POST':
        username = session.get('username')
        old = request.form['old']
        new = request.form['new']
        conn = sqlite3.connect('database.db')
        c = conn.cursor()
        c.execute("SELECT * FROM users WHERE username=? AND password=?", (username, old))
        if c.fetchone():
            c.execute("UPDATE users SET password=? WHERE username=?", (new, username))
            conn.commit()
            flash('Password changed.')
        else:
            flash('Incorrect old password.')
    return render_template('change_password.html')

@app.route('/chatbot')
def chatbot():
    if 'username' in session:
        return render_template('chatbot.html')
    return redirect(url_for('login'))

@app.route('/get', methods=['POST'])
def get_bot_response():
    if 'username' not in session:
        return "Please log in to use the chatbot."
    
    username = session['username']
    msg = request.form['msg'].lower()
    
    conn = sqlite3.connect('database.db')
    c = conn.cursor()
    
    # Get bot response
    c.execute("SELECT response FROM bot_responses WHERE keyword = ?", (msg,))
    result = c.fetchone()
    bot_response = result[0] if result else "Sorry, I didn't understand that."

    # Save to chat_history
    c.execute("INSERT INTO chat_history (username, message, response) VALUES (?, ?, ?)",
              (username, msg, bot_response))
    conn.commit()
    conn.close()

    return bot_response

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

@app.route('/logout')
def logout():
    session.pop('username', None)
    flash('Logged out successfully.')
    return redirect(url_for('login'))

if __name__ == '__main__':
    init_db()
    app.run(debug=True)
