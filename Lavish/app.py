# app.py - Complete Flask Application for Lavish Men's Saloon
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, session
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, timedelta
from werkzeug.security import generate_password_hash, check_password_hash
import re
import random
import string
from functools import wraps

app = Flask(__name__)
app.secret_key = 'lavish-mens-saloon-secret-key-2026'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///barbershop.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# ==================== DATABASE MODELS ====================

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    phone = db.Column(db.String(20), nullable=False)
    password = db.Column(db.String(200), nullable=False)
    is_admin = db.Column(db.Boolean, default=False)
    loyalty_points = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    bookings = db.relationship('Booking', backref='user', lazy=True)
    reviews = db.relationship('Review', backref='user', lazy=True)

class Booking(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)
    name = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(20), nullable=False)
    email = db.Column(db.String(100))
    service = db.Column(db.String(50), nullable=False)
    barber = db.Column(db.String(50), default='Any')
    date = db.Column(db.String(20), nullable=False)
    time_slot = db.Column(db.String(20), nullable=False)
    duration = db.Column(db.Integer, default=30)
    special_requests = db.Column(db.Text)
    status = db.Column(db.String(20), default='pending')
    payment_status = db.Column(db.String(20), default='pending')
    booking_ref = db.Column(db.String(10), unique=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Service(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), nullable=False)
    price = db.Column(db.Integer, nullable=False)
    duration = db.Column(db.Integer, nullable=False)
    icon = db.Column(db.String(50))
    description = db.Column(db.Text)

class Review(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)
    name = db.Column(db.String(100), nullable=False)
    rating = db.Column(db.Integer, nullable=False)
    comment = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Barber(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    specialty = db.Column(db.String(200))
    experience = db.Column(db.Integer)
    image = db.Column(db.String(200))
    is_active = db.Column(db.Boolean, default=True)

# ==================== HELPER FUNCTIONS ====================

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please login to continue', 'error')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please login to continue', 'error')
            return redirect(url_for('index'))
        user = User.query.get(session['user_id'])
        if not user or not user.is_admin:
            flash('Admin access required', 'error')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated_function

def generate_booking_ref():
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))

def get_time_slots():
    slots = []
    for hour in range(10, 20):
        for minute in [0, 30]:
            time_str = f"{hour:02d}:{minute:02d}"
            slots.append(time_str)
    return slots

# ==================== ROUTES ====================

@app.route('/')
def index():
    services = Service.query.all()
    reviews = Review.query.order_by(Review.created_at.desc()).limit(6).all()
    barbers = Barber.query.filter_by(is_active=True).all()
    today_date = datetime.now().strftime('%Y-%m-%d')
    
    return render_template('index.html', 
                         services=services, 
                         reviews=reviews, 
                         barbers=barbers,
                         today_date=today_date)

@app.route('/signup', methods=['POST'])
def signup():
    name = request.form.get('name')
    email = request.form.get('email')
    phone = request.form.get('phone')
    password = request.form.get('password')
    
    if User.query.filter_by(email=email).first():
        flash('Email already registered', 'error')
        return redirect(url_for('index'))
    
    hashed_password = generate_password_hash(password)
    user = User(name=name, email=email, phone=phone, password=hashed_password)
    db.session.add(user)
    db.session.commit()
    
    session['user_id'] = user.id
    session['user_name'] = user.name
    session['is_admin'] = user.is_admin
    flash('Account created successfully! Welcome to Lavish Men\'s Saloon', 'success')
    return redirect(url_for('index'))

@app.route('/login', methods=['POST'])
def login():
    email = request.form.get('email')
    password = request.form.get('password')
    
    user = User.query.filter_by(email=email).first()
    if user and check_password_hash(user.password, password):
        session['user_id'] = user.id
        session['user_name'] = user.name
        session['is_admin'] = user.is_admin
        flash(f'Welcome back, {user.name}!', 'success')
    else:
        flash('Invalid email or password', 'error')
    
    return redirect(url_for('index'))

