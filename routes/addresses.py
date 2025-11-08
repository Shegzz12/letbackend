from flask import request
from flask_restx import Namespace, Resource, fields
from flask_jwt_extended import jwt_required, get_jwt_identity
from extensions import db
from models import Address
from schemas import AddressSchema

api = Namespace("addresses", description="Shipping Addresses")

address_model = api.model("Address", {
    "label": fields.String(required=True),
    "full_address": fields.String(required=True),
    "city": fields.String(required=True),
    "state": fields.String(required=True),
    "zip_code": fields.String(required=True),
    "country": fields.String(default="Nigeria"),
    "is_default": fields.Boolean(default=False),
    "address_type": fields.String(default="home"),
})

@api.route("")
class AddressList(Resource):
    @jwt_required()
    def get(self):
        uid = int(get_jwt_identity())  # Convert JWT identity from string to int
        addresses = Address.query.filter_by(user_id=uid).order_by(Address.is_default.desc(), Address.created_at.desc()).all()
        return AddressSchema(many=True).dump(addresses)

    @jwt_required()
    @api.expect(address_model, validate=True)
    def post(self):
        uid = int(get_jwt_identity())  # Convert JWT identity from string to int
        data = request.json
        
        # If this is set as default, unset other defaults
        if data.get('is_default', False):
            Address.query.filter_by(user_id=uid, is_default=True).update({'is_default': False})
        
        address = Address(user_id=uid, **data)
        db.session.add(address)
        db.session.commit()
        return AddressSchema().dump(address), 201

@api.route("/<int:address_id>")
class AddressDetail(Resource):
    @jwt_required()
    def get(self, address_id):
        uid = int(get_jwt_identity())  # Convert JWT identity from string to int
        address = Address.query.filter_by(id=address_id, user_id=uid).first_or_404()
        return AddressSchema().dump(address)

    @jwt_required()
    @api.expect(address_model, validate=True)
    def put(self, address_id):
        uid = int(get_jwt_identity())  # Convert JWT identity from string to int
        address = Address.query.filter_by(id=address_id, user_id=uid).first_or_404()
        data = request.json
        
        # If this is set as default, unset other defaults
        if data.get('is_default', False):
            Address.query.filter_by(user_id=uid, is_default=True).update({'is_default': False})
        
        for key, value in data.items():
            setattr(address, key, value)
        
        db.session.commit()
        return AddressSchema().dump(address)

    @jwt_required()
    def delete(self, address_id):
        uid = int(get_jwt_identity())  # Convert JWT identity from string to int
        address = Address.query.filter_by(id=address_id, user_id=uid).first_or_404()
        db.session.delete(address)
        db.session.commit()
        return {"message": "Address deleted successfully"}

@api.route("/<int:address_id>/set-default")
class SetDefaultAddress(Resource):
    @jwt_required()
    def put(self, address_id):
        uid = int(get_jwt_identity())  # Convert JWT identity from string to int
        
        # Unset all defaults for this user
        Address.query.filter_by(user_id=uid, is_default=True).update({'is_default': False})
        
        # Set the specified address as default
        address = Address.query.filter_by(id=address_id, user_id=uid).first_or_404()
        address.is_default = True
        db.session.commit()
        
        return AddressSchema().dump(address)
