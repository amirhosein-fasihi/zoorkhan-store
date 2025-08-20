from flask import render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash
from app import app, db
from models import User, Product, Category, Order, OrderItem, CartItem, UserProductView, UserPreference, ProductRecommendation
from recommendation_engine import recommendation_engine

@app.route('/')
def index():
    # Get featured products
    featured_products = Product.query.filter_by(is_active=True).limit(8).all()
    categories = Category.query.all()
    
    # Get personalized recommendations for authenticated users
    recommended_products = []
    if current_user.is_authenticated:
        try:
            recommended_products = recommendation_engine.get_personalized_recommendations(
                current_user.id, limit=6
            )
        except Exception as e:
            # Log the error but don't break the page
            app.logger.warning(f"Recommendation engine error: {e}")
            recommended_products = []
    
    return render_template('index.html', 
                         products=featured_products, 
                         categories=categories,
                         recommended_products=recommended_products)

@app.route('/products')
def products():
    category_id = request.args.get('category')
    search = request.args.get('search')
    
    query = Product.query.filter_by(is_active=True)
    
    if category_id:
        query = query.filter_by(category_id=category_id)
    
    if search:
        query = query.filter(
            db.or_(
                Product.name.contains(search),
                Product.name_persian.contains(search),
                Product.brand.contains(search)
            )
        )
    
    products = query.all()
    categories = Category.query.all()
    
    return render_template('products.html', products=products, categories=categories)

@app.route('/product/<int:product_id>')
def product_detail(product_id):
    product = Product.query.get_or_404(product_id)
    
    # Track product view for authenticated users
    if current_user.is_authenticated:
        try:
            recommendation_engine.track_product_view(current_user.id, product_id)
        except Exception as e:
            # Log the error but don't break the page
            app.logger.warning(f"Product view tracking error: {e}")
    
    # Get improved similar products using recommendation engine
    try:
        related_products = recommendation_engine.get_similar_products(product_id, limit=4)
    except Exception as e:
        # Fall back to simple category-based related products
        app.logger.warning(f"Similar products error: {e}")
        related_products = Product.query.filter(
            Product.category_id == product.category_id,
            Product.id != product.id,
            Product.is_active == True
        ).limit(4).all()
    
    # Get personalized recommendations if available
    recommended_products = []
    if current_user.is_authenticated:
        try:
            # Exclude current product and related products from recommendations
            exclude_ids = [product.id] + [p.id for p in related_products]
            recommended_products = recommendation_engine.get_personalized_recommendations(
                current_user.id, limit=4, exclude_product_ids=exclude_ids
            )
        except Exception as e:
            # Log the error but don't break the page
            app.logger.warning(f"Recommendation engine error: {e}")
            recommended_products = []
    
    return render_template('product_detail.html', 
                         product=product, 
                         related_products=related_products,
                         recommended_products=recommended_products)

@app.route('/add_to_cart/<int:product_id>', methods=['POST'])
@login_required
def add_to_cart(product_id):
    product = Product.query.get_or_404(product_id)
    quantity = int(request.form.get('quantity', 1))
    
    # Check if item already in cart
    cart_item = CartItem.query.filter_by(
        user_id=current_user.id,
        product_id=product_id
    ).first()
    
    if cart_item:
        cart_item.quantity += quantity
    else:
        cart_item = CartItem(
            user_id=current_user.id,
            product_id=product_id,
            quantity=quantity
        )
        db.session.add(cart_item)
    
    # Update user preferences for recommendation engine
    try:
        recommendation_engine._update_category_preference(
            current_user.id, product.category_id, 'cart'
        )
    except Exception as e:
        # Log the error but don't break the cart functionality
        app.logger.warning(f"Category preference update error: {e}")
    
    db.session.commit()
    flash('محصول به سبد خرید اضافه شد!', 'success')
    return redirect(url_for('product_detail', product_id=product_id))

@app.route('/cart')
@login_required
def cart():
    cart_items = CartItem.query.filter_by(user_id=current_user.id).all()
    total = sum(item.product.price * item.quantity for item in cart_items)
    return render_template('cart.html', cart_items=cart_items, total=total)

@app.route('/update_cart/<int:cart_item_id>', methods=['POST'])
@login_required
def update_cart(cart_item_id):
    cart_item = CartItem.query.get_or_404(cart_item_id)
    if cart_item.user_id != current_user.id:
        flash('دسترسی غیر مجاز!', 'danger')
        return redirect(url_for('cart'))
    
    quantity = int(request.form.get('quantity', 1))
    if quantity <= 0:
        db.session.delete(cart_item)
    else:
        cart_item.quantity = quantity
    
    db.session.commit()
    return redirect(url_for('cart'))

@app.route('/remove_from_cart/<int:cart_item_id>')
@login_required
def remove_from_cart(cart_item_id):
    cart_item = CartItem.query.get_or_404(cart_item_id)
    if cart_item.user_id != current_user.id:
        flash('دسترسی غیر مجاز!', 'danger')
        return redirect(url_for('cart'))
    
    db.session.delete(cart_item)
    db.session.commit()
    flash('محصول از سبد خرید حذف شد!', 'info')
    return redirect(url_for('cart'))

@app.route('/checkout')
@login_required
def checkout():
    cart_items = CartItem.query.filter_by(user_id=current_user.id).all()
    if not cart_items:
        flash('سبد خرید شما خالی است!', 'warning')
        return redirect(url_for('cart'))
    
    total = sum(item.product.price * item.quantity for item in cart_items)
    return render_template('checkout.html', cart_items=cart_items, total=total)

