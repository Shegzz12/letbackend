from flask import request
from flask_restx import Namespace, Resource, fields
from flask_jwt_extended import jwt_required, get_jwt_identity
from extensions import db
from models import CartItem, Order, OrderItem, Product, User, Address
from schemas import OrderSchema
import os

api = Namespace("orders", description="Orders & Checkout")

place_order_model = api.model("PlaceOrder", {
    "shipping_address_id": fields.Integer(required=True, description="ID of the shipping address")
})

def _admin_required(uid):
    u = User.query.get(int(uid))  # Convert uid to int for database query
    return u and u.is_admin

# POST /api/orders/place
@api.route("/place")
class PlaceOrder(Resource):
    @jwt_required()
    @api.expect(place_order_model, validate=True)
    def post(self):
        uid = int(get_jwt_identity())  # Convert JWT identity from string to int
        data = request.json
        shipping_address_id = data.get('shipping_address_id')
        
        # Verify shipping address belongs to user
        if shipping_address_id:
            shipping_address = Address.query.filter_by(id=shipping_address_id, user_id=uid).first()
            if not shipping_address:
                return {"message": "Invalid shipping address"}, 400
        
        cart = CartItem.query.filter_by(user_id=uid).all()
        if not cart:
            return {"message": "Cart is empty"}, 400

        total = 0
        order = Order(user_id=uid, shipping_address_id=shipping_address_id, status="pending")
        db.session.add(order)
        db.session.flush()

        for ci in cart:
            p = Product.query.get(ci.product_id)
            qty = min(ci.quantity, p.stock if p.stock is not None else ci.quantity)
            line_total = p.price * qty
            total += line_total
            db.session.add(OrderItem(order_id=order.id, product_id=p.id, quantity=qty, unit_price=p.price))
            if p.stock is not None:
                p.stock = max(0, p.stock - qty)
            db.session.delete(ci)

        order.total_amount = total
        db.session.commit()

        stripe_key = os.getenv("STRIPE_SECRET_KEY", "")
        if stripe_key:
            import stripe
            stripe.api_key = stripe_key
            intent = stripe.PaymentIntent.create(
                amount=order.total_amount,
                currency=order.currency.lower(),
                metadata={"order_id": str(order.id)},
            )
            order.stripe_pi = intent["id"]
            db.session.commit()
            return {"order": OrderSchema().dump(order), "client_secret": intent["client_secret"]}, 201
        else:
            return {"order": OrderSchema().dump(order), "client_secret": None, "note": "Stripe not configured; mock mode."}, 201

# GET /api/orders/my-orders
@api.route("/my-orders")
class MyOrders(Resource):
    @jwt_required()
    def get(self):
        uid = int(get_jwt_identity())  # Convert JWT identity from string to int
        orders = Order.query.filter_by(user_id=uid).order_by(Order.created_at.desc()).all()
        return OrderSchema(many=True).dump(orders)

# GET /api/orders/admin/all
@api.route("/admin/all")
class AdminAllOrders(Resource):
    @jwt_required()
    def get(self):
        uid = int(get_jwt_identity())  # Convert JWT identity from string to int
        if not _admin_required(uid):
            return {"message": "Admin only"}, 403
        orders = Order.query.order_by(Order.created_at.desc()).all()
        return OrderSchema(many=True).dump(orders)

# PUT /api/orders/cancel/<order_id>
@api.route("/cancel/<int:oid>")
class CancelOrder(Resource):
    @jwt_required()
    def put(self, oid):
        uid = int(get_jwt_identity())  # Convert JWT identity from string to int
        order = Order.query.get_or_404(oid)
        if order.user_id != uid and not _admin_required(uid):
            return {"message": "Forbidden"}, 403
        if order.status == "paid":
            return {"message": "Cannot cancel a paid order"}, 400
        order.status = "cancelled"
        db.session.commit()
        return {"message": "cancelled"}
