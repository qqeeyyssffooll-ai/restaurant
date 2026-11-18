import hmac
import io
import logging
import os
import secrets
from datetime import datetime, timedelta

import qrcode
import qrcode.image.svg
from flask import Flask, render_template, session, redirect, url_for, request, abort
from werkzeug.exceptions import HTTPException
from werkzeug.middleware.proxy_fix import ProxyFix

from database import get_connection


app = Flask(__name__)
# На Render сайт стоит за прокси: без этого ссылки в QR получились бы с http://
app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-only-change-me")

logging.basicConfig(level=logging.INFO)

CATEGORIES = [
    "Fast Food",
    "Soups & Rice",
    "Pasta & Pizza",
    "Salads & Desserts",
    "Drinks",
]


# Филиалы (адреса-заглушки: замените на свои)
BRANCHES = [
    {"id": 1, "name": "Downtown",   "address": "Abay Ave 10, Almaty",       "hours": "09:00 – 23:00"},
    {"id": 2, "name": "Mega Mall",  "address": "Rozybakiev St 247, Almaty", "hours": "10:00 – 22:00"},
    {"id": 3, "name": "University", "address": "Satpayev St 22, Almaty",    "hours": "08:00 – 21:00"},
]

# 1.0 = реальное время готовки; для показа поставьте 0.1 (10 мин -> 1 мин)
COOK_TIME_SCALE = float(os.environ.get("COOK_TIME_SCALE", "1"))


STAFF_STATUSES = ["Pending", "Cooking", "Ready", "Completed"]
STAFF_PASSWORD = os.environ.get("STAFF_PASSWORD", "")
# Вход для сотрудников работает только если заданы пароль и свой SECRET_KEY
STAFF_ENABLED = bool(STAFF_PASSWORD) and app.config["SECRET_KEY"] != "dev-only-change-me"


def csrf_token():
    if "csrf" not in session:
        session["csrf"] = secrets.token_urlsafe(16)
    return session["csrf"]


def csrf_ok():
    sent = request.form.get("csrf", "")
    return hmac.compare_digest(sent, session.get("csrf", "x"))


def staff_required():
    return session.get("staff") is True


def get_branch():
    bid = session.get("branch_id", 1)
    return next((b for b in BRANCHES if b["id"] == bid), BRANCHES[0])


@app.context_processor
def inject_branch():
    return {
        "branch": get_branch(),
        "branches": BRANCHES,
        "csrf": csrf_token(),
        "is_staff": staff_required(),
        "statuses": STAFF_STATUSES,
    }


def make_qr_svg(data):
    """Возвращает QR-код как строку SVG (без Pillow, ничего не пишется на диск)."""
    img = qrcode.make(
        data,
        image_factory=qrcode.image.svg.SvgPathImage,
        box_size=10,
        border=2,
    )
    buffer = io.BytesIO()
    img.save(buffer)
    return buffer.getvalue().decode("utf-8")


def kaspi_qr_data(order_id):
    """Данные для «Kaspi QR»: номер владельца из KASPI_PHONE (tel:+7...)."""
    phone = os.environ.get("KASPI_PHONE", "")
    digits = "".join(ch for ch in phone if ch.isdigit())

    if not digits:
        return f"kaspi-demo-order-{order_id}"

    return f"tel:+{digits}"


