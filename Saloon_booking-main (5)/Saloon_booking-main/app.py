from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import sqlite3
import re
import json

app = Flask(__name__)

# ...existing code...

@app.route("/contact")
def contact():
    return render_template("contact.html")
def init_db_fix():
    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()
    # Ensure payment_method exists
    try:
        cursor.execute("ALTER TABLE appointments ADD COLUMN payment_method TEXT DEFAULT 'Cash'")
        conn.commit()
    except sqlite3.OperationalError:
        pass # Column already exists
    # Ensure is_admin exists
    try:
        cursor.execute("ALTER TABLE users ADD COLUMN is_admin INTEGER DEFAULT 0")
        conn.commit()
    except sqlite3.OperationalError:
        pass
    conn.close()

init_db_fix()
app.secret_key = "supersecretkey"

def get_db():
    conn = sqlite3.connect("database.db", timeout=30, check_same_thread=False)
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA busy_timeout = 30000;")
    conn.row_factory = sqlite3.Row
    return conn

@app.route("/")
def home():
    return render_template("home.html")

@app.route("/about_salon")
def about():
    return render_template("about_salon.html")

@app.route("/team")
def team():
    return render_template("team.html")

@app.route("/services")
def services_page():
    # Show a list of categories for the user to pick
    return render_template("services.html", categories=CATEGORIES)

@app.route("/services/<category>")
def show_services(category):
    # Capitalize first letter to match your SERVICES list (e.g., 'hair' -> 'Hair')
    cat_name = category.capitalize()
    # Render a custom template if it exists for the category
    if cat_name == "Hair":
        return render_template("hair.html")
    elif cat_name == "Nails":
        return render_template("nails.html")
    elif cat_name == "Lashes":
        return render_template("lashes.html")
    elif cat_name == "Skin":
        return render_template("skin.html")
    # Fallback to generic services.html if no custom template
    filtered = [s for s in SERVICES if s['category'] == cat_name]
    return render_template("services.html", title=cat_name, services=filtered)
SERVICES = [
    {"category": "Hair", "name": "Hair Cut", "price": 1800},
    {"category": "Hair", "name": "Hair Color", "price": 2500},
    {"category": "Hair", "name": "Hair Spa", "price": 3000},
    {"category": "Nails", "name": "Manicure", "price": 1200},
    {"category": "Nails", "name": "Pedicure", "price": 1800},
    {"category": "Nails", "name": "Gel Overlay", "price": 2500},
    {"category": "Skin", "name": "Organic Facial", "price": 2500},
    {"category": "Lashes", "name": "Classic", "price": 2000},
]

CATEGORIES = sorted(set(s["category"] for s in SERVICES))

@app.route("/packages")
def packages_page():
    # This looks for 'templates/packages.html'
    return render_template("packages.html")

@app.route('/area')
def area():  # <--- Change this name to 'area'
    return render_template('area.html')

@app.route('/gallery')
def gallery():      # Must be named 'gallery'
    return render_template('gallery.html')

