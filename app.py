import hmac
import io
import logging
import os
import secrets
import time
from datetime import datetime, timedelta
from decimal import Decimal

import psycopg2
import qrcode
import qrcode.image.svg
from flask import Flask, render_template, session, redirect, url_for, request, abort
from werkzeug.exceptions import HTTPException
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.middleware.proxy_fix import ProxyFix

from database import get_connection


app = Flask(__name__)
# На Render сайт стоит за прокси: без этого ссылки в QR получились бы с http://
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)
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
    {"id": 1, "name": "Downtown",   "address": "Abay Ave 10, Almaty",       "lat": 43.2389, "lon": 76.9455, "hours": "09:00 – 23:00"},
    {"id": 2, "name": "Mega Mall",  "address": "Rozybakiev St 247, Almaty", "lat": 43.2018, "lon": 76.8934, "hours": "10:00 – 22:00"},
    {"id": 3, "name": "University", "address": "Satpayev St 22, Almaty",    "lat": 43.2350, "lon": 76.9285, "hours": "08:00 – 21:00"},
]

# 1.0 = реальное время готовки; для показа поставьте 0.1 (10 мин -> 1 мин)
COOK_TIME_SCALE = float(os.environ.get("COOK_TIME_SCALE", "1"))


DELIVERY_FEE = Decimal("500")   # доставка курьером
BONUS_RATE = Decimal("0.05")    # 5% заказа возвращается бонусами
WELCOME_BONUS = 200             # бонусы за регистрацию

STAFF_STATUSES = ["Pending", "Cooking", "Ready", "Completed"]
STAFF_LOGIN = os.environ.get("STAFF_LOGIN", "admin")
STAFF_PASSWORD = os.environ.get("STAFF_PASSWORD", "")
# Вход для сотрудников работает только если заданы пароль и свой SECRET_KEY
STAFF_ENABLED = bool(STAFF_PASSWORD) and app.config["SECRET_KEY"] != "dev-only-change-me"


def csrf_token():
    if "csrf" not in session:
        session["csrf"] = secrets.token_urlsafe(16)
    return session["csrf"]


def csrf_ok():
    sent = request.form.get("csrf", "")
    return hmac.compare_digest(sent.encode(), session.get("csrf", "x").encode())


STAFF_SESSION_SECONDS = 4 * 3600   # доступ сотрудника сам заканчивается через 4 часа
LOGIN_FAILS = {}                   # ip -> времена неудачных попыток входа
MAX_FAILS, FAIL_WINDOW = 8, 600    # 8 неудач за 10 минут -> блокировка


def staff_required():
    return session.get("staff") is True and time.time() < session.get("staff_until", 0)


def start_staff_session():
    session.pop("user_id", None)
    session.pop("user_name", None)
    session["staff"] = True
    session["staff_until"] = time.time() + STAFF_SESSION_SECONDS


def start_client_session(user_id, name):
    session.pop("staff", None)
    session.pop("staff_until", None)
    session["user_id"], session["user_name"] = user_id, name


def login_blocked():
    now = time.time()
    fails = [t for t in LOGIN_FAILS.get(request.remote_addr, []) if now - t < FAIL_WINDOW]
    LOGIN_FAILS[request.remote_addr] = fails
    return len(fails) >= MAX_FAILS


def login_failed():
    LOGIN_FAILS.setdefault(request.remote_addr, []).append(time.time())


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
        "user_name": session.get("user_name"),
        "cart_count": len(session.get("cart", [])),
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
    popular = []

    try:
        connection = get_connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    "SELECT food_id, food_name, price, description FROM menu "
                    "ORDER BY (SELECT COALESCE(SUM(quantity), 0) FROM order_items "
                    "WHERE order_items.food_id = menu.food_id) DESC, food_id LIMIT 4"
                )
                popular = cursor.fetchall()
        finally:
            connection.close()
    except Exception:
        app.logger.exception("Could not load popular dishes")

    return render_template("index.html", categories=CATEGORIES, popular=popular)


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


@app.template_filter("money")
def money(value):
    try:
        n = Decimal(value)
    except Exception:
        return value
    n = n.quantize(Decimal("1")) if n == n.to_integral() else n.quantize(Decimal("0.01"))
    return f"{n:,}".replace(",", "\u00a0") + " ₸"


def parse_coord(value, low, high):
    try:
        x = float(value)
    except (TypeError, ValueError):
        return None
    return x if low <= x <= high else None


def phone_digits(value):
    return "".join(ch for ch in (value or "") if ch.isdigit())


