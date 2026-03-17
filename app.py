from flask import Flask, render_template, request, redirect, session
from flask_sqlalchemy import SQLAlchemy
import qrcode
import os

app = Flask(__name__)

app.secret_key = "traffic_secret"

# DATABASE
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)


class Violation(db.Model):

    id = db.Column(db.Integer, primary_key=True)
    vehicle_number = db.Column(db.String(50))
    violation_type = db.Column(db.String(100))
    location = db.Column(db.String(100))
    date = db.Column(db.String(20))
    fine_amount = db.Column(db.Integer)
    status = db.Column(db.String(20), default="Unpaid")



@app.route("/login", methods=["GET","POST"])
def login():

    if request.method == "POST":

        username = request.form["username"]
        password = request.form["password"]

        if username == "police" and password == "1234":

            session["user"] = username
            return redirect("/")

    return render_template("login.html")




@app.route("/logout")
def logout():

    session.pop("user", None)
    return redirect("/login")




@app.route("/")
def index():

    # CHECK LOGIN
    if "user" not in session:
        return redirect("/login")

    return render_template("index.html")




@app.route("/add", methods=["GET","POST"])
def add():

    if "user" not in session:
        return redirect("/login")

    if request.method == "POST":

        vehicle = request.form["vehicle_number"]
        vtype = request.form["violation_type"]
        location = request.form["location"]
        date = request.form["date"]
        fine = request.form["fine_amount"]

        new_violation = Violation(
            vehicle_number=vehicle,
            violation_type=vtype,
            location=location,
            date=date,
            fine_amount=fine
        )

        db.session.add(new_violation)
        db.session.commit()

        # GENERATE QR CODE
        url = f"http://127.0.0.1:5001/status/{new_violation.id}"

        img = qrcode.make(url)

        path = f"static/qr_{new_violation.id}.png"

        img.save(path)

        return redirect("/history")

    return render_template("add.html")




@app.route("/history", methods=["GET","POST"])
def history():

    if "user" not in session:
        return redirect("/login")

    query = Violation.query

    if request.method == "POST":

        vehicle = request.form["vehicle_number"]
        vtype = request.form["violation_type"]
        date = request.form["date"]
        status = request.form["status"]

        if vehicle:
            query = query.filter(Violation.vehicle_number.contains(vehicle))

        if vtype:
            query = query.filter_by(violation_type=vtype)

        if date:
            query = query.filter_by(date=date)

        if status:
            query = query.filter_by(status=status)

    violations = query.all()

    return render_template("history.html", violations=violations)




@app.route("/pay/<int:id>")
def pay(id):

    if "user" not in session:
        return redirect("/login")

    violation = Violation.query.get(id)

    violation.status = "Paid"

    db.session.commit()

    return redirect("/history")




@app.route("/status/<int:id>")
def status(id):

    violation = Violation.query.get(id)

    return render_template("status.html", violation=violation)




if __name__ == "__main__":

    if not os.path.exists("database.db"):
        with app.app_context():
            db.create_all()

    app.run(debug=True, port=5001)