@app.route("/register", methods=["GET", "POST"])
def register():
    # Initialize empty variables so the template doesn't crash on GET request
    data = {"name": "", "phone": "", "email": ""}
    
    if request.method == "POST":
        data["name"] = request.form.get("name", "").strip()
        data["phone"] = request.form.get("phone", "").strip()
        data["email"] = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        # --- VALIDATION ---
        # Name: not too long, only letters and spaces
        if len(data["name"]) > 40:
            flash("Name cannot be longer than 40 characters.", "name_error")
            return render_template("register.html", **data)
        if not re.match(r"^[A-Za-z .'-]+$", data["name"]):
            flash("Name can only contain letters, spaces, dot, hyphen, and apostrophe.", "name_error")
            return render_template("register.html", **data)

        # Email: must be real-world format, only allow a-z, A-Z, 0-9, dot, underscore, and @ in the right places
        # Disallow -+=#%^&(){}[]' and similar symbols
        if not re.match(r'^[a-zA-Z0-9.]+@gmail\.com$', data["email"]):
            flash("Please enter a valid Gmail address (letters and numbers only).", "email_error")
            return render_template("register.html", **data)

        # Phone: must be 10 digits, start with 98 or 97
        if not re.match(r'^(98|97)\d{8}$', data["phone"]):
            flash("Phone number must be 10 digits and start with 98 or 97.", "phone_error")
            return render_template("register.html", **data)

        conn = get_db()
        existing = conn.execute("SELECT id FROM users WHERE email=?", (data["email"],)).fetchone()
        if existing:
            flash("Email already registered.", "email_error")
            conn.close()
            return render_template("register.html", **data)

        try:
            hashed_pw = generate_password_hash(password)
            conn.execute("INSERT INTO users (name, phone, email, password, is_admin) VALUES (?, ?, ?, ?, 0)", 
                         (data["name"], data["phone"], data["email"], hashed_pw))
            conn.commit()
            flash("Registration successful! Please login.", "success")
            return redirect(url_for("login"))
        except Exception as e:
            flash(f"Error: {str(e)}", "error")
        finally:
            conn.close()

    return render_template("register.html", **data)


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email")
        password = request.form.get("password")
        
        conn = get_db()
        user = conn.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
        conn.close()

        if not user:
            # 2. If email is not found, tell them to register
            flash("This email is not registered. Please register first!", "error")
            return render_template("login.html")

        if user and check_password_hash(user["password"], password):
            session["user_id"] = user["id"]
            session["is_admin"] = user["is_admin"]
            if session.get('next_url'):
                target_url = session.pop('next_url')
                return redirect(target_url)
            return redirect(url_for("home"))
        else:
            flash("Invalid email or password.", "error")
            
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))

