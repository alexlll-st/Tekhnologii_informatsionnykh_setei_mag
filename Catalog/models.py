from extension import db
class Product(db.Model):         
    id    = db.Column(db.Integer, primary_key=True)
    name  = db.Column(db.String(120), nullable=False)
    description = db.Column(db.String(120), nullable=False, index=True)
    price   = db.Column(db.Integer, default=0)
    stock = db.Column(db.Integer)
