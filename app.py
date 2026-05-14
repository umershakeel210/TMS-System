
from flask import send_file
from io import BytesIO
from flask import Flask, render_template, request, redirect, session, url_for, flash, send_file, Response
import io
import csv
import pymysql
from config import Config

app = Flask(__name__)
app.config.from_object(Config)


def get_db_connection():
    return pymysql.connect(
        host=app.config["MYSQL_HOST"],
        user=app.config["MYSQL_USER"],
        password=app.config["MYSQL_PASSWORD"],
        database=app.config["MYSQL_DB"],
        cursorclass=pymysql.cursors.DictCursor
    )
 # =========================
# ROLE HELPERS
# =========================

def login_required():
    if "user_id" not in session:
        return False
    return True

def admin_required():
    if "user_id" not in session:
        return False

    role = session.get("role", "").lower()

    if role != "admin":
        return False

    return True


def manager_or_admin_required():
    if "user_id" not in session:
        return False

    role = session.get("role", "").lower()

    if role not in ["admin", "manager"]:
        return False

    return True


@app.route("/")
def login_page():
    if "user_id" in session:
        return redirect(url_for("dashboard"))

    return render_template("login.html")


@app.route("/login", methods=["POST"])
def login():
    username = request.form.get("username")
    password = request.form.get("password")

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute(
        "SELECT * FROM users WHERE username=%s AND password=%s",
        (username, password)
    )

    user = cursor.fetchone()
    connection.close()

    if user:
        session["user_id"] = user["id"]
        session["role"] = user["role"]
        session["name"] = user["name"]
        session["username"] = user["username"]
     

        return redirect(url_for("dashboard"))

    flash("Invalid username or password")
    return redirect(url_for("login_page"))

@app.route("/dashboard")
def dashboard():
    if "user_id" not in session:
        return redirect(url_for("login_page"))

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute("SELECT COUNT(*) AS total FROM vehicles")
    total_vehicles = cursor.fetchone()["total"]

    cursor.execute("SELECT COUNT(*) AS total FROM drivers")
    total_drivers = cursor.fetchone()["total"]

    cursor.execute("SELECT COUNT(*) AS total FROM trips")
    total_trips = cursor.fetchone()["total"]

    cursor.execute("SELECT COUNT(*) AS total FROM bookings")
    total_bookings = cursor.fetchone()["total"]

    cursor.execute("SELECT IFNULL(SUM(paid_amount), 0) AS total FROM payments")
    total_payments = cursor.fetchone()["total"]

    cursor.execute("SELECT IFNULL(SUM(total_amount), 0) AS total FROM fuel_records")
    total_fuel = cursor.fetchone()["total"]

    cursor.execute("SELECT IFNULL(SUM(amount), 0) AS total FROM expenses")
    total_expenses = cursor.fetchone()["total"]

    cursor.execute("SELECT IFNULL(SUM(cost), 0) AS total FROM maintenance")
    total_maintenance = cursor.fetchone()["total"]

    connection.close()

    return render_template(
        "dashboard.html",
        total_vehicles=total_vehicles,
        total_drivers=total_drivers,
        total_trips=total_trips,
        total_bookings=total_bookings,
        total_payments=total_payments,
        total_fuel=total_fuel,
        total_expenses=total_expenses,
        total_maintenance=total_maintenance
    )

# =========================
# VEHICLE MANAGEMENT
# =========================

@app.route("/vehicles")
def vehicles():
    if "user_id" not in session:
        return redirect(url_for("login_page"))

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute("SELECT * FROM vehicles ORDER BY id DESC")
    vehicles = cursor.fetchall()

    connection.close()

    return render_template("vehicles.html", vehicles=vehicles)


@app.route("/add_vehicle", methods=["POST"])
def add_vehicle():
    if "user_id" not in session:
        return redirect(url_for("login_page"))

    vehicle_no = request.form["vehicle_no"]
    vehicle_type = request.form["vehicle_type"]
    model = request.form["model"]
    capacity = request.form["capacity"]
    insurance_expiry = request.form["insurance_expiry"]
    fitness_expiry = request.form["fitness_expiry"]
    status = request.form.get("status", "Active")

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO vehicles
        (vehicle_no, vehicle_type, model, capacity, insurance_expiry, fitness_expiry, status)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
    """, (
        vehicle_no,
        vehicle_type,
        model,
        capacity,
        insurance_expiry,
        fitness_expiry,
        status
    ))

    connection.commit()
    connection.close()

    return redirect(url_for("vehicles"))


@app.route("/edit_vehicle/<int:id>")
def edit_vehicle(id):
    if "user_id" not in session:
        return redirect(url_for("login_page"))

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute("SELECT * FROM vehicles WHERE id=%s", (id,))
    vehicle = cursor.fetchone()

    connection.close()

    return render_template("edit_vehicle.html", vehicle=vehicle)


@app.route("/update_vehicle/<int:id>", methods=["POST"])
def update_vehicle(id):
    if "user_id" not in session:
        return redirect(url_for("login_page"))

    vehicle_no = request.form["vehicle_no"]
    vehicle_type = request.form["vehicle_type"]
    model = request.form["model"]
    capacity = request.form["capacity"]
    insurance_expiry = request.form["insurance_expiry"]
    fitness_expiry = request.form["fitness_expiry"]
    status = request.form.get("status", "Active")

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute("""
        UPDATE vehicles
        SET vehicle_no=%s,
            vehicle_type=%s,
            model=%s,
            capacity=%s,
            insurance_expiry=%s,
            fitness_expiry=%s,
            status=%s
        WHERE id=%s
    """, (
        vehicle_no,
        vehicle_type,
        model,
        capacity,
        insurance_expiry,
        fitness_expiry,
        status,
        id
    ))

    connection.commit()
    connection.close()

    return redirect(url_for("vehicles"))


@app.route("/delete_vehicle/<int:id>")
def delete_vehicle(id):
    if "user_id" not in session:
        return redirect(url_for("login_page"))

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute("DELETE FROM vehicles WHERE id=%s", (id,))

    connection.commit()
    connection.close()

    return redirect(url_for("vehicles"))


# =========================
# DRIVER MANAGEMENT
# =========================

@app.route("/drivers")
def drivers():
    if "user_id" not in session:
        return redirect(url_for("login_page"))

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT drivers.*, vehicles.vehicle_no
        FROM drivers
        LEFT JOIN vehicles ON drivers.vehicle_id = vehicles.id
        ORDER BY drivers.id DESC
    """)
    drivers = cursor.fetchall()

    cursor.execute("SELECT * FROM vehicles WHERE status='Active'")
    vehicles = cursor.fetchall()

    connection.close()

    return render_template("drivers.html", drivers=drivers, vehicles=vehicles)


