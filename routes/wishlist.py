from flask_restx import Namespace, Resource
from flask_jwt_extended import jwt_required, get_jwt_identity
from extensions import db
from models import WishlistItem, Product
from schemas import WishlistItemSchema

# Mounted at /api/products/wishlist
api = Namespace("products_wishlist", description="Wishlist under /api/products")

def _get_product(pid_or_slug: str):
    if pid_or_slug.isdigit():
        p = Product.query.get(int(pid_or_slug))
    else:
        p = Product.query.filter_by(slug=pid_or_slug).first()
    return p

# GET /api/products/wishlist
@api.route("")
class Wishlist(Resource):
    @jwt_required()
    def get(self):
        uid = int(get_jwt_identity())  # Convert JWT identity from string to int
        items = WishlistItem.query.filter_by(user_id=uid).all()
        return WishlistItemSchema(many=True).dump(items)

# POST /api/products/wishlist/add/<pid>
@api.route("/add/<string:pid>")
class WishlistAdd(Resource):
    @jwt_required()
    def post(self, pid):
        uid = int(get_jwt_identity())  # Convert JWT identity from string to int
        p = _get_product(pid)
        if not p:
            return {"message": "Product not found"}, 404
        exists = WishlistItem.query.filter_by(user_id=uid, product_id=p.id).first()
        if exists:
            return {"message": "Already in wishlist"}, 200
        w = WishlistItem(user_id=uid, product_id=p.id)
        db.session.add(w)
        db.session.commit()
        return WishlistItemSchema().dump(w), 201

# DELETE /api/products/wishlist/remove/<pid>
@api.route("/remove/<string:pid>")
class WishlistRemove(Resource):
    @jwt_required()
    def delete(self, pid):
        uid = int(get_jwt_identity())  # Convert JWT identity from string to int
        p = _get_product(pid)
        if not p:
            return {"message": "Product not found"}, 404
        item = WishlistItem.query.filter_by(user_id=uid, product_id=p.id).first()
        if not item:
            return {"message": "Not found in wishlist"}, 404
        db.session.delete(item)
        db.session.commit()
        return {"message": "removed"}
