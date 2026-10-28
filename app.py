import io
import logging
import os
import secrets
from datetime import datetime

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
                SELECT food_id, food_name, price, description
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
                    """
                    INSERT INTO orders
                        (customer_id, staff_id, time, status, total_amount,
                         pickup_token, payment_method)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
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
                       c.name, o.payment_method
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

    return render_template("order_status.html", order=order, items=items)


@app.errorhandler(Exception)
def handle_unexpected_error(error):
    if isinstance(error, HTTPException):
        return error

    app.logger.exception("Unhandled application error")
    return "Internal Server Error. Check the service logs.", 500


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", "5000")),
        debug=False,
    )