@app.route("/add_driver", methods=["POST"])
def add_driver():
    if "user_id" not in session:
        return redirect(url_for("login_page"))

    driver_name = request.form["driver_name"]
    cnic = request.form["cnic"]
    license_no = request.form["license_no"]
    license_expiry = request.form["license_expiry"]
    contact_no = request.form["contact_no"]
    salary = request.form["salary"]
    vehicle_id = request.form["vehicle_id"]
    status = request.form.get("status", "Active")

    if vehicle_id == "":
        vehicle_id = None

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO drivers
        (driver_name, cnic, license_no, license_expiry, contact_no, salary, vehicle_id, status)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
    """, (
        driver_name,
        cnic,
        license_no,
        license_expiry,
        contact_no,
        salary,
        vehicle_id,
        status
    ))

    connection.commit()
    connection.close()

    return redirect(url_for("drivers"))


# =========================
# ROUTE MANAGEMENT
# =========================

@app.route("/routes")
def routes():
    if "user_id" not in session:
        return redirect(url_for("login_page"))

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute("SELECT * FROM routes ORDER BY id DESC")
    routes = cursor.fetchall()

    connection.close()

    return render_template("routes.html", routes=routes)


@app.route("/add_route", methods=["POST"])
def add_route():
    if "user_id" not in session:
        return redirect(url_for("login_page"))

    route_name = request.form["route_name"]
    start_point = request.form["start_point"]
    end_point = request.form["end_point"]
    route_stops = request.form["route_stops"]
    distance = request.form["distance"]
    fare = request.form["fare"]
    status = request.form["status"]

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO routes
        (route_name, start_point, end_point, route_stops, distance, fare, status)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
    """, (
        route_name,
        start_point,
        end_point,
        route_stops,
        distance,
        fare,
        status
    ))

    connection.commit()
    connection.close()

    return redirect(url_for("routes"))


@app.route("/edit_route/<int:id>")
def edit_route(id):
    if "user_id" not in session:
        return redirect(url_for("login_page"))

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute("SELECT * FROM routes WHERE id=%s", (id,))
    route = cursor.fetchone()

    connection.close()

    return render_template("edit_route.html", route=route)


@app.route("/update_route/<int:id>", methods=["POST"])
def update_route(id):
    if "user_id" not in session:
        return redirect(url_for("login_page"))

    route_name = request.form["route_name"]
    start_point = request.form["start_point"]
    end_point = request.form["end_point"]
    route_stops = request.form["route_stops"]
    distance = request.form["distance"]
    fare = request.form["fare"]
    status = request.form["status"]

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute("""
        UPDATE routes
        SET route_name=%s,
            start_point=%s,
            end_point=%s,
            route_stops=%s,
            distance=%s,
            fare=%s,
            status=%s
        WHERE id=%s
    """, (
        route_name,
        start_point,
        end_point,
        route_stops,
        distance,
        fare,
        status,
        id
    ))

    connection.commit()
    connection.close()

    return redirect(url_for("routes"))


@app.route("/delete_route/<int:id>")
def delete_route(id):
    if "user_id" not in session:
        return redirect(url_for("login_page"))

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute("DELETE FROM routes WHERE id=%s", (id,))

    connection.commit()
    connection.close()

    return redirect(url_for("routes"))


# =========================
# TRIP MANAGEMENT
# =========================

@app.route("/trips")
def trips():
    if "user_id" not in session:
        return redirect(url_for("login_page"))

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT 
            trips.*,
            vehicles.vehicle_no,
            drivers.driver_name,
            routes.route_name,
            routes.start_point,
            routes.end_point
        FROM trips
        LEFT JOIN vehicles ON trips.vehicle_id = vehicles.id
        LEFT JOIN drivers ON trips.driver_id = drivers.id
        LEFT JOIN routes ON trips.route_id = routes.id
        ORDER BY trips.id DESC
    """)
    trips = cursor.fetchall()

    cursor.execute("SELECT * FROM vehicles ORDER BY vehicle_no ASC")
    vehicles = cursor.fetchall()

    cursor.execute("SELECT * FROM drivers WHERE status='Active'")
    drivers = cursor.fetchall()

    cursor.execute("SELECT * FROM routes WHERE status='Active'")
    routes = cursor.fetchall()

    connection.close()

    return render_template(
        "trips.html",
        trips=trips,
        vehicles=vehicles,
        drivers=drivers,
        routes=routes
    )


@app.route("/add_trip")
def add_trip_page():
    if "user_id" not in session:
        return redirect(url_for("login_page"))

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute("SELECT * FROM vehicles ORDER BY vehicle_no ASC")
    vehicles = cursor.fetchall()

    cursor.execute("SELECT * FROM drivers ORDER BY driver_name ASC")
    drivers = cursor.fetchall()

    cursor.execute("SELECT * FROM routes ORDER BY route_name ASC")
    routes = cursor.fetchall()

    connection.close()

    return render_template(
        "add_trip.html",
        vehicles=vehicles,
        drivers=drivers,
        routes=routes
    )


@app.route("/add_trip", methods=["POST"])
def add_trip():
    if "user_id" not in session:
        return redirect(url_for("login_page"))

    trip_no = request.form["trip_no"]
    vehicle_id = request.form["vehicle_id"]
    driver_id = request.form["driver_id"]
    route_id = request.form["route_id"]
    trip_date = request.form["trip_date"]
    departure_time = request.form["departure_time"]
    arrival_time = request.form["arrival_time"]
    status = request.form["status"]

    if arrival_time == "":
        arrival_time = None

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO trips
        (trip_no, vehicle_id, driver_id, route_id, trip_date, departure_time, arrival_time, status)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
    """, (
        trip_no,
        vehicle_id,
        driver_id,
        route_id,
        trip_date,
        departure_time,
        arrival_time,
        status
    ))

    connection.commit()
    connection.close()

    return redirect(url_for("trips"))


