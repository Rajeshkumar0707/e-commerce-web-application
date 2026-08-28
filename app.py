from flask import Flask, render_template, redirect, url_for, session, request
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv
import os
import mysql.connector

load_dotenv()

app = Flask(__name__)
app.secret_key = "ecommerce-secret-key"

def get_db_connection():
    return mysql.connector.connect(
        host=os.getenv("DB_HOST"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        database=os.getenv("DB_NAME")
    )


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/products")
def product_page():
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute("SELECT * FROM products")
    products = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template("products.html", products=products)


@app.route("/product/<int:product_id>")
def product_details(product_id):
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute(
        "SELECT * FROM products WHERE Id = %s",
        (product_id,)
    )

    product = cursor.fetchone()

    cursor.close()
    connection.close()

    return render_template("product_details.html", product=product)



@app.route("/cart")
def cart():
    cart_items = session.get("cart", [])

    products = []

    if cart_items:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        for product_id in cart_items:
            cursor.execute(
                "SELECT * FROM products WHERE Id = %s",
                (product_id,)
            )

            product = cursor.fetchone()

            if product:
                products.append(product)

        cursor.close()
        connection.close()

    total = sum(float(product["Price"]) for product in products)

    return render_template(
        "cart.html",
        products=products,
        total=total
    )

@app.route("/add-to-cart/<int:product_id>")
def add_to_cart(product_id):
    if "cart" not in session:
        session["cart"] = []

    cart = session["cart"]

    if product_id not in cart:
        cart.append(product_id)

    session["cart"] = cart

    return redirect(url_for("cart"))

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form["Name"]
        email = request.form["Email"]
        password = request.form["Password"]

        hashed_password = generate_password_hash(password)

        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute(
            "INSERT INTO users (Name, Email, Password) VALUES (%s, %s, %s)",
            (name, email, hashed_password)
        )

        connection.commit()

        cursor.close()
        connection.close()

        return redirect(url_for("login"))

    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["Email"]
        password = request.form["Password"]

        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            "SELECT * FROM users WHERE Email = %s",
            (email,)
        )

        user = cursor.fetchone()

        cursor.close()
        connection.close()

        if user and check_password_hash(user["Password"], password):
            session["user_id"] = user["Id"]
            session["user_name"] = user["Name"]

            return redirect(url_for("home"))

        return "Invalid email or password"

    return render_template("login.html")

@app.route("/logout")
def logout():
    session.pop("user_id", None)
    session.pop("user_name", None)

    return redirect(url_for("home"))

@app.route("/checkout", methods=["GET", "POST"])
def checkout():
    if "user_id" not in session:
        return redirect(url_for("login"))

    cart_items = session.get("cart", [])
    products = []

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    for product_id in cart_items:
        cursor.execute(
            "SELECT * FROM products WHERE Id = %s",
            (product_id,)
        )

        product = cursor.fetchone()

        if product:
            products.append(product)

    if request.method == "POST":

        for product in products:
            cursor.execute(
                """
                INSERT INTO orders
                (User_Id, Product_Id, Product_Name, Price)
                VALUES (%s, %s, %s, %s)
                """,
                (
                    session["user_id"],
                    product["Id"],
                    product["Name"],
                    product["Price"]
                )
            )

        connection.commit()

        cursor.close()
        connection.close()

        session["cart"] = []

        return redirect(url_for("home"))

    cursor.close()
    connection.close()

    total = sum(float(product["Price"]) for product in products)

    return render_template(
        "checkout.html",
        products=products,
        total=total
    )

@app.route("/my-orders")
def my_orders():
    if "user_id" not in session:
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute(
        """
        SELECT * FROM orders
        WHERE User_Id = %s
        ORDER BY Order_Date DESC
        """,
        (session["user_id"],)
    )

    orders = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template("my_orders.html", orders=orders)

if __name__ == "__main__":
    app.run(debug=True)