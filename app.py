from flask import Flask, jsonify, request
from flask_sqlalchemy import SQLAlchemy
from flask_marshmallow import Marshmallow
from sqlalchemy.orm import DeclarativeBase, relationship, Mapped, mapped_column
from sqlalchemy import ForeignKey, Table, Column, String, Integer, select, DateTime
from marshmallow import ValidationError
from typing import List, Optional
from datetime import datetime

#-----INITIALIZE FLASK APP-----
app = Flask(__name__)

#-----mySQL DATABASE CONFIGURATION-----
app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+mysqlconnector://root:Iforgot2%23@localhost/ecommerce_api'

#-----BASE MODEL-----
class Base(DeclarativeBase):
    pass

#-----INITIALIZE SQLALCHEMY AND MARSHMALLOW-----
db = SQLAlchemy(model_class=Base)
db.init_app(app)
ma = Marshmallow(app)

#-----ORDER AND PRODUCT ASSOCIATION TABLE-----
order_product = Table(
    'order_product',
    Base.metadata,
    Column('order_id', ForeignKey('orders.id'), primary_key=True),
    Column('product_id', ForeignKey('products.id'), primary_key=True)
)

#-----MODELS-----
class User(Base):
    __tablename__ = 'users'
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(50), nullable=False)
    address: Mapped[str] = mapped_column(String(200), nullable=False)
    email: Mapped[str] = mapped_column(String(100), unique=True)

    orders: Mapped[List["Order"]] = relationship("Order", back_populates='users')

class Order(Base):
    __tablename__ = 'orders'
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    order_date: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id'))

    users: Mapped["User"] = relationship("User", back_populates='orders')
    products: Mapped[List["Product"]] = relationship("Product", secondary=order_product, back_populates="orders")

class Product(Base):
    __tablename__ = 'products'
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    product_name: Mapped[str] = mapped_column(String(200))
    price: Mapped[float] = mapped_column(nullable=False)

    orders: Mapped[List["Order"]] = relationship("Order", secondary=order_product, back_populates="products")


#-----SCHEMAS-----
class UserSchema(ma.SQLAlchemyAutoSchema):
    class Meta:
        model = User
        
class OrderSchema(ma.SQLAlchemyAutoSchema):
    class Meta:
        model = Order
        include_fk = True
        load_instance = True

class ProductSchema(ma.SQLAlchemyAutoSchema):
    class Meta:
        model = Product
    products = ma.Nested('ProductSchema', many=True)


#-----INITIALIZE SCHEMAS-----
user_schema = UserSchema()
users_schema = UserSchema(many=True)
order_schema = OrderSchema()
orders_schema = OrderSchema(many=True)
product_schema = ProductSchema()
products_schema = ProductSchema(many=True)


# ========== USER ENDPOINTS ==========


#-----CREATE USERS-----
@app.route('/users', methods=['POST'])
def create_user():
    try:
        user_data = user_schema.load(request.json)
    except ValidationError as e:
        return jsonify(e.messages), 400
    
    new_user = User(name=user_data['name'], address=user_data['address'], email=user_data['email'])
    db.session.add(new_user)
    db.session.commit()

    return user_schema.jsonify(new_user), 201


#-----RETRIEVE ALL USERS-----
@app.route('/users', methods=['GET'])
def get_users():
    query = select(User)
    users = db.session.execute(query).scalars().all()

    return users_schema.jsonify(users), 200

#-----RETRIEVE SINGLE USER BY ID-----
@app.route('/users/<int:id>', methods=['GET'])
def get_user(id):
    user = db.session.get(User, id)
    return user_schema.jsonify(user), 200


#-----UPDATE USER-----
@app.route('/users/<int:id>', methods=['PUT'])
def update_user(id):
    user = db.session.get(User, id)
    if not user:
        return jsonify({'message': 'Invalid user id'}), 400
    try:
        user_data = user_schema.load(request.json)
    except ValidationError as e:
        return jsonify(e.messages), 400

    user.name = user_data['name']
    user.address = user_data['address']
    user.email = user_data['email']

    db.session.commit()
    return user_schema.jsonify(user), 200


#-----DELETE A USER-----
@app.route('/users/<int:id>', methods=['DELETE'])
def delete_user(id):
    user = db.session.get(User, id)

    if not user:
        return jsonify({'message': 'Invalid user id'}), 400
    
    db.session.delete(user)
    db.session.commit()
    return jsonify({'message': f'successfully deleted user {id}'}), 200