def get_cart_items(cursor, cart):
    # Нормализуем ID, сохранённые в сессии.
    cart_ids = []

    for food_id in cart:
        try:
            cart_ids.append(int(food_id))
        except (TypeError, ValueError):
            continue

    if not cart_ids:
        return []

    ids = sorted(set(cart_ids))

    cursor.execute(
        """
        SELECT food_id, food_name, price
        FROM menu
        WHERE food_id = ANY(%s)
        ORDER BY food_id
        """,
        (ids,),
    )

    return [
        (food_id, name, price, cart_ids.count(food_id))
        for food_id, name, price in cursor.fetchall()
    ]


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/menu/<int:page>")
def menu_page(page):
    page = max(1, min(page, len(CATEGORIES)))
    category = CATEGORIES[page - 1]

    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT food_id, food_name, price, description, cook_minutes
                FROM menu
                WHERE category = %s
                ORDER BY food_id
                """,
                (category,),
            )
            foods = cursor.fetchall()
    finally:
        connection.close()

    return render_template(
        "menu.html",
        foods=foods,
        category=category,
        page=page,
        total_pages=len(CATEGORIES),
        categories=CATEGORIES,
        cart=session.get("cart", []),
    )


@app.route("/add_to_cart/<int:food_id>")
def add_to_cart(food_id):
    cart = session.get("cart", [])
    cart.append(food_id)
    session["cart"] = cart

    return redirect(url_for("home"))


@app.route("/increase/<int:food_id>")
def increase(food_id):
    cart = session.get("cart", [])
    cart.append(food_id)
    session["cart"] = cart

    return redirect(url_for("cart"))


@app.route("/decrease/<int:food_id>")
def decrease(food_id):
    cart = session.get("cart", [])

    if food_id in cart:
        cart.remove(food_id)

    session["cart"] = cart
    return redirect(url_for("cart"))


@app.route("/cart")
def cart():
    cart_ids = session.get("cart", [])
    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            cart_items = get_cart_items(cursor, cart_ids)
    finally:
        connection.close()

    total = sum(item[2] * item[3] for item in cart_items)

    return render_template(
        "cart.html",
        cart_items=cart_items,
        total=total,
    )


@app.route("/checkout", methods=["GET", "POST"])
def checkout():
    cart_ids = session.get("cart", [])

    if not cart_ids:
        return redirect(url_for("cart"))

    if request.method == "GET":
        return render_template("checkout.html")

    name = (request.form.get("name") or "").strip()
    phone = (request.form.get("phone") or "").strip()

    if not name or not phone:
        return "Please fill in your name and phone.", 400

    session["customer"] = {"name": name, "phone": phone}
    return redirect(url_for("payment"))


PAYMENT_METHODS = {
    "cash": "Cash",
    "kaspi": "Kaspi QR",
    "card": "Card",
}


@app.route("/payment", methods=["GET", "POST"])
def payment():
    cart_ids = session.get("cart", [])
    customer = session.get("customer")

    if not cart_ids:
        return redirect(url_for("cart"))

    if not customer:
        return redirect(url_for("checkout"))

    if request.method == "GET":
        return render_template("payment.html", methods=PAYMENT_METHODS)

    method = request.form.get("method")

    if method not in PAYMENT_METHODS:
        return "Please choose a payment method.", 400

    name = customer["name"]
    phone = customer["phone"]

    connection = get_connection()

    try:
        with connection:
            with connection.cursor() as cursor:
                cart_items = get_cart_items(cursor, cart_ids)
                total = sum(item[2] * item[3] for item in cart_items)

                cursor.execute(
                    """
                    INSERT INTO customers (name, phone)
                    VALUES (%s, %s)
                    RETURNING customer_id
                    """,
                    (name, phone),
                )
                customer_id = cursor.fetchone()[0]

                pickup_token = secrets.token_urlsafe(16)

                cursor.execute(
                    "SELECT COALESCE(MAX(cook_minutes), 10) FROM menu "
                    "WHERE food_id = ANY(%s)",
                    ([item[0] for item in cart_items],),
                )
                cook_seconds = int(cursor.fetchone()[0] * 60 * COOK_TIME_SCALE)
                ready_at = datetime.now() + timedelta(seconds=cook_seconds)

                cursor.execute(
                    """
                    INSERT INTO orders
                        (customer_id, staff_id, time, status, total_amount,
                         pickup_token, payment_method, branch_id, ready_at)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                    RETURNING order_id
                    """,
                    (
                        customer_id,
                        1,
                        datetime.now(),
                        "Pending",
                        total,
                        pickup_token,
                        method,
                        get_branch()["id"],
                        ready_at,
                    ),
                )
                order_id = cursor.fetchone()[0]

                for food_id, _food_name, price, quantity in cart_items:
                    cursor.execute(
                        """
                        INSERT INTO order_items
                            (order_id, food_id, quantity, price)
                        VALUES (%s, %s, %s, %s)
                        """,
                        (order_id, food_id, quantity, price),
                    )

                cursor.execute(
                    """
                    SELECT m.food_name, oi.quantity, oi.price
                    FROM order_items AS oi
                    JOIN menu AS m ON oi.food_id = m.food_id
                    WHERE oi.order_id = %s
                    """,
                    (order_id,),
                )
                items = cursor.fetchall()
    finally:
        connection.close()

    session["cart"] = []
    session.pop("customer", None)

    pickup_url = url_for("order_status", token=pickup_token, _external=True)

    return render_template(
        "order_success.html",
        order_id=order_id,
        items=items,
        total=total,
        qr_svg=make_qr_svg(pickup_url),
        payment_method=method,
        remaining=cook_seconds,
        payment_label=PAYMENT_METHODS[method],
        kaspi_qr_svg=(
            make_qr_svg(kaspi_qr_data(order_id))
            if method == "kaspi"
            else ""
        ),
        kaspi_phone=os.environ.get("KASPI_PHONE", ""),
    )


@app.route("/order/<token>")
def order_status(token):
    """Страница, которую открывает QR-код: показывает заказ для выдачи."""
    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT o.order_id, o.status, o.total_amount, o.time,
                       c.name, o.payment_method, o.ready_at, o.branch_id
                FROM orders AS o
                JOIN customers AS c ON o.customer_id = c.customer_id
                WHERE o.pickup_token = %s
                """,
                (token,),
            )
            order = cursor.fetchone()

            if order is None:
                abort(404)

            cursor.execute(
                """
                SELECT m.food_name, oi.quantity, oi.price
                FROM order_items AS oi
                JOIN menu AS m ON oi.food_id = m.food_id
                WHERE oi.order_id = %s
                ORDER BY oi.order_item_id
                """,
                (order[0],),
            )
            items = cursor.fetchall()
    finally:
        connection.close()

    remaining = 0
    if order[6] and order[1] not in ("Ready", "Completed"):
        remaining = max(0, int((order[6] - datetime.now()).total_seconds()))

    branch = next((b for b in BRANCHES if b["id"] == order[7]), None)

    return render_template(
        "order_status.html",
        order=order,
        items=items,
        remaining=remaining,
        order_branch=branch,
    )