@app.route("/edit_trip/<int:id>", methods=["GET", "POST"])
def edit_trip(id):
    if "user_id" not in session:
        return redirect(url_for("login_page"))

    connection = get_db_connection()
    cursor = connection.cursor()

    if request.method == "POST":
        trip_no = request.form["trip_no"]
        vehicle_id = request.form["vehicle_id"]
        driver_id = request.form["driver_id"]
        route_id = request.form["route_id"]
        trip_date = request.form["trip_date"]
        departure_time = request.form["departure_time"]
        arrival_time = request.form["arrival_time"]
        status = request.form["status"]

        if arrival_time == "":
            arrival_time = None

        cursor.execute("""
            UPDATE trips
            SET trip_no=%s,
                vehicle_id=%s,
                driver_id=%s,
                route_id=%s,
                trip_date=%s,
                departure_time=%s,
                arrival_time=%s,
                status=%s
            WHERE id=%s
        """, (
            trip_no,
            vehicle_id,
            driver_id,
            route_id,
            trip_date,
            departure_time,
            arrival_time,
            status,
            id
        ))

        connection.commit()
        connection.close()

        return redirect(url_for("trips"))

    cursor.execute("SELECT * FROM trips WHERE id=%s", (id,))
    trip = cursor.fetchone()

    cursor.execute("SELECT * FROM vehicles ORDER BY vehicle_no ASC")
    vehicles = cursor.fetchall()

    cursor.execute("SELECT * FROM drivers ORDER BY driver_name ASC")
    drivers = cursor.fetchall()

    cursor.execute("SELECT * FROM routes ORDER BY route_name ASC")
    routes = cursor.fetchall()

    connection.close()

    return render_template(
        "edit_trips.html",
        trip=trip,
        vehicles=vehicles,
        drivers=drivers,
        routes=routes
    )


# =========================
# BOOKING MANAGEMENT
# =========================

@app.route("/bookings")
def bookings():
    if "user_id" not in session:
        return redirect(url_for("login_page"))

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT 
            bookings.*,
            trips.trip_no,
            trips.trip_date,
            routes.route_name,
            routes.start_point,
            routes.end_point,
            vehicles.vehicle_no,
            drivers.driver_name
        FROM bookings
        INNER JOIN trips ON bookings.trip_id = trips.id
        INNER JOIN routes ON trips.route_id = routes.id
        INNER JOIN vehicles ON trips.vehicle_id = vehicles.id
        INNER JOIN drivers ON trips.driver_id = drivers.id
        ORDER BY bookings.id DESC
    """)

    bookings = cursor.fetchall()
    connection.close()

    return render_template("bookings.html", bookings=bookings)


@app.route("/add_booking", methods=["GET", "POST"])
def add_booking():
    if "user_id" not in session:
        return redirect(url_for("login_page"))

    connection = get_db_connection()
    cursor = connection.cursor()

    if request.method == "POST":

        trip_id = request.form["trip_id"]
        passenger_name = request.form["passenger_name"]
        passenger_cnic = request.form.get("passenger_cnic", "")
        passenger_contact = request.form.get("passenger_contact", "")
        seat_no = request.form["seat_no"]
        persons = request.form["persons"]
        fare_amount = request.form["fare_amount"]
        status = request.form.get("status", "Booked")

        cursor.execute("SELECT COUNT(*) AS total FROM bookings")
        total = cursor.fetchone()["total"] + 1
        booking_no = f"BK-{total:05d}"

        cursor.execute("""
            INSERT INTO bookings
            (
                booking_no,
                trip_id,
                passenger_name,
                passenger_cnic,
                passenger_contact,
                seat_no,
                persons,
                fare_amount,
                status
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (
            booking_no,
            trip_id,
            passenger_name,
            passenger_cnic,
            passenger_contact,
            seat_no,
            persons,
            fare_amount,
            status
        ))

        booking_id = cursor.lastrowid

        cursor.execute("SELECT COUNT(*) AS total FROM payments")
        payment_total = cursor.fetchone()["total"] + 1
        payment_no = f"PAY-{payment_total:05d}"

        cursor.execute("""
            INSERT INTO payments
            (
                payment_no,
                booking_id,
                paid_amount,
                payment_method,
                payment_status,
                remarks
            )
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (
            payment_no,
            booking_id,
            fare_amount,
            "Cash",
            "Paid",
            "Auto payment created from booking"
        ))

        connection.commit()
        connection.close()

        return redirect(url_for("payments"))

    cursor.execute("""
       SELECT 
    trips.id,
    trips.trip_no,
    trips.trip_date,
    routes.route_name,
    routes.start_point,
    routes.end_point,
    routes.fare,
    vehicles.vehicle_no,
    drivers.driver_name
    FROM trips
        LEFT JOIN routes ON trips.route_id = routes.id
        LEFT JOIN vehicles ON trips.vehicle_id = vehicles.id
        LEFT JOIN drivers ON trips.driver_id = drivers.id
        ORDER BY trips.id DESC
    """)
    

    trips = cursor.fetchall()
    connection.close()

    return render_template("add_booking.html", trips=trips)



@app.route("/edit_booking/<int:id>", methods=["GET", "POST"])
def edit_booking(id):
    if "user_id" not in session:
        return redirect(url_for("login_page"))

    connection = get_db_connection()
    cursor = connection.cursor()

    if request.method == "POST":
        trip_id = request.form["trip_id"]
        passenger_name = request.form["passenger_name"]
        passenger_cnic = request.form["passenger_cnic"]
        passenger_contact = request.form["passenger_contact"]
        seat_no = request.form["seat_no"]
        fare_amount = request.form["fare_amount"]
        status = request.form["status"]

        cursor.execute("""
            UPDATE bookings SET
                trip_id = %s,
                passenger_name = %s,
                passenger_cnic = %s,
                passenger_contact = %s,
                seat_no = %s,
                fare_amount = %s,
                status = %s
            WHERE id = %s
        """, (
            trip_id,
            passenger_name,
            passenger_cnic,
            passenger_contact,
            seat_no,
            fare_amount,
            status,
            id
        ))

        connection.commit()
        connection.close()

        return redirect(url_for("bookings"))

    cursor.execute("SELECT * FROM bookings WHERE id = %s", (id,))
    booking = cursor.fetchone()

    cursor.execute("""
        SELECT 
            trips.id,
            trips.trip_no,
            trips.trip_date,
            routes.route_name,
            routes.start_point,
            routes.end_point,
            vehicles.vehicle_no,
            drivers.driver_name
        FROM trips
        INNER JOIN routes ON trips.route_id = routes.id
        INNER JOIN vehicles ON trips.vehicle_id = vehicles.id
        INNER JOIN drivers ON trips.driver_id = drivers.id
        ORDER BY trips.id DESC
    """)

    trips = cursor.fetchall()
    connection.close()

    return render_template("edit_booking.html", booking=booking, trips=trips)


@app.route("/delete_booking/<int:id>")
def delete_booking(id):
    if "user_id" not in session:
        return redirect(url_for("login_page"))

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute("DELETE FROM bookings WHERE id = %s", (id,))

    connection.commit()
    connection.close()

    return redirect(url_for("bookings"))

@app.route("/ticket/<int:id>")
def ticket(id):

    if "user_id" not in session:
        return redirect(url_for("login_page"))

    connection = get_db_connection()
    cursor = connection.cursor(pymysql.cursors.DictCursor)

    cursor.execute("""
        SELECT
            bookings.*,

            trips.trip_no,
            trips.trip_date,
            trips.departure_time,
            trips.arrival_time,

            routes.start_point,
            routes.end_point,
            routes.route_name,

            vehicles.vehicle_no,

            drivers.driver_name

        FROM bookings

        LEFT JOIN trips
            ON bookings.trip_id = trips.id

        LEFT JOIN routes
            ON trips.route_id = routes.id

        LEFT JOIN vehicles
            ON trips.vehicle_id = vehicles.id

        LEFT JOIN drivers
            ON trips.driver_id = drivers.id

        WHERE bookings.id = %s
    """, (id,))

    booking = cursor.fetchone()

    connection.close()

    return render_template(
        "ticket.html",
        booking=booking
    )
# =========================
# PAYMENT MANAGEMENT
# =========================

@app.route("/payments")
def payments():
    if "user_id" not in session:
        return redirect(url_for("login_page"))

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT 
            payments.*,
            bookings.booking_no,
            bookings.passenger_name,
            bookings.seat_no,
            trips.trip_no
        FROM payments
        INNER JOIN bookings ON payments.booking_id = bookings.id
        INNER JOIN trips ON bookings.trip_id = trips.id
        ORDER BY payments.id DESC
    """)

    payments = cursor.fetchall()

    connection.close()

    return render_template("payments.html", payments=payments)


