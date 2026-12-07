import tempfile
from flask import Flask, render_template, request, redirect, session, url_for, send_file
from werkzeug.security import generate_password_hash, check_password_hash
import joblib
import mysql.connector
from datetime import datetime
import numpy as np
from flask_bcrypt import Bcrypt
import pandas as pd
from flask_mail import Mail, Message
import secrets
from generate_report import ReportGenerator
import os
from dotenv import load_dotenv
load_dotenv()


app = Flask(__name__)
app.secret_key = os.environ["SECRET_KEY"] # required for sessions

# Email Configuration (using Gmail as example)
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = os.environ.get("MAIL_USERNAME")
app.config['MAIL_PASSWORD'] = os.environ.get("MAIL_PASSWORD")
app.config['MAIL_DEFAULT_SENDER'] = os.environ.get("MAIL_USERNAME")

mail = Mail(app)

bcrypt = Bcrypt(app)

# =========================
# LOAD TRAINED MODEL
# =========================
model = joblib.load("model/heart_model.pkl")

# =========================
# MYSQL CONNECTION
# =========================
def get_db():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password=os.environ["DB_PASSWORD"],
        database="heart_analytics_uci"
    )

##############Landing Page ################
@app.route("/")
def landing():
    return render_template("landing.html")

# =========================
# LOGIN
# =========================
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]

        conn = get_db()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT id, username, password, role FROM users WHERE email=%s",
            (email,))
        user = cursor.fetchone()
        conn.close()

        if user and check_password_hash(user["password"], password):
            session["user_id"] = user["id"]
            session["role"] = user["role"]
            session["username"] = user["username"] 

            if user["role"] == "admin":
                return redirect("/admin")
            else:
                return redirect("/user")
        else:
            return render_template("login.html", error="Invalid email or password")

    return render_template("login.html")




# =========================
# SIGNUP
# =========================
@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        username = request.form["username"]
        email = request.form["email"]
        password = request.form["password"]
        role = request.form["role"]  # admin / user

        # 🔐 HASH PASSWORD
        hashed_password = generate_password_hash(password)

        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO users (username, email, password, role)
            VALUES (%s, %s, %s, %s)
        """, (username, email, hashed_password, role))
        conn.commit()
        conn.close()

        return redirect("/login")

    return render_template("signup.html")


# Forgot Password - Show Form
# Forgot Password - Show Form
@app.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    if request.method == "POST":
        email = request.form["email"]
        
        # Check if email exists in database
        conn = get_db()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM users WHERE email = %s", (email,))
        user = cursor.fetchone()
        conn.close()
        
        if user:
            # Generate reset token
            reset_token = secrets.token_urlsafe(32)
            
            # Store token in database (add expiry time)
            from datetime import datetime, timedelta
            expiry = datetime.now() + timedelta(hours=1)  # Token valid for 1 hour
            
            conn = get_db()
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE users 
                SET reset_token = %s, reset_token_expiry = %s 
                WHERE email = %s
            """, (reset_token, expiry, email))
            conn.commit()
            conn.close()
            
            # Send reset email
            reset_link = f"{request.host_url}reset-password?token={reset_token}"
            
            # Get user name safely - use email if name column doesn't exist
            user_name = user.get('name', email.split('@')[0])
            
            msg = Message(
                subject="Password Reset Request - Heart Analysis",
                recipients=[email],
                html=f"""
                <html>
                <body style="font-family: Arial, sans-serif; padding: 20px;">
                    <h2 style="color: #4caf50;">Password Reset Request</h2>
                    <p>Hello {user_name},</p>
                    <p>You requested to reset your password for Heart Analysis.</p>
                    <p>Click the button below to reset your password:</p>
                    <a href="{reset_link}" style="display: inline-block; padding: 12px 24px; background: #4caf50; color: white; text-decoration: none; border-radius: 5px; margin: 20px 0;">Reset Password</a>
                    <p>Or copy this link: <a href="{reset_link}">{reset_link}</a></p>
                    <p>This link will expire in 1 hour.</p>
                    <p>If you didn't request this, please ignore this email.</p>
                    <hr style="margin: 20px 0;">
                    <p style="color: #666; font-size: 12px;">Best regards,<br>Heart Analysis Team</p>
                </body>
                </html>
                """
            )
            
            try:
                mail.send(msg)
                return render_template("forgot_password.html", success="Password reset link has been sent to your email!")
            except Exception as e:
                print(f"Email error: {e}")  # Debug print
                return render_template("forgot_password.html", error="Failed to send email. Please try again.")
        else:
            return render_template("forgot_password.html", error="Email not found in our system.")
    
    return render_template("forgot_password.html")

