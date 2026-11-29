# This is a sample Python script.
from flask import Flask, request, jsonify
from extension import db
from models import Product
from flask_swagger_ui import get_swaggerui_blueprint

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///app.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False  
app.config['SQLALCHEMY_ECHO'] = True
SWAGGER_URL = '/docs'
API_URL = '/static/swagger.yaml'

swaggerui_blueprint = get_swaggerui_blueprint(
    SWAGGER_URL,
    API_URL,
    config={'app_name': "Мой Flask API"} # Название, которое будет отображаться
)
app.register_blueprint(swaggerui_blueprint, url_prefix=SWAGGER_URL)
db.init_app(app)

@app.route('/')
def hello():
    return 'Hello, World!'
@app.get('/health')
def health():
    return jsonify({"mes":"ok"})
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
@app.post('/api/v1/products')
def post_products():
    data = request.get_json()
    if ("name" not in data or 'description' not in data or "price" not in data
    or "stock" not in data):
        return jsonify({'error':'Нет обязательного поля'}),400
    new_product = Product(
        name=data['name'],
        description = data['description'],
        price=data['price'],
        stock = data['stock']
    )
    db.session.add(new_product)
    db.session.commit()
    return jsonify(data), 201
@app.get('/api/v1/products/<int:product_id>')
def get_products_id(product_id):
    id = product_id
    p = db.session.get(Product, id)
    if p == None:
        return jsonify({"error": "Продукт не найден"})
    return jsonify({"id":p.id,"name":p.name,"description":p.description
                    , "price":p.price, "stock":p.stock})
@app.post("/api/v1/sale")
def sale():
    data = request.get_json()
    if "id" not in data and "stock" not in data:
        return jsonify({'error': 'Нет обязательного поля'}), 400
    p = db.session.get(Product, data["id"])
    if p == None:
        return jsonify({"mes": "Продукт не найден"})
    if p.stock < data["stock"]:
        return jsonify({"mes": "Продукта недостаточно на складе"})
    p.stock = p.stock-data["stock"]
    db.session.commit()
    return jsonify({"mes":"Продажа товара учтена"}),200

@app.post("/api/v1/check")
def check():
    data = request.get_json()
    if "id" not in data and "stock" not in data:
        return jsonify({'error': 'Нет обязательного поля'}), 400
    p = db.session.get(Product, data["id"])
    if p == None:
        return jsonify({"mes": "Продукт не найден"})
    if p.stock < data["stock"]:
        return jsonify({"mes": "Продукта недостаточно на складе"})
    return jsonify({"mes":"ок"}),200

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True, port=5001)