@app.route("/staff/login", methods=["GET", "POST"])
def staff_login():
    if not STAFF_ENABLED:
        return "Staff login is disabled: set STAFF_PASSWORD and SECRET_KEY.", 503

    error = ""

    if request.method == "POST":
        password = request.form.get("password", "")

        if csrf_ok() and hmac.compare_digest(password, STAFF_PASSWORD):
            session["staff"] = True
            return redirect(url_for("staff_panel"))

        error = "Wrong password"

    return render_template("staff_login.html", error=error)


@app.route("/staff/logout", methods=["POST"])
def staff_logout():
    if csrf_ok():
        session.pop("staff", None)
    return redirect(url_for("home"))


@app.route("/staff")
def staff_panel():
    if not staff_required():
        return redirect(url_for("staff_login"))

    try:
        branch_filter = int(request.args.get("branch", 0))
    except ValueError:
        branch_filter = 0

    show_all = request.args.get("show") == "all"

    sql = (
        "SELECT o.order_id, o.time, o.status, o.total_amount, o.payment_method, "
        "o.branch_id, c.name, c.phone, o.pickup_token "
        "FROM orders AS o JOIN customers AS c ON o.customer_id = c.customer_id "
        "WHERE (%s = 0 OR o.branch_id = %s) "
        "AND (%s OR o.status <> 'Completed') "
        "ORDER BY o.order_id DESC LIMIT 50"
    )

    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute(sql, (branch_filter, branch_filter, show_all))
            orders = cursor.fetchall()

            items = {}
            if orders:
                cursor.execute(
                    "SELECT oi.order_id, m.food_name, oi.quantity "
                    "FROM order_items AS oi JOIN menu AS m ON oi.food_id = m.food_id "
                    "WHERE oi.order_id = ANY(%s) ORDER BY oi.order_item_id",
                    ([o[0] for o in orders],),
                )
                for order_id, name, qty in cursor.fetchall():
                    items.setdefault(order_id, []).append(f"{name} × {qty}")
    finally:
        connection.close()

    return render_template(
        "staff.html",
        orders=orders,
        items=items,
        branch_filter=branch_filter,
        show_all=show_all,
        branch_names={b["id"]: b["name"] for b in BRANCHES},
    )


