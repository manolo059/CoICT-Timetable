import datetime
import os
import psycopg2
import psycopg2.errors
from psycopg2.extras import RealDictCursor
from flask import Flask, request, redirect, url_for, session
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
# Reads from the SECRET_KEY environment variable on Render; falls back to a
# dev-only value so it still works locally without extra setup.
app.secret_key = os.environ.get('SECRET_KEY', 'dev-only-secret-change-me')


def get_db_connection():
    db_url = os.environ.get('DATABASE_URL', 'postgresql://username:password@localhost/coict_app')
    conn = psycopg2.connect(db_url, cursor_factory=RealDictCursor)
    return conn


@app.route('/')
def home():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))


@app.route('/login', methods=['GET', 'POST'])
def login():
    error = None
    if request.method == 'POST':
        username_input = request.form.get('username')
        password_input = request.form.get('password')

        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE username = %s", (username_input,))
        user_record = cursor.fetchone()
        conn.close()

        if user_record and check_password_hash(user_record['password'], password_input):
            session['user_id'] = user_record['id']
            session['username'] = user_record['username']
            return redirect(url_for('dashboard'))
        else:
            error = "Invalid credentials. Please try again."

    return f"""
    <html>
        <body style="font-family: Arial; text-align: center; margin-top: 50px; background-color: #f4f6f9;">
            <div style="background: white; padding: 30px; display: inline-block; border-radius: 8px; box-shadow: 0 4px 10px rgba(0,0,0,0.1); width: 320px;">
                <h2>👥 CoICT Campus Portal</h2>
                {f'<div style="color: red; margin-bottom:10px;">{error}</div>' if error else ''}
                <form method="POST">
                    <input type="text" name="username" placeholder="Username" style="width:100%; padding:10px; margin:5px 0;" required>
                    <input type="password" name="password" placeholder="Password" style="width:100%; padding:10px; margin:5px 0;" required>
                    <button type="submit" style="width:100%; padding:10px; background:#1e3d59; color:white; border:none; font-weight:bold; cursor:pointer;">Login</button>
                </form>
                <p style="font-size:14px; margin-top:15px;">New friend? <a href="/register">Create Account here</a></p>
            </div>
        </body>
    </html>
    """


@app.route('/register', methods=['GET', 'POST'])
def register():
    error = None
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        phone = request.form.get('phone_number')

        if username and password and phone:
            conn = get_db_connection()
            cursor = conn.cursor()
            try:
                cursor.execute(
                    "INSERT INTO users (username, password, phone_number) VALUES (%s, %s, %s)",
                    (username, generate_password_hash(password), phone)
                )
                conn.commit()
                conn.close()
                return redirect(url_for('login'))
            except psycopg2.errors.UniqueViolation:
                conn.rollback()
                conn.close()
                error = "Username already taken by another classmate."

    return f"""
    <html>
        <body style="font-family: Arial; text-align: center; margin-top: 50px; background-color: #f4f6f9;">
            <div style="background: white; padding: 30px; display: inline-block; border-radius: 8px; box-shadow: 0 4px 10px rgba(0,0,0,0.1); width: 320px;">
                <h2>📝 Register New Classmate</h2>
                {f'<div style="color: red; margin-bottom:10px;">{error}</div>' if error else ''}
                <form method="POST">
                    <input type="text" name="username" placeholder="Choose Username" style="width:100%; padding:10px; margin:5px 0;" required>
                    <input type="password" name="password" placeholder="Choose Password" style="width:100%; padding:10px; margin:5px 0;" required>
                    <input type="text" name="phone_number" placeholder="Phone (e.g., +255712345678)" style="width:100%; padding:10px; margin:5px 0;" required>
                    <button type="submit" style="width:100%; padding:10px; background:#27ae60; color:white; border:none; font-weight:bold; cursor:pointer;">Sign Up</button>
                </form>
                <p style="font-size:14px; margin-top:15px;"><a href="/login">Back to Login</a></p>
            </div>
        </body>
    </html>
    """


