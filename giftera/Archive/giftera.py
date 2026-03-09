from flask import Flask, render_template, redirect, url_for, session, request
from flask_sqlalchemy import SQLAlchemy
from werkzeug.utils import secure_filename
import os
import uuid
from datetime import datetime, timedelta, timezone
import zoneinfo   # Python 3.9+ built-in

app = Flask(__name__)
app.secret_key = "super-secret-key"

# ================= UPLOAD CONFIG =================
UPLOAD_FOLDER = "static/uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

# ================= DATABASE CONFIG =================
app.config['SQLALCHEMY_DATABASE_URI'] = "sqlite:///userinfo.db"
app.config['SQLALCHEMY_BINDS'] = {
    'user_orders': "sqlite:///user_orders.db",
    'user_gifts': "sqlite:///user_gifts.db"
}
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.permanent_session_lifetime = timedelta(days=30)

db = SQLAlchemy(app)

# ================= INDIA TIME FUNCTION =================
def indian_time():
    ist = zoneinfo.ZoneInfo("Asia/Kolkata")
    return datetime.now(ist).replace(tzinfo=None)
# ==================================================
# ===================== MODELS =====================
# ==================================================

class Userinfo(db.Model):
    sno = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), nullable=False)
    phone = db.Column(db.String(15), nullable=False)

#----------------------website----------------------
class WebUser(db.Model):
    __bind_key__ = 'user_orders'
    __tablename__ = "web_users"

    id = db.Column(db.Integer, primary_key=True)

    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120),  nullable=False)
    phone = db.Column(db.String(15),  nullable=False)

    orders = db.relationship(
        "OrderUser",
        back_populates="user",
        cascade="all, delete-orphan"
    )
class OrderUser(db.Model):
    __bind_key__ = 'user_orders'
    __tablename__ = "order_users"

    id = db.Column(db.Integer, primary_key=True)
    user_email = db.Column(db.String(120),
                           db.ForeignKey("web_users.email"),
                           nullable=False)

    name = db.Column(db.String(100), nullable=False)
    age = db.Column(db.Integer, nullable=False)
    gender = db.Column(db.String(10), nullable=False)
    relationship = db.Column(db.String(100), nullable=False)
    interest = db.Column(db.String(200), nullable=False)
    occasion = db.Column(db.String(100), nullable=False)
    special_message = db.Column(db.String(800))
    created_at = db.Column(db.DateTime, default=indian_time)
    image = db.Column(db.String(500000))

    user = db.relationship("WebUser", back_populates="orders")

#---------------------------gift-------------------------------
class GiftUser(db.Model):
    __bind_key__ = 'user_gifts'
    __tablename__ = "gift_users"

    id = db.Column(db.Integer, primary_key=True)

    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), nullable=False)
    phone = db.Column(db.String(15),  nullable=False)

    orders = db.relationship(
        "GiftOrder",
        back_populates="user",
        cascade="all, delete-orphan"
    )
class GiftOrder(db.Model):
    __bind_key__ = 'user_gifts'
    __tablename__ = "gift_orders"

    id = db.Column(db.Integer, primary_key=True)
    user_email = db.Column(db.String(120),
                           db.ForeignKey("gift_users.email"),
                           nullable=False)

    name = db.Column(db.String(100), nullable=False)
    age = db.Column(db.Integer, nullable=False)
    gender = db.Column(db.String(10), nullable=False)
    relationship = db.Column(db.String(100), nullable=False)
    gift_type = db.Column(db.String(50), nullable=False)
    interest = db.Column(db.String(200), nullable=False)
    occasion = db.Column(db.String(100), nullable=False)
    budget = db.Column(db.String(50), nullable=False)
    address = db.Column(db.String(500), nullable=False)

    created_at = db.Column(db.DateTime, default=indian_time)

    user = db.relationship("GiftUser", back_populates="orders")
# ==================================================
# ===================== ROUTES =====================
# ==================================================

@app.route("/")
def intro():
    if session.get("intro_seen"):
        return redirect(url_for("home"))
    return render_template("intro.html")