# Reset Password - Show Form
@app.route("/reset-password", methods=["GET", "POST"])
def reset_password():
    token = request.args.get('token')
    
    if request.method == "POST":
        new_password = request.form["password"]
        confirm_password = request.form["confirm_password"]
        
        if new_password != confirm_password:
            return render_template("reset_password.html", token=token, error="Passwords do not match!")
        
        # Verify token and check expiry
        from datetime import datetime
        conn = get_db()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT * FROM users 
            WHERE reset_token = %s AND reset_token_expiry > %s
        """, (token, datetime.now()))
        user = cursor.fetchone()
        
        if user:
            # Update password
            hashed_password = generate_password_hash(new_password)
            cursor.execute("""
                UPDATE users 
                SET password = %s, reset_token = NULL, reset_token_expiry = NULL 
                WHERE id = %s
            """, (hashed_password, user['id']))
            conn.commit()
            conn.close()
            
            return redirect("/login?reset=success")
        else:
            conn.close()
            return render_template("reset_password.html", token=token, error="Invalid or expired reset link!")
    
    return render_template("reset_password.html", token=token)

# =========================
# ADMIN DASHBOARD
# =========================
@app.route("/admin")
def admin_dashboard():
    if session.get("role") != "admin":
        return redirect("/login")
    
    hour = datetime.now().hour
    if hour < 12:
        greeting = "Good Morning"
    elif hour < 18:
        greeting = "Good Afternoon"
    else:
        greeting = "Good Evening"

    conn = get_db()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT COUNT(*) AS total FROM predictions")
    total_predictions = cursor.fetchone()["total"]

    cursor.execute("SELECT COUNT(*) AS high_risk FROM predictions WHERE prediction = 1")
    high_risk = cursor.fetchone()["high_risk"]

    cursor.execute("""
        SELECT COUNT(*) AS today 
        FROM predictions 
        WHERE DATE(created_at) = CURDATE()
    """)
    today_predictions = cursor.fetchone()["today"]

    cursor.execute("SELECT COUNT(*) AS users FROM users")
    total_users = cursor.fetchone()["users"]

    conn.close()

    return render_template(
        "admin_dashboard.html",
        total_predictions=total_predictions,
        high_risk=high_risk,
        today_predictions=today_predictions,
        total_users=total_users,
        greeting=greeting
    )


# admin Prediction
@app.route("/admin/predict")
def admin_predict_page():
    if session.get("role") != "admin":
        return redirect("/login")
    return render_template("index.html")

#admin powerbi dashboard

@app.route("/admin/analytics")
def admin_analytics():
    if session.get("role") != "admin":
        return redirect("/login")
    return render_template("admin_analytics.html")



# =========================
# USER DASHBOARD
# =========================
from datetime import datetime

@app.route("/user")
def user_dashboard():
    if session.get("role") != "user":
        return redirect("/login")

    hour = datetime.now().hour
    if hour < 12:
        greeting = "Good Morning"
    elif hour < 18:
        greeting = "Good Afternoon"
    else:
        greeting = "Good Evening"

    conn = get_db()
    cursor = conn.cursor(dictionary=True)

    # 🔹 fetch username and email
    cursor.execute(
        "SELECT username, email FROM users WHERE id = %s",
        (session["user_id"],)
    )
    user = cursor.fetchone()
    username = user["username"]
    email = user["email"]

    # 🔹 stats
    cursor.execute("""
        SELECT 
            COUNT(*) AS total,
            SUM(CASE WHEN prediction=1 THEN 1 ELSE 0 END) AS high_risk,
            SUM(CASE WHEN prediction=0 THEN 1 ELSE 0 END) AS low_risk,
            MAX(created_at) AS last_date
        FROM predictions
        WHERE user_id = %s
    """, (session["user_id"],))

    stats = cursor.fetchone()

    cursor.execute("""
        SELECT created_at, prediction
        FROM predictions
        WHERE user_id=%s
        ORDER BY created_at
    """, (session["user_id"],))

    chart_data = cursor.fetchall()
    conn.close()

    return render_template(
        "user_dashboard.html",
        stats=stats,
        chart_data=chart_data,
        greeting=greeting,
        username=username,
        email=email
    )



# User Prediction
@app.route("/user/predict", methods=["GET", "POST"])
def user_predict():
    if "user_id" not in session:
        return redirect("/login")
    
    # Greeting logic
    from datetime import datetime
    hour = datetime.now().hour
    if hour < 12:
        greeting = "Good Morning"
    elif hour < 18:
        greeting = "Good Afternoon"
    else:
        greeting = "Good Evening"
    
    username = session.get("username", "User")
    
    if request.method == "POST":
        # Collect form data
        data = [
            int(request.form["age"]),
            int(request.form["sex"]),
            int(request.form["cp"]),
            int(request.form["trestbps"]),
            int(request.form["chol"]),
            int(request.form["fbs"]),
            int(request.form["restecg"]),
            int(request.form["thalach"]),
            int(request.form["exang"]),
            float(request.form["oldpeak"]),
            int(request.form["slope"]),
            int(request.form["ca"]),
            int(request.form["thal"])
        ]
        
        # --- THE PANDAS FIX (Required so the model doesn't crash!) ---
        input_data = np.array([data])
        columns = ['age', 'sex', 'cp', 'trestbps', 'chol', 'fbs', 'restecg', 'thalch', 'exang', 'oldpeak', 'slope', 'ca', 'thal']
        import pandas as pd
        input_df = pd.DataFrame(input_data, columns=columns)
        
        # Make prediction using the DataFrame
        prediction = int(model.predict(input_df)[0])
        prediction_probability = model.predict_proba(input_df)  # This returns [[prob_class_0, prob_class_1]]
        
        # Prepare patient data dictionary
        patient_data = {
            'age': data[0], 'sex': data[1], 'cp': data[2],
            'trestbps': data[3], 'chol': data[4], 'fbs': data[5],
            'restecg': data[6], 'thalach': data[7], 'exang': data[8],
            'oldpeak': data[9], 'slope': data[10], 'ca': data[11], 'thal': data[12]
        }
        
        # Insert into database
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO predictions 
            (user_id, age, sex, cp, trestbps, chol, fbs, restecg, thalach, exang, oldpeak, slope, ca, thal, prediction) 
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (session["user_id"],) + tuple(data) + (prediction,))
        conn.commit()
        prediction_id = cursor.lastrowid
        conn.close()
        
        # Generate PDF report
        report_filename = f"heartsense-report-{prediction_id}.pdf"
        report_path = os.path.join(tempfile.gettempdir(), report_filename)
        
        # Pass the probability to the report generator
        report_gen = ReportGenerator(patient_data, prediction, prediction_probability)
        report_gen.generate_report(report_path)
        
        # Store report path in session for download
        session['last_report_path'] = report_path
        session['last_report_filename'] = report_filename
        
        # Calculate actual risk percentage for display
        risk_percentage = int(round(prediction_probability[0][1] * 100))
        
        # Prepare result message
        if prediction == 1:
            result = f"⚠️ Heart Disease Risk Detected ({risk_percentage}%)"
        else:
            result = f"✅ No Heart Disease Detected ({risk_percentage}%)"
        
        # Your perfect return statement!
        return render_template("user_predict.html", greeting=greeting, username=username, 
                             result=result, prediction=prediction, risk_percentage=risk_percentage, show_download=True)
    
    return render_template("user_predict.html", greeting=greeting, username=username)


# Download Report
@app.route("/download-report")
def download_report():
    if "user_id" not in session:
        return redirect("/login")
    
    report_path = session.get('last_report_path')
    report_filename = session.get('last_report_filename')
    
    if report_path and os.path.exists(report_path):
        return send_file(report_path, as_attachment=True, download_name=report_filename)
    else:
        return "Report not found", 404

# =========================
# PREDICTION PAGE (ADMIN)
# =========================
@app.route("/")
def home():
    if "user_id" in session:
        if session["role"] == "admin":
            return redirect("/admin")
        else:
            return redirect("/user")
    return redirect("/login")

# Greetings -----------------Global
@app.context_processor
def inject_greeting():
    hour = datetime.now().hour

    if hour < 12:
        greeting = "Good Morning"
    elif hour < 18:
        greeting = "Good Afternoon"
    else:
        greeting = "Good Evening"

    return dict(greeting=greeting)

# =========================
# PREDICT
# =========================
@app.route("/admin/predict", methods=["GET", "POST"])
@app.route("/admin/predict", methods=["GET", "POST"])
def admin_predict(): 
    if session.get("role") != "admin":
        return redirect("/login")
    
    from datetime import datetime
    hour = datetime.now().hour
    if hour < 12:
        greeting = "Good Morning"
    elif hour < 18:
        greeting = "Good Afternoon"
    else:
        greeting = "Good Evening"
          
    if request.method == "POST":
        # Collect form data
        data = [
            int(request.form["age"]),
            int(request.form["sex"]),
            int(request.form["cp"]),
            int(request.form["trestbps"]),
            int(request.form["chol"]),
            int(request.form["fbs"]),
            int(request.form["restecg"]),
            int(request.form["thalach"]), 
            int(request.form["exang"]),
            float(request.form["oldpeak"]),
            int(request.form["slope"]),
            int(request.form["ca"]),
            int(request.form["thal"])
        ]
 
        # Create DataFrame with correct column names for model
        input_data = np.array([data])
        columns = ['age', 'sex', 'cp', 'trestbps', 'chol', 'fbs', 'restecg', 'thalch', 'exang', 'oldpeak', 'slope', 'ca', 'thal']
        input_df = pd.DataFrame(input_data, columns=columns)
 
        # Make prediction - GET BOTH PREDICTION AND PROBABILITY
        prediction = int(model.predict(input_df)[0])
        prediction_probability = model.predict_proba(input_df)  # [[prob_class_0, prob_class_1]]
 
        # Prepare patient data dictionary for PDF
        patient_data = {
            'age': data[0], 'sex': data[1], 'cp': data[2],
            'trestbps': data[3], 'chol': data[4], 'fbs': data[5],
            'restecg': data[6], 'thalach': data[7], 'exang': data[8],
            'oldpeak': data[9], 'slope': data[10], 'ca': data[11], 'thal': data[12]
        }
 
        # Insert into database
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO predictions (
                age, sex, cp, trestbps, chol, fbs, restecg,
                thalach, exang, oldpeak, slope, ca, thal,
                prediction, created_at, user_id
            )
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
        """, data + [prediction, datetime.now(), session["user_id"]])
        conn.commit()
        prediction_id = cursor.lastrowid
        conn.close()
 
        # Generate PDF report with ACTUAL PROBABILITY
        report_filename = f"heartsense-admin-report-{prediction_id}.pdf"
        report_path = os.path.join(tempfile.gettempdir(), report_filename)
        
        # Import the ReportGenerator
        from generate_report import ReportGenerator
        
        # Pass the probability to the report generator
        report_gen = ReportGenerator(patient_data, prediction, prediction_probability)
        report_gen.generate_report(report_path)
        
        # Store report path in session for download
        session['last_report_path'] = report_path
        session['last_report_filename'] = report_filename
 
        # Calculate actual risk percentage for display
        risk_percentage = int(round(prediction_probability[0][1] * 100))
 
        # Prepare result message
        if prediction == 1:
            result = f"⚠️ Heart Disease Risk Detected ({risk_percentage}%)"
        else:
            result = f"✅ No Heart Disease Detected ({risk_percentage}%)"
 
        return render_template("index.html", result=result, prediction=prediction, 
                             risk_percentage=risk_percentage, greeting=greeting, show_download=True)
    
    return render_template("index.html", greeting=greeting)