@app.route("/add_payment", methods=["GET", "POST"])
def add_payment():
    if "user_id" not in session:
        return redirect(url_for("login_page"))

    connection = get_db_connection()
    cursor = connection.cursor()

    if request.method == "POST":

        booking_id = request.form["booking_id"]
        paid_amount = request.form["paid_amount"]
        payment_method = request.form["payment_method"]
        payment_status = request.form["payment_status"]
        remarks = request.form["remarks"]

        cursor.execute("SELECT COUNT(*) AS total FROM payments")
        total = cursor.fetchone()["total"] + 1

        payment_no = f"PAY-{total:05d}"

        cursor.execute("""
            INSERT INTO payments
            (
                payment_no,
                booking_id,
                paid_amount,
                payment_method,
                payment_status,
                remarks
            )
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (
            payment_no,
            booking_id,
            paid_amount,
            payment_method,
            payment_status,
            remarks
        ))

        connection.commit()
        connection.close()

        return redirect(url_for("payments"))

    cursor.execute("""
        SELECT 
            bookings.id,
            bookings.booking_no,
            bookings.passenger_name,
            bookings.seat_no,
            bookings.fare_amount,
            trips.trip_no
        FROM bookings
        INNER JOIN trips ON bookings.trip_id = trips.id
        ORDER BY bookings.id DESC
    """)

    bookings = cursor.fetchall()

    connection.close()

    return render_template("add_payment.html", bookings=bookings)


@app.route("/edit_payment/<int:id>", methods=["GET", "POST"])
def edit_payment(id):
    if "user_id" not in session:
        return redirect(url_for("login_page"))

    connection = get_db_connection()
    cursor = connection.cursor()

    if request.method == "POST":

        booking_id = request.form["booking_id"]
        paid_amount = request.form["paid_amount"]
        payment_method = request.form["payment_method"]
        payment_status = request.form["payment_status"]
        remarks = request.form["remarks"]

        cursor.execute("""
            UPDATE payments
            SET booking_id=%s,
                paid_amount=%s,
                payment_method=%s,
                payment_status=%s,
                remarks=%s
            WHERE id=%s
        """, (
            booking_id,
            paid_amount,
            payment_method,
            payment_status,
            remarks,
            id
        ))

        connection.commit()
        connection.close()

        return redirect(url_for("payments"))

    cursor.execute("SELECT * FROM payments WHERE id=%s", (id,))
    payment = cursor.fetchone()

    cursor.execute("""
        SELECT 
            bookings.id,
            bookings.booking_no,
            bookings.passenger_name,
            bookings.seat_no,
            bookings.fare_amount,
            trips.trip_no
        FROM bookings
        INNER JOIN trips ON bookings.trip_id = trips.id
        ORDER BY bookings.id DESC
    """)

    bookings = cursor.fetchall()

    connection.close()

    return render_template(
        "edit_payment.html",
        payment=payment,
        bookings=bookings
    )


@app.route("/delete_payment/<int:id>")
def delete_payment(id):
    if "user_id" not in session:
        return redirect(url_for("login_page"))

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute("DELETE FROM payments WHERE id=%s", (id,))

    connection.commit()
    connection.close()

    return redirect(url_for("payments"))


@app.route("/payment_receipt/<int:id>")
def payment_receipt(id):
    if "user_id" not in session:
        return redirect(url_for("login_page"))

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT 
            payments.*,
            bookings.booking_no,
            bookings.passenger_name,
            bookings.passenger_contact,
            bookings.seat_no,
            trips.trip_no
        FROM payments
        INNER JOIN bookings ON payments.booking_id = bookings.id
        INNER JOIN trips ON bookings.trip_id = trips.id
        WHERE payments.id=%s
    """, (id,))

    payment = cursor.fetchone()

    connection.close()

    return render_template(
        "payment_receipt.html",
        payment=payment
    )





# =========================
# FUEL MANAGEMENT
# =========================

