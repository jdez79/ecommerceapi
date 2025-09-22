# Flask - gives us all the tools we need to run a flask app by creating an instance of this class
# jsonify - converst data to JSON
# request - allows us to interact with HTTP method requests as objects
from flask import Flask, jsonify, request

# SQLAlchemy = ORM to connect and relate python classes to SQL tables
from flask_sqlalchemy import SQLAlchemy

# DeclarativeBase - gives ust the base model functionallity to create the Classes as Model Classes for our db tables
# Mapped - Maps a Class attribute to a table column or relationship
# mapped_column - sets our Column and allows us to add any constraints we need (unique,nullable, primary_key)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

# Marshmallow - allows us to create a schema to valdite, serialize, and deserialize JSON data
from flask_marshmallow import Marshmallow

# date - use to create date type objects
from datetime import date

# List - is used to creat a relationship that will return a list of Objects
from typing import List

# fields - lets us set a schema field which includes datatype and constraints
from marshmallow import ValidationError, fields

# select - acts as our SELECT FROM query
# delete - acts as our DELETE query
from sqlalchemy import select, delete

app = Flask(__name__) # Creates an instance of our flask application.
app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+mysqlconnector://root:Carter2012@localhost/ecommerce_api'

# Each class in our Model is going to inherit from the Base class, which inherits from the SQLAlchemy base model DeclarativeBase
class Base(DeclarativeBase):
    pass

db = SQLAlchemy(app, model_class=Base)
ma = Marshmallow(app)

#====================== MODELS ==============================================
class Customer(Base):
    __tablename__ = 'Customer'
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(db.String(225), nullable=False)
    email: Mapped[str] = mapped_column(db.String(225))
    address: Mapped[str] = mapped_column(db.String(225))
    orders: Mapped[List["Orders"]] = db.relationship(back_populates='customer')

order_products = db.Table(
    "Order_Products",
    Base.metadata,
    db.Column('order_id', db.ForeignKey('orders.id')),
    db.Column('product_id', db.ForeignKey('products.id'))
)

class Orders(Base):
    __tablename__ = 'orders'
    id: Mapped[int] = mapped_column(primary_key=True)
    order_date: Mapped[date] = mapped_column(db.Date, nullable=False)
    customer_id: Mapped[int] = mapped_column(db.ForeignKey('Customer.id'))
    customer: Mapped['Customer'] = db.relationship(back_populates='orders')
    products: Mapped[List['Products']] = db.relationship(secondary=order_products, back_populates="orders")

class Products(Base):
    __tablename__ = "products"
    id: Mapped[int] = mapped_column(primary_key=True)
    product_name: Mapped[str] = mapped_column(db.String(255), nullable=False )
    price: Mapped[float] = mapped_column(db.Float, nullable=False)
    orders: Mapped[List['Orders']] = db.relationship(secondary=order_products, back_populates="products")
     
# Initialize the database & create tables
with app.app_context():
    # db.drop_all()
    db.create_all()
 
#============================ SCHEMAS ==================================
class CustomerSchema(ma.SQLAlchemyAutoSchema):
    class Meta:
        model = Customer

class ProductSchema(ma.SQLAlchemyAutoSchema):
    class Meta:
        model = Products

class OrderSchema(ma.SQLAlchemyAutoSchema):
    class Meta:
        model = Orders
        include_fk = True
        
customer_schema = CustomerSchema()
customers_schema = CustomerSchema(many=True)

product_schema = ProductSchema()
products_schema = ProductSchema(many=True)

order_schema = OrderSchema()
orders_schema = OrderSchema(many=True)

# =================== API ROUTES (WITH FLASK) ==============
@app.route('/')
def home():
    return "Home"

#=============== API ROUTES: Customer / Users CRUD==================