@app.route("/staff/order/<int:order_id>/status", methods=["POST"])
def staff_set_status(order_id):
    if not staff_required():
        abort(403)

    status = request.form.get("status")

    if not csrf_ok() or status not in STAFF_STATUSES:
        abort(400)

    connection = get_connection()

    try:
        with connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    "UPDATE orders SET status = %s WHERE order_id = %s",
                    (status, order_id),
                )
    finally:
        connection.close()

    return redirect(request.form.get("next") or url_for("staff_panel"))


@app.route("/branches")
def branches_page():
    return render_template("branches.html")


@app.route("/branch/<int:bid>")
def choose_branch(bid):
    if any(b["id"] == bid for b in BRANCHES):
        session["branch_id"] = bid
    return redirect(url_for("menu_page", page=1))


@app.route("/reviews", methods=["GET", "POST"])
@app.route("/reviews/<int:bid>", methods=["GET", "POST"])
def reviews(bid=None):
    current = next((b for b in BRANCHES if b["id"] == bid), get_branch())

    connection = get_connection()

    try:
        with connection:
            with connection.cursor() as cursor:
                if request.method == "POST":
                    author = (request.form.get("author") or "").strip()[:50]
                    comment = (request.form.get("comment") or "").strip()[:500]
                    try:
                        rating = int(request.form.get("rating", 0))
                    except ValueError:
                        rating = 0

                    if not author or not 1 <= rating <= 5:
                        return "Enter your name and a rating from 1 to 5.", 400

                    cursor.execute(
                        "INSERT INTO reviews (branch_id, author, rating, comment) "
                        "VALUES (%s, %s, %s, %s)",
                        (current["id"], author, rating, comment),
                    )
                    return redirect(url_for("reviews", bid=current["id"]))

                cursor.execute(
                    "SELECT author, rating, comment, created_at FROM reviews "
                    "WHERE branch_id = %s ORDER BY created_at DESC LIMIT 50",
                    (current["id"],),
                )
                rows = cursor.fetchall()

                cursor.execute(
                    "SELECT COALESCE(AVG(rating), 0), COUNT(*) FROM reviews "
                    "WHERE branch_id = %s",
                    (current["id"],),
                )
                avg, count = cursor.fetchone()
    finally:
        connection.close()

    return render_template(
        "reviews.html",
        current=current,
        rows=rows,
        avg=round(float(avg), 1),
        count=count,
    )


@app.errorhandler(Exception)
def handle_unexpected_error(error):
    if isinstance(error, HTTPException):
        return error

    app.logger.exception("Unhandled application error")

    # Временно для отладки: задайте DEBUG_ERRORS=1 в Environment на Render,
    # и вместо общей надписи страница покажет тип и текст ошибки.
    if os.environ.get("DEBUG_ERRORS") == "1":
        return f"{type(error).__name__}: {error}", 500

    return "Internal Server Error. Check the service logs.", 500


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", "5000")),
        debug=False,
    )