# ========== PRODUCT ENDPOINTS ==========

#-----CREATE PRODUCT-----
@app.route('/products', methods=['POST'])
def create_product():
    try:
        product_data = product_schema.load(request.json)
    except ValidationError as e:
        return jsonify(e.messages), 400

    new_product = Product(product_name=product_data['product_name'], price=product_data['price'])
    db.session.add(new_product)
    db.session.commit()

    return product_schema.jsonify(new_product), 201


#-----RETRIEVE ALL PRODUCTS-----
@app.route('/products', methods=['GET'])
def get_products():
    query = select(Product)
    products = db.session.execute(query).scalars().all()

    return products_schema.jsonify(products), 200


#-----RETRIEVE PRODUCT BY ID-----
@app.route('/products/<int:id>', methods=['GET'])
def get_product(id):
    product = db.session.get(Product, id)
    return product_schema.jsonify(product), 200


#-----UPDATE A PRODUCT-----
@app.route('/products/<int:id>', methods=['PUT'])
def update_product(id):
    product = db.session.get(Product, id)

    if not product:
        return jsonify({'message': 'Invalid product id'}), 400
    
    try:
        product_data = product_schema.load(request.json)
    except ValidationError as e:
        return jsonify(e.messages), 400
    
    product.product_name = product_data['product_name']
    product.price = product_data['price']

    db.session.commit()
    return product_schema.jsonify(product), 200


#-----DELETE A PRODUCT-----
@app.route('/products/<int:id>', methods=['DELETE'])
def delete_product(id):
    product = db.session.get(Product, id)

    if not product:
        return jsonify({'message': 'Invalid product id'}), 400
    
    db.session.delete(product)
    db.session.commit()
    return jsonify({'message': f'successfully deleted product {id}'}), 200



# ========== ORDER ENDPOINTS ==========

#-----CREATE A NEW ORDER-----
@app.route('/orders', methods=['POST'])
def create_order():
    data = request.get_json()

    user = db.session.get(User, data.get('user_id'))
    if not user:
        return jsonify({'message': 'Invalid user id'}), 400
    
    product_ids = data.get('product_ids', [])
    products = db.session.query(Product).filter(Product.id.in_(product_ids)).all()
    if not products:
        return jsonify({'message': 'Invalid product ids'}), 400

    new_order = Order(user_id=user.id, products=products)
    db.session.add(new_order)
    db.session.commit()

    return order_schema.jsonify(new_order), 201

#-----RETRIEVE ALL ORDERS FOR A USER-----
@app.route('/orders/user/<int:user_id>', methods=['GET'])
def get_orders(user_id):
    query = select(Order)
    orders = db.session.execute(query).scalars().all()
    return orders_schema.jsonify(orders), 200

#-----RETRIEVE ALL PRODUCTS FOR AN ORDER-----
@app.route('/orders/<int:order_id>/products', methods=['GET'])
def get_order_products(order_id):
    order = db.session.get(Order, order_id)
    return products_schema.jsonify(order.products), 200

#-----ADD A PRODUCT TO AN ORDER-----
@app.route('/orders/<int:order_id>/add_product/<int:product_id>', methods=['PUT'])
def add_product_to_order(order_id, product_id):
    order = db.session.get(Order, order_id)
    product = db.session.get(Product, product_id)

    if not order or not product:
        return jsonify({'message': 'Invalid order id or product id'}), 400

    if product in order.products:
        return jsonify({'message': 'Product already in order'}), 400

    order.products.append(product)
    db.session.commit()
    return order_schema.jsonify(order), 200

#-----DELETE A PRODUCT FROM ORDER-----
@app.route('/orders/<int:order_id>/remove_product/<int:product_id>', methods=['DELETE'])
def remove_product_from_order(order_id, product_id):
    order = db.session.get(Order, order_id)
    product = db.session.get(Product, product_id)

    if not order or not product:
        return jsonify({'message': 'Invalid order id or product id'}), 400

    if product not in order.products:
        return jsonify({'message': 'Product not in order'}), 400

    order.products.remove(product)
    db.session.commit()
    return order_schema.jsonify(order), 200




if __name__ == '__main__':
    with app.app_context():
        db.create_all()

    app.run(debug=True)