# =========================
# HISTORY
# =========================
@app.route("/history")
def history():
    if "user_id" not in session:
        return redirect("/login")

    conn = get_db()
    cursor = conn.cursor(dictionary=True)

    if session.get("role") == "admin":
        cursor.execute("""
            SELECT id, age, chol, prediction, created_at
            FROM predictions
            ORDER BY created_at DESC
        """)
    else:
        cursor.execute("""
            SELECT id, age, chol, prediction, created_at
            FROM predictions
            WHERE user_id = %s
            ORDER BY created_at DESC
        """, (session["user_id"],))

    records = cursor.fetchall()
    conn.close()

    return render_template("history.html", records=records)

#delete prediction

@app.route("/delete/<int:id>")
def delete_prediction(id):
    if "user_id" not in session:
        return redirect("/login")

    conn = get_db()
    cursor = conn.cursor()

    if session["role"] == "admin":
        cursor.execute("DELETE FROM predictions WHERE id=%s", (id,))
    else:
        cursor.execute("""
            DELETE FROM predictions
            WHERE id=%s AND user_id=%s
        """, (id, session["user_id"]))

    conn.commit()
    conn.close()
    return redirect("/history")

# Edit Prediction
@app.route("/edit/<int:id>")
def edit_prediction(id):
    if "user_id" not in session:
        return redirect("/login")

    conn = get_db()
    cursor = conn.cursor(dictionary=True)

    # Only admins can edit any prediction
    if session.get("role") == "admin":
        cursor.execute("SELECT * FROM predictions WHERE id = %s", (id,))
    else:
        # Users cannot edit predictions
        return redirect("/user/dashboard")

    prediction = cursor.fetchone()
    conn.close()

    if not prediction:
        return "Record not found", 404

    return render_template("edit_prediction.html", prediction=prediction)

