from extension import db
class Event(db.Model):         
    id    = db.Column(db.Integer, primary_key=True)
    event_type = db.Column(db.String(120), nullable=False)
    order_id  = db.Column(db.Integer)
    customer_id = db.Column(db.Integer)
    created_at = db.Column(db.Date)