@app.route('/logout')
def logout():
    session.clear()
    flash('Logged out successfully', 'success')
    return redirect(url_for('index'))

@app.route('/book', methods=['POST'])
def book():
    name = request.form.get('name')
    phone = request.form.get('phone')
    email = request.form.get('email')
    service = request.form.get('service')
    barber = request.form.get('barber', 'Any')
    date = request.form.get('date')
    time_slot = request.form.get('time_slot')
    special_requests = request.form.get('special_requests')
    
    service_obj = Service.query.filter_by(name=service).first()
    duration = service_obj.duration if service_obj else 30
    
    existing = Booking.query.filter_by(date=date, time_slot=time_slot, status='confirmed').first()
    if existing:
        flash('Sorry, this time slot is already booked. Please choose another time.', 'error')
        return redirect(url_for('index'))
    
    booking_ref = generate_booking_ref()
    
    booking = Booking(
        user_id=session.get('user_id'),
        name=name,
        phone=phone,
        email=email,
        service=service,
        barber=barber,
        date=date,
        time_slot=time_slot,
        duration=duration,
        special_requests=special_requests,
        booking_ref=booking_ref,
        status='pending'
    )
    
    db.session.add(booking)
    db.session.commit()
    
    if session.get('user_id'):
        user = User.query.get(session['user_id'])
        user.loyalty_points += 10
        db.session.commit()
    
    flash(f'Booking confirmed! Your reference number is {booking_ref}. We will confirm within 10 minutes.', 'success')
    return redirect(url_for('index'))

@app.route('/submit-review', methods=['POST'])
def submit_review():
    name = request.form.get('review_name')
    rating = int(request.form.get('rating'))
    comment = request.form.get('comment')
    
    review = Review(
        user_id=session.get('user_id'),
        name=name,
        rating=rating,
        comment=comment
    )
    
    db.session.add(review)
    db.session.commit()
    
    if session.get('user_id'):
        user = User.query.get(session['user_id'])
        user.loyalty_points += 5
        db.session.commit()
    
    flash('Thank you for your review! You earned 5 loyalty points.', 'success')
    return redirect(url_for('index'))

@app.route('/my-bookings')
@login_required
def my_bookings():
    bookings = Booking.query.filter_by(user_id=session['user_id']).order_by(Booking.created_at.desc()).all()
    return render_template('bookings.html', bookings=bookings)

@app.route('/cancel-booking/<ref>')
@login_required
def cancel_booking(ref):
    booking = Booking.query.filter_by(booking_ref=ref).first()
    if booking and booking.user_id == session['user_id']:
        booking.status = 'cancelled'
        db.session.commit()
        flash('Booking cancelled successfully', 'success')
    else:
        flash('Booking not found', 'error')
    return redirect(url_for('my_bookings'))

@app.route('/check-availability')
def check_availability():
    date = request.args.get('date')
    time_slot = request.args.get('time_slot')
    
    if date and time_slot:
        booking = Booking.query.filter_by(date=date, time_slot=time_slot, status='confirmed').first()
        return jsonify({'available': booking is None})
    return jsonify({'available': True})

@app.route('/api/time-slots')
def api_time_slots():
    date = request.args.get('date')
    slots = get_time_slots()
    
    if date:
        booked_slots = [b.time_slot for b in Booking.query.filter_by(date=date, status='confirmed').all()]
        available_slots = [s for s in slots if s not in booked_slots]
        return jsonify({'slots': available_slots})
    
    return jsonify({'slots': slots})

@app.route('/dashboard')
@admin_required
def admin_dashboard():
    total_bookings = Booking.query.count()
    pending_bookings = Booking.query.filter_by(status='pending').count()
    total_users = User.query.count()
    total_reviews = Review.query.count()
    recent_bookings = Booking.query.order_by(Booking.created_at.desc()).limit(10).all()
    
    completed_bookings = Booking.query.filter_by(status='completed').all()
    revenue = 0
    for booking in completed_bookings:
        service = Service.query.filter_by(name=booking.service).first()
        if service:
            revenue += service.price
    
    return render_template('admin.html', 
                         total_bookings=total_bookings,
                         pending_bookings=pending_bookings,
                         total_users=total_users,
                         total_reviews=total_reviews,
                         revenue=revenue,
                         recent_bookings=recent_bookings)

