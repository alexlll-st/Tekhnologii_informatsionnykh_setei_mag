from extension import db
class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    price = db.Column(db.Integer, nullable=False)
    status = db.Column(db.String(120), nullable=False)
    customer_id = db.Column(db.String(120), nullable=False)
class Product(db.Model):         
    id    = db.Column(db.Integer, primary_key=True)
    id_order = db.Column(db.Integer)
    name  = db.Column(db.String(120), nullable=False)
    description = db.Column(db.String(120), nullable=False, index=True)
    price   = db.Column(db.Integer, default=0)
    stock = db.Column(db.Integer)
