# This is a sample Python script.
from flask import Flask, request, jsonify
from extension import db
from models import Event
from flask_swagger_ui import get_swaggerui_blueprint
import datetime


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
def hello():
    return jsonify({"mes": "ok"})
@app.get("/api/v1/notifications/<int:order_id>")
def notifications(order_id):
    events = Event.query.filter_by(order_id=order_id).all()
    return jsonify([{
        "id":event.id,
        "event_type":event.event_type,
        "order_id":event.order_id,
        "customer_id":event.customer_id,
        "created_at":event.created_at
    } for event in events])
@app.post("/internal/v1/notifications/order-created")
def created():
    data = request.get_json()
    if "event_type" not in data or "order_id" not in data or "customer_id" not in data or "created_at" not in data:
        return jsonify({'error': 'Нет обязательного поля'}), 400
    created_at = datetime.datetime.fromisoformat(data["created_at"])
    new_event = Event(
        event_type = data["event_type"],
        order_id = data["order_id"],
        customer_id = data["customer_id"],
        created_at = created_at
    )
    db.session.add(new_event)
    db.session.commit()
    return jsonify({"mes":"Событие добавлено"}),201


if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True, port=5002)