# Create a user (customer) with a POST request
@app.route("/users", methods=["POST"])
def create_user():
    try:
        user_data = customer_schema.load(request.json)
    except ValidationError as e:
        return jsonify(e.messages), 400

    new_user = Customer(name=user_data['name'], email=user_data.get('email'), address=user_data.get('address'))
    db.session.add(new_user)
    db.session.commit()

    return jsonify({"message": "User created", "user": customer_schema.dump(new_user)}), 201

# Get all users
@app.route("/users", methods=["GET"])
def get_users():
    query = select(Customer)
    result = db.session.execute(query).scalars().all()
    return customers_schema.jsonify(result), 200

# Get a user by id
@app.route("/users/<int:user_id>", methods=["GET"])
def get_user(user_id):
    user = db.session.get(Customer, user_id)
    if user is None:
        return jsonify({"error": "User not found"}), 404
    return customer_schema.jsonify(user), 200

# Update a user by id (PUT - expects full or partial user JSON)
@app.route("/users/<int:user_id>", methods=["PUT"])
def update_user(user_id):
    user = db.session.get(Customer, user_id)
    if not user:
        return jsonify({"error": "User not found"}), 404

    try:
        # allow partial updates
        update_data = customer_schema.load(request.json, partial=True)
    except ValidationError as e:
        return jsonify(e.messages), 400

    # apply updates if they exist
    if 'name' in update_data:
        user.name = update_data['name']
    if 'email' in update_data:
        user.email = update_data['email']
    if 'address' in update_data:
        user.address = update_data['address']

    db.session.commit()
    return jsonify({"message": "User updated", "user": customer_schema.dump(user)}), 200

# Delete a user by id
@app.route("/users/<int:user_id>", methods=["DELETE"])
def delete_user(user_id):
    user = db.session.get(Customer, user_id)
    if not user:
        return jsonify({"error": "User not found"}), 404

    # Optionally: prevent deletion if user has orders. Here we allow deletion and cascade depends on DB settings.
    db.session.delete(user)
    db.session.commit()
    return jsonify({"message": f"User {user_id} deleted"}), 200


#=============== API ROUTES: Products CRUD==================

# Create product
@app.route('/products', methods=['POST'])
def create_product():
    try:
        product_data = product_schema.load(request.json)
    except ValidationError as e:
        return jsonify(e.messages), 400
    
    new_product = Products(product_name=product_data['product_name'], price=product_data['price'])
    db.session.add(new_product)
    db.session.commit()

    return jsonify({"message": "New product added", "product": product_schema.dump(new_product)}), 201

# Get all products (existing)
@app.route("/products", methods=['GET'])
def get_products():
    query = select(Products)
    result = db.session.execute(query).scalars().all()
    return products_schema.jsonify(result), 200

# Get product by id
@app.route("/products/<int:product_id>", methods=['GET'])
def get_product(product_id):
    product = db.session.get(Products, product_id)
    if not product:
        return jsonify({"error": "Product not found"}), 404
    return product_schema.jsonify(product), 200

# Update product by id
@app.route("/products/<int:product_id>", methods=['PUT'])
def update_product(product_id):
    product = db.session.get(Products, product_id)
    if not product:
        return jsonify({"error": "Product not found"}), 404

    try:
        update_data = product_schema.load(request.json, partial=True)
    except ValidationError as e:
        return jsonify(e.messages), 400

    if 'product_name' in update_data:
        product.product_name = update_data['product_name']
    if 'price' in update_data:
        product.price = update_data['price']

    db.session.commit()
    return jsonify({"message": "Product updated", "product": product_schema.dump(product)}), 200

# Delete product by id
@app.route("/products/<int:product_id>", methods=['DELETE'])
def delete_product(product_id):
    product = db.session.get(Products, product_id)
    if not product:
        return jsonify({"error": "Product not found"}), 404

    # If product is associated with orders, removing it from DB will affect association table entries.
    db.session.delete(product)
    db.session.commit()
    return jsonify({"message": f"Product {product_id} deleted"}), 200
    