@app.route("/fuel")
def fuel():
    if "user_id" not in session:
        return redirect(url_for("login_page"))

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT 
            fuel_records.*,
            vehicles.vehicle_no,
            drivers.driver_name
        FROM fuel_records
        INNER JOIN vehicles ON fuel_records.vehicle_id = vehicles.id
        LEFT JOIN drivers ON fuel_records.driver_id = drivers.id
        ORDER BY fuel_records.id DESC
    """)

    fuel_records = cursor.fetchall()
    connection.close()

    return render_template("fuel.html", fuel_records=fuel_records)


@app.route("/add_fuel", methods=["GET", "POST"])
def add_fuel():
    if "user_id" not in session:
        return redirect(url_for("login_page"))

    connection = get_db_connection()
    cursor = connection.cursor()

    if request.method == "POST":
        vehicle_id = request.form["vehicle_id"]
        driver_id = request.form["driver_id"]
        fuel_date = request.form["fuel_date"]
        fuel_type = request.form["fuel_type"]
        liters = request.form["liters"]
        rate_per_liter = request.form["rate_per_liter"]
        odometer_reading = request.form["odometer_reading"]
        remarks = request.form["remarks"]

        if driver_id == "":
            driver_id = None

        total_amount = float(liters) * float(rate_per_liter)

        cursor.execute("SELECT COUNT(*) AS total FROM fuel_records")
        total = cursor.fetchone()["total"] + 1
        fuel_no = f"FUEL-{total:05d}"

        cursor.execute("""
            INSERT INTO fuel_records
            (
                fuel_no,
                vehicle_id,
                driver_id,
                fuel_date,
                fuel_type,
                liters,
                rate_per_liter,
                total_amount,
                odometer_reading,
                remarks
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (
            fuel_no,
            vehicle_id,
            driver_id,
            fuel_date,
            fuel_type,
            liters,
            rate_per_liter,
            total_amount,
            odometer_reading,
            remarks
        ))

        connection.commit()
        connection.close()

        return redirect(url_for("fuel"))

    cursor.execute("SELECT * FROM vehicles ORDER BY vehicle_no ASC")
    vehicles = cursor.fetchall()

    cursor.execute("SELECT * FROM drivers ORDER BY driver_name ASC")
    drivers = cursor.fetchall()

    connection.close()

    return render_template(
        "add_fuel.html",
        vehicles=vehicles,
        drivers=drivers
    )


@app.route("/edit_fuel/<int:id>", methods=["GET", "POST"])
def edit_fuel(id):
    if "user_id" not in session:
        return redirect(url_for("login_page"))

    connection = get_db_connection()
    cursor = connection.cursor()

    if request.method == "POST":
        vehicle_id = request.form["vehicle_id"]
        driver_id = request.form["driver_id"]
        fuel_date = request.form["fuel_date"]
        fuel_type = request.form["fuel_type"]
        liters = request.form["liters"]
        rate_per_liter = request.form["rate_per_liter"]
        odometer_reading = request.form["odometer_reading"]
        remarks = request.form["remarks"]

        if driver_id == "":
            driver_id = None

        total_amount = float(liters) * float(rate_per_liter)

        cursor.execute("""
            UPDATE fuel_records
            SET vehicle_id=%s,
                driver_id=%s,
                fuel_date=%s,
                fuel_type=%s,
                liters=%s,
                rate_per_liter=%s,
                total_amount=%s,
                odometer_reading=%s,
                remarks=%s
            WHERE id=%s
        """, (
            vehicle_id,
            driver_id,
            fuel_date,
            fuel_type,
            liters,
            rate_per_liter,
            total_amount,
            odometer_reading,
            remarks,
            id
        ))

        connection.commit()
        connection.close()

        return redirect(url_for("fuel"))

    cursor.execute("SELECT * FROM fuel_records WHERE id=%s", (id,))
    fuel_record = cursor.fetchone()

    cursor.execute("SELECT * FROM vehicles ORDER BY vehicle_no ASC")
    vehicles = cursor.fetchall()

    cursor.execute("SELECT * FROM drivers ORDER BY driver_name ASC")
    drivers = cursor.fetchall()

    connection.close()

    return render_template(
        "edit_fuel.html",
        fuel_record=fuel_record,
        vehicles=vehicles,
        drivers=drivers
    )


@app.route("/delete_fuel/<int:id>")
def delete_fuel(id):
    if "user_id" not in session:
        return redirect(url_for("login_page"))

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute("DELETE FROM fuel_records WHERE id=%s", (id,))

    connection.commit()
    connection.close()

    return redirect(url_for("fuel"))




# =========================
# EXPENSE MANAGEMENT
# =========================