@app.route("/intro-done")
def intro_done():
    session["intro_seen"] = True
    return redirect(url_for("home"))

@app.route("/register", methods=["GET", "POST"])
def register():

    if session.get("user_email"):
        return redirect(url_for("home"))

    if request.method == "POST":
        name = request.form.get("name")
        email = request.form.get("email")
        phone = request.form.get("phone")

        existing_user = Userinfo.query.filter_by(email=email).first()

        if existing_user:
            session.permanent = True
            session["user_email"] = email
            return redirect(url_for("home"))

        new_user = Userinfo(name=name, email=email, phone=phone)
        webuser = WebUser(name=name, email=email, phone=phone)
        giftuser = GiftUser(name=name, email=email, phone=phone)

        db.session.add(new_user)
        db.session.add(webuser)
        db.session.add(giftuser)
        db.session.commit()

        session.permanent = True
        session["user_email"] = email
        return redirect(url_for("home"))

    return render_template("register.html")

# ================= HOME =================
@app.route("/home")
def home():
    return render_template("home.html")

@app.route("/website_form", methods=["GET", "POST"])
def website_form():

    # ✅ 1. Check login first
    if "user_email" not in session:
        return redirect(url_for("register"))

    user_email = session.get("user_email")
    user = WebUser.query.filter_by(email=user_email).first()

    # Extra safety check
    if not user:
        session.clear()
        return redirect(url_for("register"))

    # ✅ 2. Ensure upload folder exists
    os.makedirs(app.config.get("UPLOAD_FOLDER", "static/uploads"), exist_ok=True)

    # ================= POST =================
    if request.method == "POST":

        # -------- Get Form Data --------
        name = request.form.get("name", "").strip()
        age_raw = request.form.get("age", "").strip()
        gender = request.form.get("gender", "").strip()
        relationship = request.form.get("relationship", "").strip()
        interest = request.form.get("interest", "").strip()
        occasion = request.form.get("occasion", "").strip()
        special_message = request.form.get("special_message", "").strip()
        website_type = request.form.get("website_type", "").strip()

        # -------- Required Validation --------
        if not all([name, age_raw, gender, relationship, interest, occasion]):
            return render_template("webf.html", error="Please fill all required fields")

        # -------- Age Validation --------
        try:
            age = int(age_raw)
            if age <= 0 or age > 120:
                return render_template("webf.html", error="Invalid age")
        except ValueError:
            return render_template("webf.html", error="Age must be a number")

        # -------- File Collection --------
        uploaded_files = []

        for file in request.files.values():
            if file and file.filename.strip() != "":
                uploaded_files.append(file)

        # If "With Photo" selected but no image uploaded
        if website_type.lower() == "with photo" and len(uploaded_files) == 0:
            return render_template("webf.html", error="Please upload at least one photo")

        # -------- Save Files --------
        saved_filenames = []

        try:
            for file in uploaded_files:
                filename = secure_filename(file.filename)
                unique_name = f"{uuid.uuid4().hex}_{filename}"
                file_path = os.path.join(app.config["UPLOAD_FOLDER"], unique_name)
                file.save(file_path)
                saved_filenames.append(unique_name)

        except Exception as e:
            return render_template("webf.html", error=f"File upload failed: {e}")

        # -------- Save Order in DB --------
        try:
            new_order = OrderUser(
                user_email=user.email,
                name=name,
                age=age,
                gender=gender,
                relationship=relationship,
                interest=interest,
                occasion=occasion,
                special_message=special_message if special_message else None,
                image=",".join(saved_filenames) if saved_filenames else None
            )

            db.session.add(new_order)
            db.session.commit()

            return redirect(url_for("pay1"))   # /qr69 route

        except Exception as e:
            db.session.rollback()

            # Cleanup uploaded files if DB fails
            for filename in saved_filenames:
                try:
                    path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
                    if os.path.exists(path):
                        os.remove(path)
                except:
                    pass

            return render_template("webf.html", error=f"Order save failed: {e}")

    # ================= GET =================
    return render_template("webf.html")

