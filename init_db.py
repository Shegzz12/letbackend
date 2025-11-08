from app import create_app
from extensions import db
from models import User, Product, Address

def init_database():
    app = create_app()
    with app.app_context():
        # Create all tables
        db.create_all()
        
        # Create admin user if it doesn't exist
        admin = User.query.filter_by(email='admin@example.com').first()
        if not admin:
            admin = User(email='admin@example.com', is_admin=True)
            admin.set_password('admin123')
            db.session.add(admin)
        
        # Create sample products if none exist
        if Product.query.count() == 0:
            products = [
                Product(
                    name="Sample T-Shirt",
                    slug="sample-tshirt",
                    description="A comfortable cotton t-shirt",
                    price=2500,  # 25.00 NGN in kobo
                    stock=100,
                    image_url="https://via.placeholder.com/300x300"
                ),
                Product(
                    name="Sample Jeans",
                    slug="sample-jeans",
                    description="Classic blue jeans",
                    price=5000,  # 50.00 NGN in kobo
                    stock=50,
                    image_url="https://via.placeholder.com/300x300"
                )
            ]
            for product in products:
                db.session.add(product)
        
        db.session.commit()
        print("Database initialized successfully!")

if __name__ == "__main__":
    init_database()
