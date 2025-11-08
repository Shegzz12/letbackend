from flask_admin import Admin
from flask_admin.contrib.sqla import ModelView
from extensions import db
from models import User, Product, WishlistItem, CartItem, Order, OrderItem, Address

def init_admin(app):
    admin = Admin(app, name="E-commerce Admin", template_mode="bootstrap4", url="/admin")
    admin.add_view(ModelView(User, db.session))
    admin.add_view(ModelView(Product, db.session))
    admin.add_view(ModelView(Address, db.session))  # Added Address
    admin.add_view(ModelView(WishlistItem, db.session))
    admin.add_view(ModelView(CartItem, db.session))
    admin.add_view(ModelView(Order, db.session))
    admin.add_view(ModelView(OrderItem, db.session))
    return admin
