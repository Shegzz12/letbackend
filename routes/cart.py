from flask import request
from flask_restx import Namespace, Resource, fields
from flask_jwt_extended import jwt_required, get_jwt_identity
from extensions import db
from models import CartItem, Product
from schemas import CartItemSchema

api = Namespace("cart", description="Cart")

add_model = api.model("CartAdd", {
    "product_id": fields.String(required=True, description="Product id or slug"),
    "quantity": fields.Integer(required=True, min=1),
})

upd_model = api.model("CartUpdate", {
    "product_id": fields.String(required=True),
    "quantity": fields.Integer(required=True, min=0),
})

def _get_product(pid_or_slug: str):
    if pid_or_slug.isdigit():
        return Product.query.get(int(pid_or_slug))
    return Product.query.filter_by(slug=pid_or_slug).first()

# GET /api/cart
@api.route("")
class Cart(Resource):
    @jwt_required()
    def get(self):
        uid = int(get_jwt_identity())  # Convert JWT identity from string to int
        items = CartItem.query.filter_by(user_id=uid).all()
        return CartItemSchema(many=True).dump(items)

# POST /api/cart/add
@api.route("/add")
class CartAdd(Resource):
    @jwt_required()
    @api.expect(add_model, validate=True)
    def post(self):
        uid = int(get_jwt_identity())  # Convert JWT identity from string to int
        data = request.json
        pid, qty = data["product_id"], data["quantity"]
        p = _get_product(pid)
        if not p:
            return {"message": "Product not found"}, 404
        if qty < 1:
            return {"message": "quantity must be >=1"}, 400
        item = CartItem.query.filter_by(user_id=uid, product_id=p.id).first()
        if item:
            item.quantity += qty
        else:
            item = CartItem(user_id=uid, product_id=p.id, quantity=qty)
            db.session.add(item)
        db.session.commit()
        return CartItemSchema().dump(item), 201

# DELETE /api/cart/remove
@api.route("/remove")
class CartRemove(Resource):
    @jwt_required()
    def delete(self):
        uid = int(get_jwt_identity())  # Convert JWT identity from string to int
        data = request.get_json(silent=True) or {}
        pid = data.get("product_id")
        if not pid:
            return {"message": "product_id required in JSON body"}, 400
        p = _get_product(pid)
        if not p:
            return {"message": "Product not found"}, 404
        item = CartItem.query.filter_by(user_id=uid, product_id=p.id).first()
        if not item:
            return {"message": "Not in cart"}, 404
        db.session.delete(item)
        db.session.commit()
        return {"message": "removed"}

# PUT /api/cart/update-quantity
@api.route("/update-quantity")
class CartUpdate(Resource):
    @jwt_required()
    @api.expect(upd_model, validate=True)
    def put(self):
        uid = int(get_jwt_identity())  # Convert JWT identity from string to int
        pid = request.json["product_id"]
        qty = request.json["quantity"]
        p = _get_product(pid)
        if not p:
            return {"message": "Product not found"}, 404
        item = CartItem.query.filter_by(user_id=uid, product_id=p.id).first()
        if not item:
            return {"message": "Not in cart"}, 404
        if qty < 1:
            db.session.delete(item)
        else:
            item.quantity = qty
        db.session.commit()
        return {"message": "updated"}

# DELETE /api/cart/clear
@api.route("/clear")
class CartClear(Resource):
    @jwt_required()
    def delete(self):
        uid = int(get_jwt_identity())  # Convert JWT identity from string to int
        CartItem.query.filter_by(user_id=uid).delete()
        db.session.commit()
        return {"message": "cleared"}