@app.route("/expenses")
def expenses():
    if "user_id" not in session:
        return redirect(url_for("login_page"))

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT 
            expenses.*,
            vehicles.vehicle_no,
            drivers.driver_name
        FROM expenses
        LEFT JOIN vehicles ON expenses.vehicle_id = vehicles.id
        LEFT JOIN drivers ON expenses.driver_id = drivers.id
        ORDER BY expenses.id DESC
    """)

    expenses = cursor.fetchall()
    connection.close()

    return render_template("expenses.html", expenses=expenses)


@app.route("/add_expense", methods=["GET", "POST"])
def add_expense():
    if "user_id" not in session:
        return redirect(url_for("login_page"))

    connection = get_db_connection()
    cursor = connection.cursor()

    if request.method == "POST":
        vehicle_id = request.form["vehicle_id"]
        driver_id = request.form["driver_id"]
        expense_date = request.form["expense_date"]
        expense_category = request.form["expense_category"]
        amount = request.form["amount"]
        payment_method = request.form["payment_method"]
        remarks = request.form["remarks"]

        if vehicle_id == "":
            vehicle_id = None

        if driver_id == "":
            driver_id = None

        cursor.execute("SELECT COUNT(*) AS total FROM expenses")
        total = cursor.fetchone()["total"] + 1
        expense_no = f"EXP-{total:05d}"

        cursor.execute("""
            INSERT INTO expenses
            (
                expense_no,
                vehicle_id,
                driver_id,
                expense_date,
                expense_category,
                amount,
                payment_method,
                remarks
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """, (
            expense_no,
            vehicle_id,
            driver_id,
            expense_date,
            expense_category,
            amount,
            payment_method,
            remarks
        ))

        connection.commit()
        connection.close()

        return redirect(url_for("expenses"))

    cursor.execute("SELECT * FROM vehicles ORDER BY vehicle_no ASC")
    vehicles = cursor.fetchall()

    cursor.execute("SELECT * FROM drivers ORDER BY driver_name ASC")
    drivers = cursor.fetchall()

    connection.close()

    return render_template(
        "add_expense.html",
        vehicles=vehicles,
        drivers=drivers
    )


@app.route("/edit_expense/<int:id>", methods=["GET", "POST"])
def edit_expense(id):
    if "user_id" not in session:
        return redirect(url_for("login_page"))

    connection = get_db_connection()
    cursor = connection.cursor()

    if request.method == "POST":
        vehicle_id = request.form["vehicle_id"]
        driver_id = request.form["driver_id"]
        expense_date = request.form["expense_date"]
        expense_category = request.form["expense_category"]
        amount = request.form["amount"]
        payment_method = request.form["payment_method"]
        remarks = request.form["remarks"]

        if vehicle_id == "":
            vehicle_id = None

        if driver_id == "":
            driver_id = None

        cursor.execute("""
            UPDATE expenses
            SET vehicle_id=%s,
                driver_id=%s,
                expense_date=%s,
                expense_category=%s,
                amount=%s,
                payment_method=%s,
                remarks=%s
            WHERE id=%s
        """, (
            vehicle_id,
            driver_id,
            expense_date,
            expense_category,
            amount,
            payment_method,
            remarks,
            id
        ))

        connection.commit()
        connection.close()

        return redirect(url_for("expenses"))

    cursor.execute("SELECT * FROM expenses WHERE id=%s", (id,))
    expense = cursor.fetchone()

    cursor.execute("SELECT * FROM vehicles ORDER BY vehicle_no ASC")
    vehicles = cursor.fetchall()

    cursor.execute("SELECT * FROM drivers ORDER BY driver_name ASC")
    drivers = cursor.fetchall()

    connection.close()

    return render_template(
        "edit_expense.html",
        expense=expense,
        vehicles=vehicles,
        drivers=drivers
    )


@app.route("/delete_expense/<int:id>")
def delete_expense(id):
    if "user_id" not in session:
        return redirect(url_for("login_page"))

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute("DELETE FROM expenses WHERE id=%s", (id,))

    connection.commit()
    connection.close()

    return redirect(url_for("expenses"))




# =========================
# MAINTENANCE MANAGEMENT
# =========================

@app.route("/maintenance")
def maintenance():
    if "user_id" not in session:
        return redirect(url_for("login_page"))

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT 
            maintenance.*,
            vehicles.vehicle_no,
            vehicles.vehicle_type
        FROM maintenance
        INNER JOIN vehicles ON maintenance.vehicle_id = vehicles.id
        ORDER BY maintenance.id DESC
    """)

    maintenance_records = cursor.fetchall()

    connection.close()

    return render_template(
        "maintenance.html",
        maintenance_records=maintenance_records
    )


@app.route("/add_maintenance", methods=["GET", "POST"])
def add_maintenance():
    if "user_id" not in session:
        return redirect(url_for("login_page"))

    connection = get_db_connection()
    cursor = connection.cursor()

    if request.method == "POST":

        vehicle_id = request.form["vehicle_id"]
        maintenance_date = request.form["maintenance_date"]
        maintenance_type = request.form["maintenance_type"]
        workshop_name = request.form["workshop_name"]
        cost = request.form["cost"]
        next_service_date = request.form["next_service_date"]
        remarks = request.form["remarks"]

        if next_service_date == "":
            next_service_date = None

        cursor.execute("SELECT COUNT(*) AS total FROM maintenance")
        total = cursor.fetchone()["total"] + 1

        maintenance_no = f"MAIN-{total:05d}"

        cursor.execute("""
            INSERT INTO maintenance
            (
                maintenance_no,
                vehicle_id,
                maintenance_date,
                maintenance_type,
                workshop_name,
                cost,
                next_service_date,
                remarks
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """, (
            maintenance_no,
            vehicle_id,
            maintenance_date,
            maintenance_type,
            workshop_name,
            cost,
            next_service_date,
            remarks
        ))

        connection.commit()
        connection.close()

        return redirect(url_for("maintenance"))

    cursor.execute("""
        SELECT * FROM vehicles
        ORDER BY vehicle_no ASC
    """)

    vehicles = cursor.fetchall()

    connection.close()

    return render_template(
        "add_maintenance.html",
        vehicles=vehicles
    )


@app.route("/edit_maintenance/<int:id>", methods=["GET", "POST"])
def edit_maintenance(id):

    if "user_id" not in session:
        return redirect(url_for("login_page"))

    connection = get_db_connection()
    cursor = connection.cursor()

    if request.method == "POST":

        vehicle_id = request.form["vehicle_id"]
        maintenance_date = request.form["maintenance_date"]
        maintenance_type = request.form["maintenance_type"]
        workshop_name = request.form["workshop_name"]
        cost = request.form["cost"]
        next_service_date = request.form["next_service_date"]
        remarks = request.form["remarks"]

        if next_service_date == "":
            next_service_date = None

        cursor.execute("""
            UPDATE maintenance
            SET vehicle_id=%s,
                maintenance_date=%s,
                maintenance_type=%s,
                workshop_name=%s,
                cost=%s,
                next_service_date=%s,
                remarks=%s
            WHERE id=%s
        """, (
            vehicle_id,
            maintenance_date,
            maintenance_type,
            workshop_name,
            cost,
            next_service_date,
            remarks,
            id
        ))

        connection.commit()
        connection.close()

        return redirect(url_for("maintenance"))

    cursor.execute(
        "SELECT * FROM maintenance WHERE id=%s",
        (id,)
    )

    maintenance_record = cursor.fetchone()

    cursor.execute("""
        SELECT * FROM vehicles
        ORDER BY vehicle_no ASC
    """)

    vehicles = cursor.fetchall()

    connection.close()

    return render_template(
        "edit_maintenance.html",
        maintenance_record=maintenance_record,
        vehicles=vehicles
    )


@app.route("/delete_maintenance/<int:id>")
def delete_maintenance(id):

    if "user_id" not in session:
        return redirect(url_for("login_page"))

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute(
        "DELETE FROM maintenance WHERE id=%s",
        (id,)
    )

    connection.commit()
    connection.close()

    return redirect(url_for("maintenance"))




# =========================
# REPORTS
# =========================

