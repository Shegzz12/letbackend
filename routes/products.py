# routes/products.py
from flask import request
from flask_restx import Namespace, Resource, fields
from flask_jwt_extended import jwt_required, get_jwt_identity
from extensions import db
from models import Product, User
from schemas import ProductSchema
from sqlalchemy import or_, func

api = Namespace("products", description="Products")

product_model = api.model("ProductIn", {
    "name": fields.String(required=True),
    "slug": fields.String(required=True),
    "description": fields.String,
    "price": fields.Integer(required=True, description="Minor units e.g., kobo"),
    "currency": fields.String(default="NGN"),
    "image_urls": fields.List(fields.String, required=True),
    "stock": fields.Integer(default=0),
    "discount": fields.Integer(default=0),
    "video_urls": fields.List(fields.String, default=[]),
})


def admin_required():
    uid = get_jwt_identity()
    user = User.query.get(uid)
    return user and user.is_admin


def get_product_by_any(pid_or_slug: str):
    """
    Robust lookup helper:
      - if pid_or_slug is all digits -> try numeric primary key
      - try exact slug match
      - try case-insensitive slug match
      - try id as string (legacy or string PKs)
    Returns Product or None
    """
    p = None
    if pid_or_slug is None:
        return None

    pid_str = str(pid_or_slug).strip()

    # 1) numeric id
    try:
        if pid_str.isdigit():
            p = Product.query.get(int(pid_str))
            if p:
                return p
    except Exception:
        # ignore and continue
        p = None

    # 2) exact slug match
    try:
        p = Product.query.filter_by(slug=pid_str).first()
        if p:
            return p
    except Exception:
        p = None

    # 3) case-insensitive slug match
    try:
        p = Product.query.filter(func.lower(Product.slug) == pid_str.lower()).first()
        if p:
            return p
    except Exception:
        p = None

    # 4) try id as string (in case legacy stored as string)
    try:
        p = Product.query.filter_by(id=pid_str).first()
        if p:
            return p
    except Exception:
        p = None

    # not found
    return None


# ----------------------------------------------------------------------
@api.route("")
class ProductList(Resource):
    def get(self):
        items = Product.query.order_by(Product.created_at.desc()).all()

        # 💡 Print the products being sent to the frontend
        print("\nBackend is sending back these products:")
        for item in items:
            print(f"  - Product: {item.name}, Image URL: {item.image_url}")
        print("---------------------------------------------------\n")

        return ProductSchema(many=True).dump(items)

    @jwt_required()
    @api.expect(product_model, validate=True)
    def post(self):
        if not admin_required():
            return {"message": "Admin only"}, 403

        data = request.json

        # 💡 Print the raw JSON data the backend receives
        print("\nBackend received this JSON payload:")
        print(data)

        if Product.query.filter_by(slug=data["slug"]).first():
            return {"message": "Slug already exists"}, 400

        try:
            image_urls_list = data.get("image_urls", [])
            image_url = image_urls_list[0] if image_urls_list else ""

            # 💡 Print the URL that will be saved to the database
            print(f"Extracting first URL: {image_url}")
            print("---------------------------------------------------\n")

            p = Product(
                name=data.get("name"),
                slug=data.get("slug"),
                description=data.get("description", ""),
                price=data.get("price"),
                currency=data.get("currency", "NGN"),
                image_url=image_url,
                stock=data.get("stock", 0),
                discount=data.get("discount", 0),
                video_urls=data.get("video_urls", [])
            )
            db.session.add(p)
            db.session.commit()
            return ProductSchema().dump(p), 201
        except Exception as e:
            db.session.rollback()
            print("❌ Error creating product:", str(e))
            return {"message": "Internal Server Error", "error": str(e)}, 500
# ----------------------------------------------------------------------


# EXACT PATH: /api/products/<id_or_slug>
@api.route("/<string:pid>")
class ProductDetail(Resource):
    def get(self, pid):
        p = get_product_by_any(pid)
        if not p:
            return {"message": "Product not found"}, 404
        return ProductSchema().dump(p)

    @jwt_required()
    @api.expect(product_model, validate=True)
    def put(self, pid):
        if not admin_required():
            return {"message": "Admin only"}, 403

        p = get_product_by_any(pid)
        if not p:
            return {"message": "Product not found"}, 404

        data = request.json
        if "image_urls" in data:
            image_urls_list = data.get("image_urls", [])
            image_url = image_urls_list[0] if image_urls_list else ""
            data['image_url'] = image_url
            del data['image_urls']

        try:
            for k, v in data.items():
                if hasattr(p, k):
                    setattr(p, k, v)

            db.session.commit()
            return ProductSchema().dump(p)
        except Exception as e:
            db.session.rollback()
            print("❌ Error updating product:", str(e))
            return {"message": "Internal Server Error", "error": str(e)}, 500

    @jwt_required()
    def delete(self, pid):
        """
        Delete single product by id or slug (robust).
        """
        if not admin_required():
            return {"message": "Admin only"}, 403

        try:
            p = get_product_by_any(pid)
            if not p:
                return {"message": "Product not found"}, 404

            # attempt deletion
            db.session.delete(p)
            db.session.commit()
            print(f"✅ Deleted product: {p.name} (pid={pid})")
            return {"message": "deleted", "id": str(getattr(p, 'id', pid))}, 200

        except Exception as e:
            db.session.rollback()
            print(f"❌ Error deleting product {pid}: {e}")
            return {"message": "Internal Server Error", "error": str(e)}, 500


# NEW: bulk delete endpoint
# EXACT PATH: /api/products/bulk-delete
@api.route("/bulk-delete")
class ProductBulkDelete(Resource):
    @jwt_required()
    def post(self):
        """
        Expect JSON: { "items": ["sam", "correct", "new"] }
        or raw list: ["sam","correct"]
        Only admin can call.
        Returns summary of deletions and failures.
        """
        if not admin_required():
            return {"message": "Admin only"}, 403

        data = request.json
        # Support both { "items": [...] } and raw list bodies
        items = []
        if isinstance(data, dict) and "items" in data:
            items = data.get("items", [])
        elif isinstance(data, list):
            items = data
        else:
            return {"message": "Invalid payload. Provide items list."}, 400

        results = {"deleted": [], "not_found": [], "errors": []}

        for pid in items:
            try:
                p = get_product_by_any(str(pid))
                if not p:
                    results["not_found"].append(str(pid))
                    continue

                db.session.delete(p)
                db.session.commit()
                results["deleted"].append({"id": getattr(p, 'id', None), "name": p.name})
                print(f"✅ Bulk deleted product: {p.name} (pid={pid})")

            except Exception as e:
                db.session.rollback()
                print(f"❌ Error deleting product {pid}: {e}")
                results["errors"].append({"pid": pid, "error": str(e)})

        return results, 200


# EXACT PATH: /api/products/tags
@api.route("/tags")
class ProductTags(Resource):
    def get(self):
        items = Product.query.with_entities(Product.description).all()
        tags = set()
        import re
        for (desc,) in items:
            if not desc:
                continue
            found = re.findall(r"#(\w+)", desc)
            tags.update([t.lower() for t in found])
        return sorted(tags)
