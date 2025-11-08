from flask_restx import Namespace, Resource, fields
from flask import request
from extensions import db, bcrypt
from models import User
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity

api = Namespace("auth", description="Authentication routes")

# ==============================
# MODELS (for Swagger docs)
# ==============================
signup_model = api.model("Signup", {
    "email": fields.String(required=True, description="User email"),
    "password": fields.String(required=True, description="User password"),
})

signin_model = api.model("Signin", {
    "email": fields.String(required=True, description="User email"),
    "password": fields.String(required=True, description="User password"),
})

token_validation_model = api.model("TokenValidation", {
    "token": fields.String(required=True, description="JWT token to validate")
})

# ==============================
# SIGNUP
# ==============================
@api.route("/signup")
class SignupResource(Resource):
    @api.expect(signup_model)
    def post(self):
        data = request.get_json()

        email = data.get("email")
        password = data.get("password")

        if not email or not password:
            return {"message": "Email and password are required"}, 400

        if User.query.filter_by(email=email).first():
            return {"message": "User already exists"}, 400

        hashed_password = bcrypt.generate_password_hash(password).decode("utf-8")
        new_user = User(email=email, password_hash=hashed_password)
        db.session.add(new_user)
        db.session.commit()

        token = create_access_token(identity=new_user.id)
        return {
            "message": "User registered successfully",
            "token": token,
            "user": {
                "id": new_user.id,
                "email": new_user.email,
                "is_admin": new_user.is_admin
            }
        }, 201


# ==============================
# SIGNIN
# ==============================
@api.route("/signin")
class SigninResource(Resource):
    @api.expect(signin_model)
    def post(self):
        data = request.get_json()
        email = data.get("email")
        password = data.get("password")

        user = User.query.filter_by(email=email).first()

        if not user or not bcrypt.check_password_hash(user.password_hash, password):
            return {"message": "Invalid email or password"}, 401

        token = create_access_token(identity=user.id)
        return {
            "message": "Login successful",
            "token": token,
            "user": {
                "id": user.id,
                "email": user.email,
                "is_admin": user.is_admin
            }
        }, 200


# ==============================
# TOKEN VALIDATION
# ==============================
@api.route("/validate-token")
class ValidateToken(Resource):
    @jwt_required()
    def get(self):
        user_id = get_jwt_identity()
        user = User.query.get(user_id)

        if not user:
            return {"message": "Invalid or expired token"}, 401

        return {
            "id": user.id,
            "email": user.email,
            "is_admin": user.is_admin,
            "message": "Token is valid"
        }, 200


# ==============================
# ALIASES for backward compatibility
# These allow Flutter calls like /api/users/signup or /api/users/signin
# ==============================
@api.route("/users/signup")
class UserSignupAlias(Resource):
    @api.expect(signup_model)
    def post(self):
        return SignupResource().post()


@api.route("/users/signin")
class UserSigninAlias(Resource):
    @api.expect(signin_model)
    def post(self):
        return SigninResource().post()


# ==============================
# SIMPLE HEALTH TEST ROUTE
# ==============================
@api.route("/health")
class HealthCheck(Resource):
    def get(self):
        return {"status": "ok", "message": "Auth API running"}, 200
