# This is a sample Python script.
ALLOWED_STATUSES = ("created", "confirmed", "rejected")
from flask import Flask, request, jsonify
import datetime
from extension import db
from flask_swagger_ui import get_swaggerui_blueprint
from models import Product, Order
import requests
import json


app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///app.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False  # отключает лишние сигналы, экономит память
app.config['SQLALCHEMY_ECHO'] = True

SWAGGER_URL = '/docs'
API_URL = '/static/swagger.yaml'

swaggerui_blueprint = get_swaggerui_blueprint(
    SWAGGER_URL,
    API_URL,
    config={'app_name': "Мой Flask API"}  # Название, которое будет отображаться
)
app.register_blueprint(swaggerui_blueprint, url_prefix=SWAGGER_URL)
# печатать SQL-запросы в консоль (для отладки)
db.init_app(app)

@app.get('/health')
def health():
    return jsonify({"mes":"ok"})
@app.post("/api/v1/orders")
def PostOrders():
    data = request.get_json()
    cus = data["customer_id"]
    items = data["items"]
    products = []
    total_price = 0
    for i in range(len(items)):
        product_id = items[i]["product_id"]
        quantity = items[i]["quantity"]
        response = requests.get(
    f'http://127.0.0.1:5001/api/v1/products/{product_id}',
            timeout=5)

        resjson = response.json()
        if resjson["stock"] < quantity:
            return jsonify({
                "error": f"Недостаточно товара {product_id} на складе",
            }), 409
        products.append(resjson)
        price = resjson["price"]
        total_price += price * quantity
    new_order = Order(
        price = total_price,
        status = "created",
        customer_id = cus
    )
    db.session.add(new_order)
    db.session.commit()
    order_id = new_order.id
    for i in range(len(items)):
        product_id = items[i]["product_id"]
        quantity = items[i]["quantity"]
        product = products[i]

        new_product = Product(
            id_order = order_id,
            name = product["name"],
            description = product["description"],
            price = product["price"],
            stock = quantity
        )
        db.session.add(new_product)
        payload = {'id': product_id, 'stock': quantity}
        response = requests.post('http://127.0.0.1:5001/api/v1/sale', json=payload)
    payload = {'event_type': "order", 'order_id': order_id, "customer_id":cus,"created_at":datetime.datetime.now().isoformat()}
    response = requests.post('http://127.0.0.1:5002/internal/v1/notifications/notifications_created', json=payload)
    db.session.commit()
    return jsonify({"id": order_id, "total_price": total_price}), 201

@app.get('/api/v1/products')
def get_products():
    data = db.session.query(Product).all()
    return jsonify([
        {
            "id": p.id,
            "name": p.name,
            "description": p.description,
            "price": p.price,
            "stock": p.stock,
        }
        for p in data
    ])
@app.get('/api/v1/orders')
def get_orders():
    data = db.session.query(Order).all()
    return jsonify([
        {
            "id": p.id,
            "price": p.price,
            "status": p.status,
            "customer_id": p.customer_id
        }
        for p in data
    ])
@app.get('/api/v1/product_order_id/<int:order_id>')
def product_order_id(order_id):
    data = db.session.query(Product).filter_by(id_order=order_id).all()
    return jsonify([
        {
            "id": p.id,
            "name": p.name,
            "description": p.description,
            "price": p.price,
            "stock": p.stock,
        }
        for p in data
    ])
@app.get('/api/v1/orders/<int:order_id>')
def get_order_id(order_id):
    order = db.session.get(Order, order_id)
    if order is None:
        return jsonify({"error": "Заказ не найден"}), 404
    return jsonify({
        "id": order.id, "price": order.price,
        "status": order.status, "customer_id": order.customer_id,
    }), 200

@app.get('/api/v1/orders_customer/<int:customer_id>')
def get_customer_id(customer_id):
    data = db.session.query(Order).filter_by(customer_id=customer_id).all()
    return jsonify([
        {
            "id": p.id,
            "price": p.price,
            "status": p.status,
            "customer_id": p.customer_id,
        }
        for p in data
    ]), 200


@app.delete('/api/v1/delete_orders/<int:order_id>')
def delete_order(order_id):
    order = db.session.get(Order, order_id)
    if order is None:
        return jsonify({"error": "Заказ не найден"}), 404

    db.session.query(Product).filter_by(id_order=order_id).delete()
    db.session.delete(order)
    db.session.commit()
    return jsonify({"mes": "ok"}), 200

@app.put('/api/v1/orders/<int:order_id>')
def put_order(order_id):
    data = request.get_json(silent=True) or {}
    order = db.session.get(Order, order_id)
    if order is None:
        return jsonify({"error": "Заказ не найден"}), 404

    if "status" in data:
        if data["status"] not in ALLOWED_STATUSES:
            return jsonify({
                "error": f"Недопустимый статус: {data['status']}. "
                         f"Разрешены: {', '.join(ALLOWED_STATUSES)}"
            }), 400
        order.status = data["status"]

    if "customer_id" in data:
        order.customer_id = data["customer_id"]

    db.session.commit()
    return jsonify({
        "id": order.id,
        "price": order.price,
        "status": order.status,
        "customer_id": order.customer_id,
    }), 200
@app.post('/api/v1/orders/<int:order_id>/accept')
def accept_order(order_id):
    order = db.session.get(Order, order_id)
    if order is None:
        return jsonify({"error": "Заказ не найден"}), 404

    if order.status == "rejected":
        return jsonify({"error": "Отклонённый заказ нельзя принять"}), 409

    order.status = "confirmed"
    db.session.commit()

    payload = {
        "event_type": "order_accepted",
        "order_id": order.id,
        "customer_id": order.customer_id,
        "created_at": datetime.datetime.now().isoformat(),
    }
    try:
        requests.post(
            'http://127.0.0.1:5002/internal/v1/notifications/notifications_created',
            json=payload,
            timeout=5,
        )
    except requests.RequestException as e:
        return jsonify({
            "id": order.id,
            "price": order.price,
            "status": order.status,
            "customer_id": order.customer_id,
            "warning": f"Событие не отправлено: {e}",
        }), 200

    return jsonify({
        "id": order.id,
        "price": order.price,
        "status": order.status,
        "customer_id": order.customer_id,
    }), 200


@app.post('/api/v1/orders/<int:order_id>/reject')
def reject_order(order_id):
    order = db.session.get(Order, order_id)
    if order is None:
        return jsonify({"error": "Заказ не найден"}), 404

    order.status = "rejected"
    db.session.commit()

    payload = {
        "event_type": "order_rejected",
        "order_id": order.id,
        "customer_id": order.customer_id,
        "created_at": datetime.datetime.now().isoformat(),
    }
    try:
        requests.post(
            'http://127.0.0.1:5002/internal/v1/notifications/notifications_created',
            json=payload,
            timeout=5,
        )
    except requests.RequestException as e:
        return jsonify({
            "id": order.id,
            "price": order.price,
            "status": order.status,
            "customer_id": order.customer_id,
            "warning": f"Событие не отправлено: {e}",
        }), 200

    return jsonify({
        "id": order.id,
        "price": order.price,
        "status": order.status,
        "customer_id": order.customer_id,
    }), 200

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True, port=5000)