#=============== API ROUTES: Order Operations ==================
# CREATE an ORDER
@app.route('/orders', methods=['POST'])
def add_order():
    try:
        order_data = order_schema.load(request.json)
    except ValidationError as e:
        return jsonify(e.messages), 400
    
    # Validate required fields explicitly (customer_id and order_date)
    if 'customer_id' not in order_data or 'order_date' not in order_data:
        return jsonify({"error": "customer_id and order_date are required"}), 400

    customer = db.session.get(Customer, order_data['customer_id'])
    if customer:
        new_order = Orders(order_date=order_data['order_date'], customer_id = order_data['customer_id'])
        db.session.add(new_order)
        db.session.commit()
        return jsonify({"message": "New order placed", "order": order_schema.dump(new_order)}), 201
    else:
        return jsonify({"message": "Invalid customer id"}), 400

# ADD ITEM TO ORDER 
@app.route('/orders/<int:order_id>/add_product/<int:product_id>', methods=['PUT'])
def add_product(order_id, product_id):
    order = db.session.get(Orders, order_id)
    product = db.session.get(Products, product_id)

    if order and product:
        if product not in order.products:
            order.products.append(product)
            db.session.commit()
            return jsonify({"message": "Successfully added item to order."}), 200
        else:
            return jsonify({"message": "Item is already included in this order."}), 400
    else:
        return jsonify({"message": "Invalid order id or product id."}), 400

# REMOVE ITEM FROM ORDER
@app.route('/orders/<int:order_id>/remove_product/<int:product_id>', methods=['DELETE'])
def remove_product(order_id, product_id):
    order = db.session.get(Orders, order_id)
    product = db.session.get(Products, product_id)

    if not order:
        return jsonify({"error": "Order not found"}), 404
    if not product:
        return jsonify({"error": "Product not found"}), 404

    if product in order.products:
        order.products.remove(product)
        db.session.commit()
        return jsonify({"message": "Product removed from order"}), 200
    else:
        return jsonify({"message": "Product not part of this order"}), 400

# Get all orders for a user
@app.route('/orders/user/<int:user_id>', methods=['GET'])
def get_orders_for_user(user_id):
    # ensure user exists
    user = db.session.get(Customer, user_id)
    if not user:
        return jsonify({"error": "User not found"}), 404

    query = select(Orders).where(Orders.customer_id == user_id)
    orders = db.session.execute(query).scalars().all()
    return orders_schema.jsonify(orders), 200

# Get all products for an order
@app.route('/orders/<int:order_id>/products', methods=['GET'])
def get_products_for_order(order_id):
    order = db.session.get(Orders, order_id)
    if not order:
        return jsonify({"error": "Order not found"}), 404

    # order.products is a list of Products objects via relationship
    return products_schema.jsonify(order.products), 200

# (Optional) Keep your existing /customers endpoints intact in case other parts of your app rely on them
# Create a customer with a POST request (existing)
@app.route("/customers", methods=["POST"])
def add_customer():
    try:
        customer_data = customer_schema.load(request.json)
    except ValidationError as e:
        return jsonify(e.messages), 400
    
    new_customer = Customer(name=customer_data['name'], email=customer_data.get('email'), address=customer_data.get('address'))
    db.session.add(new_customer)
    db.session.commit()
    
    return jsonify({"Message": "New Customer added successfully!",
                    "customer": customer_schema.dump(new_customer)}), 201
    
# Get all customers (existing)
@app.route("/customers", methods=['GET'])
def get_customers():
    query = select(Customer)
    result = db.session.execute(query).scalars()
    customers = result.all()
    return customers_schema.jsonify(customers)

# Get specific customer (existing)
@app.route("/customers/<int:id>", methods=['GET'])
def get_customer(id):
    result = db.session.execute(select(Customer).where(Customer.id == id)).scalars().first()
    if result is None:
        return jsonify({"Error": "Customer not found"}), 404
    return customer_schema.jsonify(result)

if __name__ == '__main__':
    app.run(debug=True)