@app.route("/reports")
def reports():

    if "user_id" not in session:
        return redirect(url_for("login_page"))

    connection = get_db_connection()
    cursor = connection.cursor()

    # Total Vehicles
    cursor.execute("SELECT COUNT(*) AS total FROM vehicles")
    total_vehicles = cursor.fetchone()["total"]

    # Total Drivers
    cursor.execute("SELECT COUNT(*) AS total FROM drivers")
    total_drivers = cursor.fetchone()["total"]

    # Total Trips
    cursor.execute("SELECT COUNT(*) AS total FROM trips")
    total_trips = cursor.fetchone()["total"]

    # Total Bookings
    cursor.execute("SELECT COUNT(*) AS total FROM bookings")
    total_bookings = cursor.fetchone()["total"]

    # Total Payments
    cursor.execute("""
        SELECT IFNULL(SUM(paid_amount), 0) AS total
        FROM payments
    """)
    total_payments = cursor.fetchone()["total"]

    # Total Fuel Cost
    cursor.execute("""
        SELECT IFNULL(SUM(total_amount), 0) AS total
        FROM fuel_records
    """)
    total_fuel = cursor.fetchone()["total"]

    # Total Expenses
    cursor.execute("""
        SELECT IFNULL(SUM(amount), 0) AS total
        FROM expenses
    """)
    total_expenses = cursor.fetchone()["total"]

    # Total Maintenance
    cursor.execute("""
        SELECT IFNULL(SUM(cost), 0) AS total
        FROM maintenance
    """)
    total_maintenance = cursor.fetchone()["total"]

    connection.close()

    return render_template(
        "reports.html",
        total_vehicles=total_vehicles,
        total_drivers=total_drivers,
        total_trips=total_trips,
        total_bookings=total_bookings,
        total_payments=total_payments,
        total_fuel=total_fuel,
        total_expenses=total_expenses,
        total_maintenance=total_maintenance
    )
    
    
    # =========================
# ALERTS / REMINDERS
# =========================