@app.route('/place_order', methods=['POST'])
@login_required
def place_order():
    cart_items = CartItem.query.filter_by(user_id=current_user.id).all()
    if not cart_items:
        flash('سبد خرید شما خالی است!', 'warning')
        return redirect(url_for('cart'))
    
    # Get form data
    shipping_address = request.form.get('shipping_address')
    phone = request.form.get('phone')
    notes = request.form.get('notes')
    
    if not shipping_address or not phone:
        flash('لطفا آدرس و شماره تلفن را وارد کنید!', 'danger')
        return redirect(url_for('checkout'))
    
    # Calculate total
    total = sum(item.product.price * item.quantity for item in cart_items)
    
    # Create order
    order = Order(
        user_id=current_user.id,
        total_amount=total,
        shipping_address=shipping_address,
        phone=phone,
        notes=notes
    )
    db.session.add(order)
    db.session.flush()  # Get order ID
    
    # Create order items and update preferences
    for cart_item in cart_items:
        order_item = OrderItem(
            order_id=order.id,
            product_id=cart_item.product_id,
            quantity=cart_item.quantity,
            price=cart_item.product.price
        )
        db.session.add(order_item)
        
        # Update category preference for purchase (highest weight)
        try:
            recommendation_engine._update_category_preference(
                current_user.id, cart_item.product.category_id, 'purchase'
            )
        except Exception as e:
            # Log the error but don't break the order process
            app.logger.warning(f"Purchase preference update error: {e}")
    
    # Clear cart
    CartItem.query.filter_by(user_id=current_user.id).delete()
    
    db.session.commit()
    flash('سفارش شما با موفقیت ثبت شد!', 'success')
    return redirect(url_for('orders'))

@app.route('/orders')
@login_required
def orders():
    user_orders = Order.query.filter_by(user_id=current_user.id).order_by(Order.created_at.desc()).all()
    return render_template('orders.html', orders=user_orders)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        user = User.query.filter_by(username=username).first()
        
        if user and user.check_password(password):
            login_user(user)
            next_page = request.args.get('next')
            return redirect(next_page) if next_page else redirect(url_for('index'))
        else:
            flash('نام کاربری یا رمز عبور اشتباه است!', 'danger')
    
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        first_name = request.form['first_name']
        last_name = request.form['last_name']
        phone = request.form.get('phone')
        
        # Check if user exists
        if User.query.filter_by(username=username).first():
            flash('این نام کاربری قبلا استفاده شده است!', 'danger')
            return render_template('register.html')
        
        if User.query.filter_by(email=email).first():
            flash('این ایمیل قبلا استفاده شده است!', 'danger')
            return render_template('register.html')
        
        # Create new user
        user = User(
            username=username,
            email=email,
            first_name=first_name,
            last_name=last_name,
            phone=phone
        )
        user.set_password(password)
        
        db.session.add(user)
        db.session.commit()
        
        flash('ثبت نام با موفقیت انجام شد!', 'success')
        return redirect(url_for('login'))
    
    return render_template('register.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('شما از حساب کاربری خود خارج شدید!', 'info')
    return redirect(url_for('index'))

# Admin routes
@app.route('/admin')
@login_required
def admin_dashboard():
    if not current_user.is_admin:
        flash('دسترسی غیر مجاز!', 'danger')
        return redirect(url_for('index'))
    
    total_products = Product.query.count()
    total_orders = Order.query.count()
    total_users = User.query.count()
    recent_orders = Order.query.order_by(Order.created_at.desc()).limit(5).all()
    
    return render_template('admin/dashboard.html', 
                         total_products=total_products,
                         total_orders=total_orders,
                         total_users=total_users,
                         recent_orders=recent_orders)

@app.route('/admin/products')
@login_required
def admin_products():
    if not current_user.is_admin:
        flash('دسترسی غیر مجاز!', 'danger')
        return redirect(url_for('index'))
    
    products = Product.query.all()
    return render_template('admin/products.html', products=products)

@app.route('/admin/orders')
@login_required
def admin_orders():
    if not current_user.is_admin:
        flash('دسترسی غیر مجاز!', 'danger')
        return redirect(url_for('index'))
    
    orders = Order.query.order_by(Order.created_at.desc()).all()
    return render_template('admin/orders.html', orders=orders)

@app.route('/admin/update_order_status/<int:order_id>', methods=['POST'])
@login_required
def update_order_status(order_id):
    if not current_user.is_admin:
        flash('دسترسی غیر مجاز!', 'danger')
        return redirect(url_for('index'))
    
    order = Order.query.get_or_404(order_id)
    new_status = request.form.get('status')
    order.status = new_status
    db.session.commit()
    
    flash('وضعیت سفارش به‌روزرسانی شد!', 'success')
    return redirect(url_for('admin_orders'))

@app.route('/recommendations')
@login_required
def recommendations():
    """Dedicated page for personalized recommendations"""
    # Get comprehensive recommendations
    all_recommendations = []
    user_categories = []
    
    try:
        all_recommendations = recommendation_engine.get_personalized_recommendations(
            current_user.id, limit=16
        )
        
        # Get user's top categories for display
        user_categories = db.session.query(
            UserPreference.category_id,
            Category.name_persian,
            UserPreference.preference_score
        ).join(Category).filter(
            UserPreference.user_id == current_user.id
        ).order_by(UserPreference.preference_score.desc()).limit(5).all()
    except Exception as e:
        # Log the error but still show the page
        app.logger.warning(f"Recommendations page error: {e}")
        all_recommendations = []
        user_categories = []
    
    return render_template('recommendations.html', 
                         recommendations=all_recommendations,
                         user_categories=user_categories)

@app.context_processor
def inject_cart_count():
    if current_user.is_authenticated:
        cart_count = CartItem.query.filter_by(user_id=current_user.id).count()
        return dict(cart_count=cart_count)
    return dict(cart_count=0)