@app.route('/update-booking-status/<ref>/<status>')
@admin_required
def update_booking_status(ref, status):
    booking = Booking.query.filter_by(booking_ref=ref).first()
    if booking:
        booking.status = status
        db.session.commit()
        flash(f'Booking {ref} updated to {status}', 'success')
    return redirect(url_for('admin_dashboard'))

# ==================== INITIALIZE DATABASE ====================

def init_db():
    with app.app_context():
        # Create all tables
        db.create_all()
        print("✅ Database tables created/verified")
        
        # Add sample services if none exist
        if Service.query.count() == 0:
            services = [
                Service(name='Haircut', price=1500, duration=30, icon='fas fa-cut', description='Professional haircut by expert stylists'),
                Service(name='Beard', price=1500, duration=30, icon='fas fa-star-of-life', description='Beard trimming and shaping'),
                Service(name='Shaving', price=1000, duration=20, icon='fas fa-spray-can-sparkles', description='Traditional hot towel shave'),
                Service(name='Hair + Beard', price=2500, duration=50, icon='fas fa-magic', description='Complete hair and beard grooming'),
                Service(name='Hair + Shaving', price=2000, duration=45, icon='fas fa-hand-sparkles', description='Haircut with traditional shave'),
                Service(name='Grooming Package', price=5000, duration=90, icon='fas fa-spa', description='Full grooming experience'),
                Service(name='Kids Haircut', price=1000, duration=25, icon='fas fa-child', description='Special haircut for children'),
                Service(name='Hair Color', price=3500, duration=60, icon='fas fa-palette', description='Professional hair coloring')
            ]
            db.session.add_all(services)
            db.session.commit()
            print("✅ Services added to database")
        else:
            print("ℹ️ Services already exist, skipping...")
        
        # Add sample barbers if none exist
        if Barber.query.count() == 0:
            barbers = [
                Barber(name='Uzair Sheikh', specialty='Master Stylist | 8+ years', experience=8, is_active=True),
                Barber(name='Ahmed Khan', specialty='Beard Specialist | 6+ years', experience=6, is_active=True),
                Barber(name='Usman Chaudhry', specialty='Creative Director | 10+ years', experience=10, is_active=True),
                Barber(name='Bilal Ahmed', specialty='Hair Color Expert | 5+ years', experience=5, is_active=True)
            ]
            db.session.add_all(barbers)
            db.session.commit()
            print("✅ Barbers added to database")
        else:
            print("ℹ️ Barbers already exist, skipping...")
        
        # Add admin user ONLY if NOT exists - FIXED!
        admin_email = 'admin@lavishsaloon.com'
        existing_admin = User.query.filter_by(email=admin_email).first()
        
        if existing_admin is None:
            admin = User(
                name='Admin',
                email=admin_email,
                phone='03000000000',
                password=generate_password_hash('admin123'),
                is_admin=True,
                loyalty_points=0
            )
            db.session.add(admin)
            db.session.commit()
            print("✅ Admin user created")
            print(f"   📧 Email: {admin_email}")
            print("   🔑 Password: admin123")
        else:
            print(f"ℹ️ Admin user already exists (Email: {admin_email})")
        
        print("\n" + "="*50)
        print("🎉 Database initialization complete!")
        print("="*50)

if __name__ == '__main__':
    init_db()
    print("\n" + "="*50)
    print("🚀 Lavish Men's Saloon is running!")
    print("📍 Visit: http://localhost:5000")
    print("👨‍💼 Admin Login: admin@lavishsaloon.com")
    print("🔑 Admin Password: admin123")
    print("="*50 + "\n")
    app.run(debug=True, host='0.0.0.0', port=5000)