# ================= GIFT FORM =================
@app.route("/gift_form", methods=["GET", "POST"])
def gift_form():

    # ✅ 1. Login check
    if "user_email" not in session:
        return redirect(url_for("register"))

    user_email = session.get("user_email")
    user = GiftUser.query.filter_by(email=user_email).first()

    # Extra safety (agar DB me user missing ho)
    if not user:
        session.clear()
        return redirect(url_for("register"))

    # ================= GET =================
    if request.method == "GET":
        return render_template("giftf.html")

    # ================= POST =================

    # -------- Collect Form Data --------
    name = request.form.get("name", "").strip()
    age_raw = request.form.get("age", "").strip()
    gender = request.form.get("gender", "").strip()
    relationship = request.form.get("relationship", "").strip()
    gift_type = request.form.get("type", "").strip()
    interest = request.form.get("interest", "").strip()
    occasion = request.form.get("occasion", "").strip()
    budget = request.form.get("budget", "").strip()

    # Address combine safely
    address_parts = [
        request.form.get("street", "").strip(),
        request.form.get("area", "").strip(),
        request.form.get("landmark", "").strip(),
        request.form.get("city", "").strip(),
        request.form.get("state", "").strip(),
        request.form.get("pincode", "").strip()
    ]

    address = ", ".join([part for part in address_parts if part])

    # -------- Required Validation --------
    if not all([name, age_raw, gender, relationship, gift_type, interest, occasion, budget, address]):
        return render_template("giftf.html", error="Please fill all required fields")

    # -------- Age Validation --------
    try:
        age = int(age_raw)
        if age <= 0 or age > 120:
            return render_template("giftf.html", error="Invalid age")
    except ValueError:
        return render_template("giftf.html", error="Age must be a number")

    # -------- Save to Database --------
    try:
        new_order = GiftOrder(
            user_email=user_email,
            name=name,
            age=age,
            gender=gender,
            relationship=relationship,
            gift_type=gift_type,
            interest=interest,
            occasion=occasion,
            budget=budget,
            address=address
        )

        db.session.add(new_order)
        db.session.commit()

        return redirect(url_for("pay2"))  # /qr49

    except Exception as e:
        db.session.rollback()
        return render_template("giftf.html", error=f"Order save failed: {e}")
# ================= ADMIN =================

@app.route("/users_orders")
def users_orders():
    users = WebUser.query.all()
    return render_template("web_order.html", users=users)

@app.route("/gift_orders")
def users():
    users = GiftUser.query.all()
    return render_template("gift_order.html", users=users)


@app.route('/admin')
def admin():
    return render_template('admin.html')

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        if request.form.get("name") == "ayush" and request.form.get("password") == "1234":
            return redirect(url_for("admin"))
        return render_template("alert1.html")
    return render_template("login.html")

# ================= LOGOUT =================

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("register"))


@app.route("/qr69")
def pay1():
    return render_template('qr_69.html')



@app.route("/qr49")
def pay2():
    return render_template('qr_49.html')

@app.route("/history")
def history():

    # ✅ Login check
    if "user_email" not in session:
        return redirect(url_for("register"))

    user_email = session.get("user_email")

    user = WebUser.query.filter_by(email=user_email).first()
    gift_orders = GiftOrder.query.filter_by(user_email=user_email).all()
    website_orders = OrderUser.query.filter_by(user_email=user_email).all()

    return render_template(
        "history.html",
        user=user,
        gift_orders=gift_orders,
        website_orders=website_orders
    )

@app.route('/delete/<int:sno>')
def delete(sno):
    user = Userinfo.query.get_or_404(sno)

    # Auto logout
    if session.get("user_email") == user.email:
        session.clear()

    # Also delete from other tables
    WebUser.query.filter_by(email=user.email).delete()
    GiftUser.query.filter_by(email=user.email).delete()

    db.session.delete(user)
    db.session.commit()

    return redirect('/database')

@app.route('/database')
def clear():
    users= Userinfo.query.all()
    return render_template('database.html',users=users)
# ================= RUN =================

if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True)