@app.route('/dashboard', methods=['GET', 'POST'])
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    user_id = session['user_id']
    username = session['username']

    conn = get_db_connection()
    cursor = conn.cursor()

    if request.method == 'POST':
        input_day = request.form.get('day')
        input_time = request.form.get('time_slot')
        input_info = request.form.get('class_info')

        if input_day and input_time and input_info:
            cursor.execute(
                "INSERT INTO timetable (user_id, day, time_slot, class_info) VALUES (%s, %s, %s, %s)",
                (user_id, input_day, input_time, input_info)
            )
            conn.commit()
            conn.close()
            return redirect(url_for('dashboard'))

    current_day = datetime.datetime.now().strftime("%A")
    current_time = datetime.datetime.now().strftime("%H:%M")

    cursor.execute(
        "SELECT id, time_slot, class_info FROM timetable WHERE user_id = %s AND day = %s ORDER BY time_slot ASC",
        (user_id, current_day)
    )
    today_classes = cursor.fetchall()
    conn.close()

    html_content = f"""
    <html>
        <body style="font-family: Arial; background-color: #eef2f7; padding: 30px; display: flex; justify-content: center; gap: 30px;">
            <div style="background: white; padding: 25px; border-radius: 8px; box-shadow: 0px 4px 6px rgba(0,0,0,0.1); width: 480px;">
                <h1>🏫 Welcome, {username}!</h1>
                <p><strong>Today is:</strong> {current_day} | <strong>Time:</strong> {current_time}</p>
                <a href="/logout" style="color: red; text-decoration: none; font-weight: bold;">Logout</a>
                <h3>📝 Your Active Classes Today:</h3>
                <ul style="list-style-type: none; padding: 0;">
    """
    if today_classes:
        for row in today_classes:
            html_content += f"""
            <li style='padding: 12px; background: #e8f1f5; margin: 6px 0; border-radius: 4px; font-weight: bold; display: flex; justify-content: space-between; align-items: center;'>
                <span>⏰ {row['time_slot']} - {row['class_info']}</span>
                <form action="/delete/{row['id']}" method="POST" style="margin:0;">
                    <button type="submit" style="background:#c9302c; color:white; border:none; padding:5px 10px; border-radius:4px; cursor:pointer; font-size:12px;">Delete</button>
                </form>
            </li>
            """
    else:
        html_content += "<li>No classes entries recorded for today. Add a class row on the right side!</li>"

    html_content += f"""
                </ul>
            </div>
            <div style="background: white; padding: 25px; border-radius: 8px; box-shadow: 0px 4px 6px rgba(0,0,0,0.1); width: 450px;">
                <h3>➕ Add Personal Timetable Entry</h3>
                <form method="POST">
                    <select name="day" style="width:100%; padding:10px; margin:5px 0;" required>
                        <option value="Monday">Monday</option><option value="Tuesday">Tuesday</option>
                        <option value="Wednesday">Wednesday</option><option value="Thursday">Thursday</option>
                        <option value="Friday">Friday</option>
                    </select>
                    <input type="text" name="time_slot" placeholder="Time (e.g., 14:00)" style="width:100%; padding:10px; margin:5px 0;" required>
                    <input type="text" name="class_info" placeholder="Class Details (e.g., IS171 at B106)" style="width:100%; padding:10px; margin:5px 0;" required>
                    <button type="submit" style="width:100%; padding:10px; background:#27ae60; color:white; border:none; font-weight:bold; cursor:pointer;">Save Entry</button>
                </form>
            </div>
        </body>
    </html>
    """
    return html_content


@app.route('/delete/<int:class_id>', methods=['POST'])
def delete_class(class_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))

    user_id = session['user_id']

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM timetable WHERE id = %s AND user_id = %s", (class_id, user_id))
    conn.commit()
    conn.close()

    return redirect(url_for('dashboard'))


@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))


if __name__ == '__main__':
    # This block only runs for local testing. On Render, gunicorn (see Procfile)
    # starts the app instead, so debug mode and this port logic don't apply there.
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=True)