def calc_totals(cursor, cart_ids, customer):
    """Считает сумму заказа на сервере: промокод, бонусы, доставка."""
    items = get_cart_items(cursor, cart_ids)
    subtotal = sum((i[2] * i[3] for i in items), Decimal(0))

    discount = Decimal(0)
    code = (customer.get("promo") or "").strip().upper()
    promo_ok = True

    if code:
        cursor.execute(
            "SELECT percent FROM promo_codes WHERE code = %s AND active", (code,)
        )
        row = cursor.fetchone()
        if row:
            discount = (subtotal * row[0] / 100).quantize(Decimal("0.01"))
        else:
            promo_ok = False

    bonus_used = 0
    user_id = session.get("user_id")

    if user_id and customer.get("use_bonus"):
        cursor.execute("SELECT bonus FROM users WHERE user_id = %s", (user_id,))
        row = cursor.fetchone()
        bonus_used = int(min(row[0] if row else 0, subtotal - discount))

    fee = DELIVERY_FEE if customer.get("delivery") == "courier" else Decimal(0)

    return {
        "items": items,
        "subtotal": subtotal,
        "discount": discount,
        "bonus_used": bonus_used,
        "fee": fee,
        "total": subtotal - discount - bonus_used + fee,
        "promo_ok": promo_ok,
        "code": code,
    }


