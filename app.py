from flask import Flask, make_response, request
from flask_cors import CORS
from config import Config
from extensions import db, migrate, bcrypt, jwt, api
from admin import init_admin

# Namespaces
from routes.auth import api as auth_ns
from routes.products import api as products_ns
from routes.wishlist import api as wishlist_ns
from routes.cart import api as cart_ns
from routes.orders import api as orders_ns
from routes.addresses import api as addresses_ns
from models import User, Product
import os


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    # ✅ Ensure database URI is always available (Render-compatible)
    app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv(
        "DATABASE_URL",  # Render sets this automatically
        "sqlite:///default.db"  # Local fallback (prevents crash)
    )

    # ========================= CORS CONFIGURATION =========================
    CORS(
        app,
        resources={r"/*": {"origins": "*"}},
        supports_credentials=True,
        allow_headers=["Content-Type", "Authorization"],
        methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"]
    )

    @app.before_request
    def handle_preflight():
        if request.method == "OPTIONS":
            response = make_response()
            response.headers.add("Access-Control-Allow-Origin", request.headers.get("Origin", "*"))
            response.headers.add("Access-Control-Allow-Headers", "Content-Type, Authorization")
            response.headers.add("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, OPTIONS")
            response.headers.add("Access-Control-Allow-Credentials", "true")
            return response, 200

    # ========================= INITIALIZE EXTENSIONS =========================
    db.init_app(app)
    migrate.init_app(app, db)
    bcrypt.init_app(app)
    jwt.init_app(app)
    api.init_app(app)

    # ========================= JWT HANDLERS =========================
    @jwt.invalid_token_loader
    def invalid_token_callback(error_string):
        return {"message": "Invalid token. Please login again."}, 401

    @jwt.expired_token_loader
    def expired_token_callback(jwt_header, jwt_payload):
        return {"message": "Token has expired. Please login again."}, 401

    @jwt.unauthorized_loader
    def unauthorized_callback(error_string):
        return {"message": "Authorization token required."}, 401

    @jwt.additional_claims_loader
    def add_claims_to_jwt(identity):
        return {"sub": str(identity)}

    @jwt.user_identity_loader
    def user_identity_lookup(user):
        return str(user)

    @jwt.user_lookup_loader
    def user_lookup_callback(_jwt_header, jwt_data):
        identity = jwt_data["sub"]
        return User.query.filter_by(id=int(identity)).one_or_none()

    # ========================= NAMESPACES =========================
    api.add_namespace(auth_ns, path="/api/auth")
    api.add_namespace(products_ns, path="/api/products")
    api.add_namespace(wishlist_ns, path="/api/products/wishlist")
    api.add_namespace(cart_ns, path="/api/cart")
    api.add_namespace(orders_ns, path="/api/orders")
    api.add_namespace(addresses_ns, path="/api/addresses")

    # ========================= ADMIN PANEL =========================
    init_admin(app)

    # ========================= DATABASE + SAMPLE DATA =========================
    with app.app_context():
        try:
            db.create_all()
            print("✅ Database tables created successfully!")

            if User.query.count() == 0:
                create_sample_data()
        except Exception as e:
            print(f"⚠️ Database initialization error: {e}")

    @app.route("/health")
    def health():
        return {"status": "ok"}

    return app


# ========================= SAMPLE DATA CREATOR =========================
def create_sample_data():
    """Create sample data for testing"""
    from extensions import bcrypt

    try:
        existing_admin = User.query.filter_by(email="admin@letshopify.com").first()
        if not existing_admin:
            admin_user = User(
                email="admin@letshopify.com",
                password_hash=bcrypt.generate_password_hash("admin123").decode('utf-8'),
                is_admin=True
            )
            db.session.add(admin_user)

        if Product.query.count() == 0:
            products = [
                Product(
                    name="Shoes",
                    slug="shoes",
                    description="Comfortable running shoes",
                    price=8999,
                    stock=25,
                    image_url="https://via.placeholder.com/300x300?text=Shoes"
                ),
                Product(
                    name="Laptop",
                    slug="laptop",
                    description="High-performance laptop",
                    price=149999,
                    stock=10,
                    image_url="https://via.placeholder.com/300x300?text=Laptop"
                ),
                Product(
                    name="Jordan Shoes",
                    slug="jordan-shoes",
                    description="Premium basketball shoes",
                    price=19999,
                    stock=15,
                    image_url="https://via.placeholder.com/300x300?text=Jordan"
                ),
                Product(
                    name="Puma",
                    slug="puma",
                    description="Athletic sportswear",
                    price=7999,
                    stock=30,
                    image_url="https://via.placeholder.com/300x300?text=Puma"
                ),
            ]
            db.session.add_all(products)

        db.session.commit()
        print("✅ Sample data created successfully!")

    except Exception as e:
        db.session.rollback()
        print(f"⚠️ Error creating sample data: {e}")


# ========================= MAIN ENTRY =========================
app = create_app()
from models import *  # noqa: F401

if __name__ == "__main__":
    app.run(debug=True)