@app.route("/alerts")
def alerts():
    if "user_id" not in session:
        return redirect(url_for("login_page"))

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT *
        FROM vehicles
        WHERE insurance_expiry <= DATE_ADD(CURDATE(), INTERVAL 30 DAY)
        ORDER BY insurance_expiry ASC
    """)
    insurance_alerts = cursor.fetchall()

    cursor.execute("""
        SELECT *
        FROM vehicles
        WHERE fitness_expiry <= DATE_ADD(CURDATE(), INTERVAL 30 DAY)
        ORDER BY fitness_expiry ASC
    """)
    fitness_alerts = cursor.fetchall()

    cursor.execute("""
        SELECT *
        FROM drivers
        WHERE license_expiry <= DATE_ADD(CURDATE(), INTERVAL 30 DAY)
        ORDER BY license_expiry ASC
    """)
    license_alerts = cursor.fetchall()

    cursor.execute("""
        SELECT 
            maintenance.*,
            vehicles.vehicle_no
        FROM maintenance
        INNER JOIN vehicles ON maintenance.vehicle_id = vehicles.id
        WHERE maintenance.next_service_date <= DATE_ADD(CURDATE(), INTERVAL 30 DAY)
        ORDER BY maintenance.next_service_date ASC
    """)
    service_alerts = cursor.fetchall()

    connection.close()

    return render_template(
        "alerts.html",
        insurance_alerts=insurance_alerts,
        fitness_alerts=fitness_alerts,
        license_alerts=license_alerts,
        service_alerts=service_alerts
    )
    
    
    # =========================
# USER MANAGEMENT
# # =========================
# USER MANAGEMENT
# =========================
# =========================
# USER MANAGEMENT
# =========================

@app.route("/users")
def users():

    if not admin_required():
        flash("Only Admin can access User Management.")
        return redirect(url_for("dashboard"))

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute("SELECT * FROM users ORDER BY id DESC")
    users = cursor.fetchall()

    connection.close()

    return render_template("users.html", users=users)


@app.route("/add_user", methods=["GET", "POST"])
def add_user():

    if not admin_required():
        flash("Only Admin can access User Management.")
        return redirect(url_for("dashboard"))

    if request.method == "POST":

        name = request.form["name"]
        username = request.form["username"]
        password = request.form["password"]
        role = request.form["role"]
        status = request.form["status"]

        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute("""
            INSERT INTO users
            (name, username, password, role, status)
            VALUES (%s, %s, %s, %s, %s)
        """, (
            name,
            username,
            password,
            role,
            status
        ))

        connection.commit()
        connection.close()

        return redirect(url_for("users"))

    return render_template("add_user.html")


@app.route("/edit_user/<int:id>", methods=["GET", "POST"])
def edit_user(id):

    if not admin_required():
        flash("Only Admin can access User Management.")
        return redirect(url_for("dashboard"))

    connection = get_db_connection()
    cursor = connection.cursor()

    if request.method == "POST":

        name = request.form["name"]
        username = request.form["username"]
        password = request.form["password"]
        role = request.form["role"]
        status = request.form["status"]

        cursor.execute("""
            UPDATE users
            SET name=%s,
                username=%s,
                password=%s,
                role=%s,
                status=%s
            WHERE id=%s
        """, (
            name,
            username,
            password,
            role,
            status,
            id
        ))

        connection.commit()
        connection.close()

        return redirect(url_for("users"))

    cursor.execute(
        "SELECT * FROM users WHERE id=%s",
        (id,)
    )

    user = cursor.fetchone()

    connection.close()

    return render_template(
        "edit_user.html",
        user=user
    )


@app.route("/delete_user/<int:id>")
def delete_user(id):

    if not admin_required():
        flash("Only Admin can access User Management.")
        return redirect(url_for("dashboard"))

    if session["user_id"] == id:
        flash("You cannot delete your own logged-in account.")
        return redirect(url_for("users"))

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute(
        "DELETE FROM users WHERE id=%s",
        (id,)
    )

    connection.commit()
    connection.close()

    return redirect(url_for("users"))

# =========================
# PROFIT REPORT
# =========================

@app.route("/profit_report", methods=["GET", "POST"])
def profit_report():
    if "user_id" not in session:
        return redirect(url_for("login_page"))

    from_date = request.form.get("from_date")
    to_date = request.form.get("to_date")

    connection = get_db_connection()
    cursor = connection.cursor()

    if from_date and to_date:

        cursor.execute("""
            SELECT IFNULL(SUM(paid_amount), 0) AS total_income
            FROM payments
            WHERE DATE(payment_date) BETWEEN %s AND %s
            AND payment_status = 'Paid'
        """, (from_date, to_date))

        income = cursor.fetchone()["total_income"]

        cursor.execute("""
            SELECT IFNULL(SUM(total_amount), 0) AS total_fuel
            FROM fuel_records
            WHERE fuel_date BETWEEN %s AND %s
        """, (from_date, to_date))

        fuel = cursor.fetchone()["total_fuel"]

        cursor.execute("""
            SELECT IFNULL(SUM(amount), 0) AS total_expenses
            FROM expenses
            WHERE expense_date BETWEEN %s AND %s
        """, (from_date, to_date))

        expenses = cursor.fetchone()["total_expenses"]

        cursor.execute("""
            SELECT IFNULL(SUM(cost), 0) AS total_maintenance
            FROM maintenance
            WHERE maintenance_date BETWEEN %s AND %s
        """, (from_date, to_date))

        maintenance = cursor.fetchone()["total_maintenance"]

    else:

        cursor.execute("""
            SELECT IFNULL(SUM(paid_amount), 0) AS total_income
            FROM payments
            WHERE MONTH(payment_date) = MONTH(CURDATE())
            AND YEAR(payment_date) = YEAR(CURDATE())
            AND payment_status = 'Paid'
        """)
        income = cursor.fetchone()["total_income"]

        cursor.execute("""
            SELECT IFNULL(SUM(total_amount), 0) AS total_fuel
            FROM fuel_records
            WHERE MONTH(fuel_date) = MONTH(CURDATE())
            AND YEAR(fuel_date) = YEAR(CURDATE())
        """)
        fuel = cursor.fetchone()["total_fuel"]

        cursor.execute("""
            SELECT IFNULL(SUM(amount), 0) AS total_expenses
            FROM expenses
            WHERE MONTH(expense_date) = MONTH(CURDATE())
            AND YEAR(expense_date) = YEAR(CURDATE())
        """)
        expenses = cursor.fetchone()["total_expenses"]

        cursor.execute("""
            SELECT IFNULL(SUM(cost), 0) AS total_maintenance
            FROM maintenance
            WHERE MONTH(maintenance_date) = MONTH(CURDATE())
            AND YEAR(maintenance_date) = YEAR(CURDATE())
        """)
        maintenance = cursor.fetchone()["total_maintenance"]

    total_cost = fuel + expenses + maintenance
    net_profit = income - total_cost

    connection.close()

    return render_template(
        "profit_report.html",
        total_income=income,
        total_fuel=fuel,
        total_expenses=expenses,
        total_maintenance=maintenance,
        total_cost=total_cost,
        net_profit=net_profit,
        from_date=from_date,
        to_date=to_date
    )





@app.route("/download_profit_excel")
def download_profit_excel():
    if "user_id" not in session:
        return redirect(url_for("login_page"))

    from_date = request.args.get("from_date")
    to_date = request.args.get("to_date")

    connection = get_db_connection()
    cursor = connection.cursor()

    if from_date and to_date:

        cursor.execute("""
            SELECT IFNULL(SUM(paid_amount), 0) AS total_income
            FROM payments
            WHERE DATE(payment_date) BETWEEN %s AND %s
            AND payment_status = 'Paid'
        """, (from_date, to_date))
        income = cursor.fetchone()["total_income"]

        cursor.execute("""
            SELECT IFNULL(SUM(total_amount), 0) AS total_fuel
            FROM fuel_records
            WHERE fuel_date BETWEEN %s AND %s
        """, (from_date, to_date))
        fuel = cursor.fetchone()["total_fuel"]

        cursor.execute("""
            SELECT IFNULL(SUM(amount), 0) AS total_expenses
            FROM expenses
            WHERE expense_date BETWEEN %s AND %s
        """, (from_date, to_date))
        expenses = cursor.fetchone()["total_expenses"]

        cursor.execute("""
            SELECT IFNULL(SUM(cost), 0) AS total_maintenance
            FROM maintenance
            WHERE maintenance_date BETWEEN %s AND %s
        """, (from_date, to_date))
        maintenance = cursor.fetchone()["total_maintenance"]

        report_title = f"Profit Report From {from_date} To {to_date}"

    else:

        cursor.execute("""
            SELECT IFNULL(SUM(paid_amount), 0) AS total_income
            FROM payments
            WHERE MONTH(payment_date) = MONTH(CURDATE())
            AND YEAR(payment_date) = YEAR(CURDATE())
            AND payment_status = 'Paid'
        """)
        income = cursor.fetchone()["total_income"]

        cursor.execute("""
            SELECT IFNULL(SUM(total_amount), 0) AS total_fuel
            FROM fuel_records
            WHERE MONTH(fuel_date) = MONTH(CURDATE())
            AND YEAR(fuel_date) = YEAR(CURDATE())
        """)
        fuel = cursor.fetchone()["total_fuel"]

        cursor.execute("""
            SELECT IFNULL(SUM(amount), 0) AS total_expenses
            FROM expenses
            WHERE MONTH(expense_date) = MONTH(CURDATE())
            AND YEAR(expense_date) = YEAR(CURDATE())
        """)
        expenses = cursor.fetchone()["total_expenses"]

        cursor.execute("""
            SELECT IFNULL(SUM(cost), 0) AS total_maintenance
            FROM maintenance
            WHERE MONTH(maintenance_date) = MONTH(CURDATE())
            AND YEAR(maintenance_date) = YEAR(CURDATE())
        """)
        maintenance = cursor.fetchone()["total_maintenance"]

        report_title = "Current Month Profit Report"

    connection.close()

    total_cost = fuel + expenses + maintenance
    net_profit = income - total_cost

    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow([report_title])
    writer.writerow([])
    writer.writerow(["Report", "Amount"])
    writer.writerow(["Total Ticket Income", income])
    writer.writerow(["Fuel Cost", fuel])
    writer.writerow(["Expenses", expenses])
    writer.writerow(["Maintenance Cost", maintenance])
    writer.writerow(["Total Cost", total_cost])
    writer.writerow(["Net Profit", net_profit])

    response = Response(
        output.getvalue(),
        mimetype="text/csv"
    )

    response.headers["Content-Disposition"] = "attachment; filename=profit_report.csv"

    return response
@app.route("/check_trip_alerts")
def check_trip_alerts():
    if "user_id" not in session:
        return {"status": "unauthorized"}

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT id, trip_no
        FROM trips
        WHERE status = 'Scheduled'
        AND trip_date = CURDATE()
        AND departure_time <= CURTIME()
    """)

    trips = cursor.fetchall()

    for trip in trips:
        cursor.execute("""
            UPDATE trips
            SET status = 'Started'
            WHERE id = %s
        """, (trip["id"],))

    connection.commit()
    connection.close()

    return {
        "status": "success",
        "trips": trips
    }



@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login_page"))


if __name__ == "__main__":
    app.run(debug=True)