@app.route("/checkout", methods=["GET", "POST"])
def checkout():
    cart_ids = session.get("cart", [])

    if not cart_ids:
        return redirect(url_for("cart"))

    user_id = session.get("user_id")

    if request.method == "GET":
        prefill, bonus = None, 0

        if user_id:
            connection = get_connection()
            try:
                with connection.cursor() as cursor:
                    cursor.execute(
                        "SELECT name, phone, bonus FROM users WHERE user_id = %s",
                        (user_id,),
                    )
                    row = cursor.fetchone()
            finally:
                connection.close()
            if row:
                prefill, bonus = row[:2], row[2]

        return render_template(
            "checkout.html", prefill=prefill, bonus=bonus, fee=DELIVERY_FEE
        )

    name = (request.form.get("name") or "").strip()[:100]
    phone = (request.form.get("phone") or "").strip()[:20]
    delivery = "courier" if request.form.get("delivery") == "courier" else "pickup"
    address = (request.form.get("address") or "").strip()[:200]

    if not name or not phone:
        return "Please fill in your name and phone.", 400

    if delivery == "courier" and len(address) < 5:
        return "Please enter the delivery address.", 400

    session["customer"] = {
        "name": name,
        "phone": phone,
        "delivery": delivery,
        "address": address if delivery == "courier" else "",
        "promo": (request.form.get("promo") or "").strip().upper()[:30],
        "use_bonus": request.form.get("use_bonus") == "1",
        "lat": parse_coord(request.form.get("lat"), -90, 90) if delivery == "courier" else None,
        "lon": parse_coord(request.form.get("lon"), -180, 180) if delivery == "courier" else None,
    }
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
        connection = get_connection()
        try:
            with connection.cursor() as cursor:
                totals = calc_totals(cursor, cart_ids, customer)
        finally:
            connection.close()

        promo_error = not totals["promo_ok"]

        if promo_error:
            customer["promo"] = ""
            session["customer"] = customer

        return render_template(
            "payment.html",
            methods=PAYMENT_METHODS,
            t=totals,
            promo_error=promo_error,
        )

    method = request.form.get("method")

    if method not in PAYMENT_METHODS:
        return "Please choose a payment method.", 400

    user_id = session.get("user_id")

    connection = get_connection()

    try:
        with connection:
            with connection.cursor() as cursor:
                t = calc_totals(cursor, cart_ids, customer)
                cart_items, total = t["items"], t["total"]

                cursor.execute(
                    """
                    INSERT INTO customers (name, phone)
                    VALUES (%s, %s)
                    RETURNING customer_id
                    """,
                    (customer["name"], customer["phone"]),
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
                         pickup_token, payment_method, branch_id, ready_at,
                         user_id, discount, bonus_used, delivery_address,
                         delivery_fee, delivery_lat, delivery_lon)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s,
                            %s, %s, %s, %s, %s, %s, %s)
                    RETURNING order_id
                    """,
                    (
                        customer_id, 1, datetime.now(), "Pending", total,
                        pickup_token, method, get_branch()["id"], ready_at,
                        user_id, t["discount"], t["bonus_used"],
                        customer["address"] or None, t["fee"],
                        customer.get("lat"), customer.get("lon"),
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

                earned = 0
                if user_id:
                    paid = t["subtotal"] - t["discount"] - t["bonus_used"]
                    earned = int(paid * BONUS_RATE)
                    cursor.execute(
                        "UPDATE users SET bonus = bonus - %s + %s WHERE user_id = %s",
                        (t["bonus_used"], earned, user_id),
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

    return redirect(url_for("order_status", token=pickup_token))


@app.route("/register", methods=["GET", "POST"])
@app.route("/login", methods=["GET", "POST"])
def auth():
    mode = "register" if request.path == "/register" else "login"
    error = ""

    if request.method == "POST":
        if not csrf_ok():
            abort(400)

        name = (request.form.get("name") or "").strip()[:100]
        phone = phone_digits(request.form.get("phone"))[:20]
        password = request.form.get("password", "")

        if mode == "login" and login_blocked():
            return render_template(
                "auth.html", mode=mode, welcome=WELCOME_BONUS,
                error="Too many attempts. Try again in 10 minutes.",
            ), 429

        if mode == "login" and STAFF_ENABLED:
            login_raw = (request.form.get("phone") or "").strip()
            if hmac.compare_digest(login_raw.encode(), STAFF_LOGIN.encode()) and \
                    hmac.compare_digest(password.encode(), STAFF_PASSWORD.encode()):
                start_staff_session()
                return redirect(url_for("staff_panel"))

        connection = get_connection()

        try:
            with connection:
                with connection.cursor() as cursor:
                    if mode == "register":
                        if not name or len(phone) < 10 or len(password) < 6:
                            error = "Enter name, phone (10+ digits) and password (6+ characters)."
                        else:
                            cursor.execute(
                                "INSERT INTO users (name, phone, password_hash, bonus) "
                                "VALUES (%s, %s, %s, %s) RETURNING user_id",
                                (name, phone, generate_password_hash(password), WELCOME_BONUS),
                            )
                            user = (cursor.fetchone()[0], name)
                    else:
                        cursor.execute(
                            "SELECT user_id, name, password_hash FROM users WHERE phone = %s",
                            (phone,),
                        )
                        row = cursor.fetchone()
                        if row and check_password_hash(row[2], password):
                            user = (row[0], row[1])
                        else:
                            error = "Wrong phone or password."
        except psycopg2.errors.UniqueViolation:
            error = "This phone is already registered. Please log in."
        finally:
            connection.close()

        if mode == "login" and error:
            login_failed()

        if not error:
            start_client_session(*user)
            return redirect(url_for("account"))

    return render_template("auth.html", mode=mode, error=error, welcome=WELCOME_BONUS)


@app.route("/logout", methods=["POST"])
def logout():
    if csrf_ok():
        session.pop("staff", None)
        session.pop("user_id", None)
        session.pop("user_name", None)
    return redirect(url_for("home"))


@app.route("/account")
def account():
    user_id = session.get("user_id")

    if not user_id:
        return redirect(url_for("auth"))

    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT name, phone, bonus FROM users WHERE user_id = %s", (user_id,)
            )
            user = cursor.fetchone()

            cursor.execute(
                "SELECT order_id, time, status, total_amount, pickup_token "
                "FROM orders WHERE user_id = %s ORDER BY order_id DESC LIMIT 50",
                (user_id,),
            )
            orders = cursor.fetchall()
    finally:
        connection.close()

    if user is None:
        session.clear()
        return redirect(url_for("auth"))

    return render_template("account.html", user=user, orders=orders, rate=int(BONUS_RATE * 100))


@app.route("/order/<token>")
def order_status(token):
    """Страница, которую открывает QR-код: показывает заказ для выдачи."""
    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT o.order_id, o.status, o.total_amount, o.time,
                       c.name, o.payment_method, o.ready_at, o.branch_id,
                       o.discount, o.bonus_used, o.delivery_fee,
                       o.delivery_address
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
        subtotal=order[2] - order[10] + order[8] + order[9],
        payment_label=PAYMENT_METHODS.get(order[5], order[5] or "—"),
        qr_svg=make_qr_svg(url_for("order_status", token=token, _external=True)),
        kaspi_qr_svg=(
            make_qr_svg(kaspi_qr_data(order[0])) if order[5] == "kaspi" else ""
        ),
        kaspi_phone=os.environ.get("KASPI_PHONE", ""),
    )


@app.route("/staff/logout", methods=["POST"])
def staff_logout():
    if csrf_ok():
        session.pop("staff", None)
    return redirect(url_for("home"))


@app.route("/staff")
def staff_panel():
    if not staff_required():
        abort(404)

    try:
        branch_filter = int(request.args.get("branch", 0))
    except ValueError:
        branch_filter = 0

    show_all = request.args.get("show") == "all"

    sql = (
        "SELECT o.order_id, o.time, o.status, o.total_amount, o.payment_method, "
        "o.branch_id, c.name, c.phone, o.pickup_token, o.delivery_address, "
        "o.delivery_lat, o.delivery_lon "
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