# Update Prediction
# Fixed /update/<int:id> route - Replace in your app.py

@app.route("/update/<int:id>", methods=["POST"])
def update_prediction(id):
    if "user_id" not in session:
        return redirect("/login")
    
    # Only admins can update predictions
    if session.get("role") != "admin":
        return redirect("/user/dashboard")

    # Collect updated form data
    data = [
        int(request.form["age"]),
        int(request.form["sex"]),
        int(request.form["cp"]),
        int(request.form["trestbps"]),
        int(request.form["chol"]),
        int(request.form["fbs"]),
        int(request.form["restecg"]),
        int(request.form["thalach"]),
        int(request.form["exang"]),
        float(request.form["oldpeak"]),
        int(request.form["slope"]),
        int(request.form["ca"]),
        int(request.form["thal"])
    ]

    # ✅ FIX: Create DataFrame with correct column names (same as training)
    input_data = np.array([data])
    columns = ['age', 'sex', 'cp', 'trestbps', 'chol', 'fbs', 'restecg', 'thalch', 'exang', 'oldpeak', 'slope', 'ca', 'thal']
    input_df = pd.DataFrame(input_data, columns=columns)

    # Recalculate prediction using DataFrame
    prediction = int(model.predict(input_df)[0])

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE predictions SET
            age=%s, sex=%s, cp=%s, trestbps=%s, chol=%s, fbs=%s,
            restecg=%s, thalach=%s, exang=%s, oldpeak=%s,
            slope=%s, ca=%s, thal=%s, prediction=%s
        WHERE id=%s
    """, data + [prediction, id])

    conn.commit()
    conn.close()

    return redirect("/history")


# User_History------------------#
@app.route("/user/history")
def user_history():
    if "user_id" not in session:
        return redirect("/login")
    
    hour = datetime.now().hour
    if hour < 12:
        greeting = "Good Morning"
    elif hour < 18:
        greeting = "Good Afternoon"
    else:
        greeting = "Good Evening"

    username = session.get("username", "User")

    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    
    cursor.execute("""
        SELECT id, age, chol, prediction, created_at
        FROM predictions
        WHERE user_id = %s
        ORDER BY created_at DESC
    """, (session["user_id"],))

    records = cursor.fetchall()
    conn.close()

    return render_template("user_history.html",greeting=greeting,username=username,records=records)



# =========================
# LOGOUT
# =========================
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")

# =========================
# RUN
# =========================
if __name__ == "__main__":
    app.run(debug=True,use_reloader=False)