@app.route("/book", methods=["GET", "POST"])
def book():
    # 1. Check if user is logged in
    if not session.get("user_id"):
        # Save the current URL so we can return here after login
        session['next_url'] = request.url 
        return redirect(url_for("login"))

    # 2. NOW get the package (This must be indented!)
    selected_package = request.args.get('package', '')

    # 3. Define your slots and connect to DB
    slots = ["10:00", "11:00", "12:00", "14:00", "15:00", "16:00"]
    conn = get_db()

    if request.method == "POST":
        name = request.form.get("name").strip()
        package = request.form.get("package")
        service = request.form.get("service")
        date = request.form.get("date")
        time = request.form.get("time")
        payment_method = request.form.get("payment_method")

        # --- 1. DOUBLE BOOKING CHECK ---
        existing = conn.execute(
            "SELECT id FROM appointments WHERE date=? AND time=? AND status != 'Cancelled'",
            (date, time)
        ).fetchone()

        if existing:
            conn.close()
            flash("Slot already taken! Please choose another time.", "error")
            return redirect(url_for("book"))

        # --- 2. PRICE CALCULATION ---
        total_amount = 0
        selection = package if package else service
        for s in SERVICES:
            if s["name"] == selection:
                total_amount = s["price"]
                break
        
        if total_amount == 0:
            if "Basic" in str(package): total_amount = 2999
            elif "Classic" in str(package): total_amount = 4999
            elif "Bridal" in str(package): total_amount = 12999
            else: total_amount = 2000

        # --- 3. DATABASE INSERT ---
        try:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO appointments
                (user_id, name, package, service, date, time, status, payment_method)
                VALUES (?, ?, ?, ?, ?, ?, 'Pending', ?)
            """, (session["user_id"], name, package, service, date, time, payment_method))
            
            booking_id = cursor.lastrowid
            conn.commit()
            
            payment_method = request.form.get("payment_method")

# Use print to debug in your terminal - this will show you what Flask actually received
            print(f"DEBUG: User selected {payment_method}")
            if payment_method == "eSewa":
             return render_template("esewa_payment.html", amount=total_amount, booking_id=booking_id)
            elif payment_method == "Khalti":
             return render_template("khalti_payment.html", amount=total_amount, booking_id=booking_id)
            elif payment_method == "Cash at Salon":  # <--- Change this line to match exactly
             flash(f"Booking confirmed! Please pay NPR {total_amount} at the salon.", "success")
             return redirect(url_for("book"))
            else:
                flash("Please select a valid payment method.", "error")
                return redirect(url_for("book"))
        except Exception as e:
            flash(f"Database Error: {str(e)}", "error")
            return redirect(url_for("book"))
        finally:
            conn.close()

    # GET REQUEST: Fetch booked slots to disable them in HTML
    cursor = conn.execute("SELECT date, time FROM appointments WHERE status != 'Cancelled'")
    booked_slots = [f"{row['date']} {row['time']}" for row in cursor.fetchall()]
    conn.close()
   
    conn = get_db()
    user = conn.execute("SELECT name FROM users WHERE id=?", (session["user_id"],)).fetchone()
    conn.close()

    return render_template(
        "book.html",
        categories=CATEGORIES,
        slots=slots,
        services_json=SERVICES,
        booked_slots=booked_slots,
        selected_date="",
        selected_package=selected_package,
        user_name=user['name'] if user else ""
    )


@app.route("/admin", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        if request.form["username"] == "admin" and request.form["password"] == "admin123":
            session["is_admin"] = 1
            return redirect(url_for("admin_dashboard"))

    return render_template("admin_login.html")


# --- ADMIN DASHBOARD ---
@app.route("/admin/dashboard")
def admin_dashboard():
    if not session.get("is_admin"):
        return redirect(url_for("login"))
    conn = get_db()
    # Total users
    total_users = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    # Total bookings for today
    today = datetime.now().strftime('%Y-%m-%d')
    total_bookings_today = conn.execute("SELECT COUNT(*) FROM appointments WHERE date=?", (today,)).fetchone()[0]
    # Revenue summary (sum of prices from completed/paid bookings)
    revenue = 0
    for row in conn.execute("SELECT service, package, status FROM appointments WHERE status IN ('Completed','Paid')"):
        price = 0
        if row['service']:
            for s in SERVICES:
                if s['name'] == row['service']:
                    price = s['price']
                    break
        if price == 0 and row['package']:
            if "Basic" in row['package']: price = 2999
            elif "Classic" in row['package']: price = 4999
            elif "Bridal" in row['package']: price = 12999
            else: price = 2000
        revenue += price
    # Monthly booking trends (last 6 months)
    monthly_trends = conn.execute('''
        SELECT strftime('%Y-%m', date) as month, COUNT(*) as count
        FROM appointments
        WHERE date >= date('now', '-6 months')
        GROUP BY month
        ORDER BY month ASC
    ''').fetchall()
    # Bookings per service type
    service_counts = conn.execute('''
        SELECT service, COUNT(*) as count
        FROM appointments
        WHERE service IS NOT NULL AND service != ''
        GROUP BY service
    ''').fetchall()
    # Appointment trends (last 7 days)
    week_trends = conn.execute('''
        SELECT date, COUNT(*) as count
        FROM appointments
        WHERE date >= date('now', '-6 days')
        GROUP BY date
        ORDER BY date ASC
    ''').fetchall()
    # Recent activities (10 most recent bookings)
    recent_activities = conn.execute('''
        SELECT a.id, u.name, a.service, a.date, a.time, a.status
        FROM appointments a JOIN users u ON a.user_id = u.id
        ORDER BY a.date DESC, a.time DESC LIMIT 10
    ''').fetchall()
    # All users
    users = conn.execute('SELECT id, name, email, phone, is_admin FROM users').fetchall()
    # All appointments for table
    appointments = conn.execute("SELECT * FROM appointments ORDER BY date DESC, time DESC").fetchall()
    conn.close()
    return render_template(
        "admin_dashboard.html",
        appointments=appointments,
        total_users=total_users,
        total_bookings_today=total_bookings_today,
        revenue=revenue,
        monthly_trends=monthly_trends,
        service_counts=service_counts,
        week_trends=week_trends,
        recent_activities=recent_activities,
        users=users
    )

@app.route("/admin/update/<int:appointment_id>", methods=["POST"])
def change_appointment_status(appointment_id):
    if not session.get("is_admin"): return redirect(url_for("login"))
    status = request.form.get("status")
    conn = get_db()
    conn.execute("UPDATE appointments SET status=? WHERE id=?", (status, appointment_id))
    conn.commit()
    conn.close()
    return redirect(url_for("admin_dashboard"))
 
@app.route("/admin/delete/<int:appointment_id>", methods=["POST"])
def delete_appointment(appointment_id):
    if not session.get("is_admin"):
        return redirect(url_for("login"))
    
    conn = get_db()
    conn.execute("DELETE FROM appointments WHERE id=?", (appointment_id,))
    conn.commit()
    conn.close()
    flash("Appointment deleted successfully.", "success")
    return redirect(url_for("admin_dashboard"))

@app.route("/profile")
def profile():
    if not session.get("user_id"):
        return redirect(url_for("login"))
    conn = get_db()
    user = conn.execute("SELECT name, email FROM users WHERE id=?", (session["user_id"],)).fetchone()
    appointments = conn.execute(
        "SELECT service, date, time, status FROM appointments WHERE user_id=? ORDER BY date DESC, time DESC",
        (session["user_id"],)
    ).fetchall()
    conn.close()
    return render_template("profile.html", user=user, appointments=appointments)

# --- PAYMENT HELPERS ---
@app.route("/process_esewa_payment", methods=["POST"])
def process_esewa_payment():
    booking_id = request.form.get("booking_id")
    update_payment_status(booking_id)
    return redirect(url_for("payment_success_page"))

@app.route("/process_khalti_payment", methods=["POST"])
def process_khalti_payment():
    booking_id = request.form.get("booking_id")
    update_payment_status(booking_id)
    return redirect(url_for("payment_success_page"))

def update_payment_status(booking_id):
    conn = get_db()
    conn.execute("UPDATE appointments SET status='Paid' WHERE id=?", (booking_id,))
    conn.commit()
    conn.close()

@app.route("/payment_success")
def payment_success_page():
    return render_template("payment_success.html")

@app.route('/delete_user/<int:user_id>', methods=['POST'])
def delete_user(user_id):
    print(f"DEBUG: Attempting to delete user ID: {user_id}")
    conn = sqlite3.connect('database.db') # Use your actual db name
    cur = conn.cursor()
    
    # The critical SQL command
    cur.execute("DELETE FROM users WHERE id = ?", (user_id,))
    
    conn.commit()  # <--- IF YOU MISS THIS, IT WON'T DELETE
    conn.close()
    
    return redirect(url_for('admin_dashboard'))
@app.route('/edit_user/<int:user_id>')
def edit_user(user_id):
    with sqlite3.connect('database.db') as conn:
        conn.row_factory = sqlite3.Row  # This lets us access columns by name (e.g., user['name'])
        cur = conn.cursor()
        
        # Get the specific user's data
        cur.execute("SELECT * FROM users WHERE id = ?", (user_id,))
        user = cur.fetchone()
    
    if user:
        return render_template('edit_user.html', user=user)
    return "User not found", 404

@app.route('/update_user/<int:user_id>', methods=['POST'])
def update_user(user_id):
    new_name = request.form.get('name')
    new_email = request.form.get('email')
    new_phone = request.form.get('phone')

    # Using 'with' ensures the connection closes automatically
    with sqlite3.connect('database.db') as conn:
        cur = conn.cursor()
        cur.execute("""
            UPDATE users 
            SET name = ?, email = ?, phone = ? 
            WHERE id = ?
        """, (new_name, new_email, new_phone, user_id))
        conn.commit()
    
    return redirect(url_for('admin_dashboard'))


if __name__ == "__main__":
    app.run(debug=True)