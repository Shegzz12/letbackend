from marshmallow import Schema, fields

class UserSchema(Schema):
    id = fields.Int()
    email = fields.Email()
    is_admin = fields.Bool()
    created_at = fields.DateTime()

class ProductSchema(Schema):
    id = fields.Int()
    name = fields.Str()
    slug = fields.Str()
    description = fields.Str()
    price = fields.Int()
    currency = fields.Str()
    image_url = fields.Str()
    stock = fields.Int()

class WishlistItemSchema(Schema):
    id = fields.Int()
    product = fields.Nested(ProductSchema)
    created_at = fields.DateTime()

class CartItemSchema(Schema):
    id = fields.Int()
    quantity = fields.Int()
    product = fields.Nested(ProductSchema)

class OrderItemSchema(Schema):
    id = fields.Int()
    quantity = fields.Int()
    unit_price = fields.Int()
    product = fields.Nested(ProductSchema)

class AddressSchema(Schema):
    id = fields.Int()
    label = fields.Str()
    full_address = fields.Str()
    city = fields.Str()
    state = fields.Str()
    zip_code = fields.Str()
    country = fields.Str()
    is_default = fields.Bool()
    address_type = fields.Str()
    created_at = fields.DateTime()

class OrderSchema(Schema):
    id = fields.Int()
    status = fields.Str()
    total_amount = fields.Int()
    currency = fields.Str()
    shipping_address = fields.Nested(AddressSchema)
    items = fields.List(fields.Nested(OrderItemSchema))
    created_at = fields.DateTime()
