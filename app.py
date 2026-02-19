import os
from datetime import datetime, timedelta
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from PIL import Image

app = Flask(__name__)
app.config['SECRET_KEY'] = 'fland-2026-ultra-secret'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///fland.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = 'static/uploads'
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

# ==================== MODELS ====================
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), nullable=False)  # client / freelancer
    avatar = db.Column(db.String(200), default='/static/default_avatar.jpg')
    balance = db.Column(db.Integer, default=12500)
    bio = db.Column(db.Text, default='Люблю сложные задачи и красивый код')
    region = db.Column(db.String(100), default='Москва')
    specialty = db.Column(db.String(200), default='')
    rating = db.Column(db.Float, default=4.9)

class Category(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True)

class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False)
    budget = db.Column(db.Integer, nullable=False)
    deadline = db.Column(db.Date, nullable=False)
    category = db.Column(db.String(100), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Vacancy(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False)
    salary = db.Column(db.Integer, nullable=False)
    schedule = db.Column(db.String(50))
    region = db.Column(db.String(100))
    category = db.Column(db.String(100))
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))

class Service(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False)
    price = db.Column(db.Integer, nullable=False)
    category = db.Column(db.String(100), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))

class Bid(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('order.id'))
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    price = db.Column(db.Integer)
    comment = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

CATEGORIES = ["Веб-разработка", "Мобильная разработка", "UI/UX Дизайн", "Графический дизайн", "Логотипы и брендинг", "Копирайтинг", "Редактирование текстов", "SEO-продвижение", "SMM", "Контекстная реклама", "Таргетинг", "Переводы", "Видеомонтаж", "2D/3D Анимация", "3D-моделирование", "Фотография", "Ретушь", "Музыка и саунд", "Озвучка", "Разработка игр", "Data Science", "Машинное обучение", "Блокчейн", "Кибербезопасность", "DevOps", "Верстка", "1C", "Тестирование", "Виртуальный ассистент", "Бизнес-консалтинг", "Юридические услуги", "Бухгалтерия", "Маркетинг", "PR", "Интерьерный дизайн", "Обучение и репетиторство"]

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

def seed():
    if User.query.first(): return
    # 5 клиентов + 5 фрилансеров
    for i in range(1,6):
        u = User(username=f"client{i}", email=f"c{i}@fland.ru", password_hash=generate_password_hash("123"), role="client")
        db.session.add(u)
    for i in range(1,6):
        u = User(username=f"fr{i}", email=f"fr{i}@fland.ru", password_hash=generate_password_hash("123"), role="freelancer", avatar=f"https://i.pravatar.cc/300?u=fr{i}", rating=4.7+i*0.1, specialty=CATEGORIES[i*4])
        db.session.add(u)
    db.session.commit()

    for i in range(15):
        o = Order(title=f"Сайт для {['кофейни','стартапа','магазина','агентства'][i%4]} №{i}", description="Нужен современный сайт с анимациями и адаптивом", budget=12000 + i*3500, deadline=datetime.utcnow().date()+timedelta(days=10+i), category=CATEGORIES[i%35], user_id=1)
        db.session.add(o)
    for i in range(8):
        v = Vacancy(title=f"Senior {CATEGORIES[i%10]} разработчик", description="...", salary=180000+i*15000, schedule="Полный день", region="Москва", category=CATEGORIES[i%35], user_id=6)
        db.session.add(v)
    for i in range(10):
        s = Service(title=f"Премиум {CATEGORIES[i]}", description="...", price=7500 + i*1200, category=CATEGORIES[i%35], user_id=7)
        db.session.add(s)
    db.session.commit()

# ==================== ROUTES ====================
@app.route('/')
def index():
    orders = Order.query.order_by(Order.created_at.desc()).limit(8).all()
    freelancers = User.query.filter_by(role='freelancer').limit(8).all()
    return render_template('index.html', orders=orders, freelancers=freelancers)

@app.route('/register', methods=['GET','POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        role = request.form['role']
        if User.query.filter_by(email=email).first():
            flash('Email занят')
            return redirect(url_for('register'))
        user = User(username=username, email=email, password_hash=generate_password_hash(password), role=role)
        db.session.add(user)
        db.session.commit()
        login_user(user)
        flash('Добро пожаловать на FLAND!')
        return redirect(url_for('index'))
    return render_template('register.html')

@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        user = User.query.filter_by(email=request.form['email']).first()
        if user and check_password_hash(user.password_hash, request.form['password']):
            login_user(user)
            return redirect(url_for('index'))
        flash('Неверные данные')
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('index'))

@app.route('/profile', methods=['GET','POST'])
@login_required
def profile():
    if request.method == 'POST':
        if 'avatar' in request.files and request.files['avatar'].filename:
            f = request.files['avatar']
            filename = secure_filename(f'user_{current_user.id}.jpg')
            f.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            current_user.avatar = f'/static/uploads/{filename}'
        current_user.bio = request.form.get('bio')
        current_user.region = request.form.get('region')
        current_user.specialty = request.form.get('specialty')
        db.session.commit()
        flash('Профиль обновлён')
    return render_template('profile.html')

@app.route('/orders')
def orders():
    return render_template('orders.html', orders=Order.query.all(), categories=CATEGORIES)

@app.route('/place_order', methods=['GET','POST'])
@login_required
def place_order():
    if request.method == 'POST':
        order = Order(title=request.form['title'], description=request.form['description'],
                      budget=int(request.form['budget']), deadline=datetime.strptime(request.form['deadline'],'%Y-%m-%d').date(),
                      category=request.form['category'], user_id=current_user.id)
        db.session.add(order)
        db.session.commit()
        flash('Заказ опубликован!')
        return redirect(url_for('orders'))
    return render_template('place_order.html', categories=CATEGORIES)

@app.route('/order/<int:id>')
def order_detail(id):
    order = Order.query.get_or_404(id)
    bids = Bid.query.filter_by(order_id=id).all()
    return render_template('order.html', order=order, bids=bids)

@app.route('/order/<int:order_id>/bid', methods=['POST'])
@login_required
def place_bid(order_id):
    bid = Bid(order_id=order_id, user_id=current_user.id, price=int(request.form['price']), comment=request.form['comment'])
    db.session.add(bid)
    db.session.commit()
    flash('Отклик отправлен!')
    return redirect(url_for('order_detail', id=order_id))

@app.route('/vacancies')
def vacancies():
    return render_template('vacancies.html', vacancies=Vacancy.query.all(), categories=CATEGORIES)

@app.route('/place_vacancy', methods=['GET','POST'])
@login_required
def place_vacancy():
    if request.method == 'POST':
        vac = Vacancy(title=request.form['title'], description=request.form['description'],
                      salary=int(request.form['salary']), schedule=request.form['schedule'],
                      region=request.form['region'], category=request.form['category'], user_id=current_user.id)
        db.session.add(vac)
        db.session.commit()
        flash('Вакансия опубликована!')
        return redirect(url_for('vacancies'))
    return render_template('place_vacancy.html', categories=CATEGORIES)

@app.route('/vacancy/<int:id>')
def vacancy_detail(id):
    vac = Vacancy.query.get_or_404(id)
    return render_template('vacancy.html', vacancy=vac)

@app.route('/freelancers')
def freelancers():
    return render_template('freelancers.html', freelancers=User.query.filter_by(role='freelancer').all(), categories=CATEGORIES)

@app.route('/freelancer/<int:id>')
def freelancer_detail(id):
    fr = User.query.get_or_404(id)
    return render_template('freelancer.html', freelancer=fr)

@app.route('/services')
def services():
    return render_template('services.html', services=Service.query.all(), categories=CATEGORIES)

@app.route('/place_service', methods=['GET','POST'])
@login_required
def place_service():
    if request.method == 'POST':
        serv = Service(title=request.form['title'], description=request.form['description'],
                       price=int(request.form['price']), category=request.form['category'], user_id=current_user.id)
        db.session.add(serv)
        db.session.commit()
        flash('Услуга опубликована!')
        return redirect(url_for('services'))
    return render_template('place_service.html', categories=CATEGORIES)

@app.route('/service/<int:id>')
def service_detail(id):
    serv = Service.query.get_or_404(id)
    return render_template('service.html', service=serv)

@app.route('/safe_deal')
def safe_deal():
    return render_template('safe_deal.html')

@app.route('/auto_match', methods=['GET','POST'])
def auto_match():
    if request.method == 'POST':
        # симуляция AI 2.8 сек
        results = User.query.filter_by(role='freelancer').limit(9).all()
        return jsonify([{"id":u.id,"username":u.username,"rating":u.rating,"specialty":u.specialty,"avatar":u.avatar} for u in results])
    return render_template('auto_match.html')

@app.route('/help')
def help_page():
    return render_template('help.html')

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        seed()
    app.run(debug=True, port=5000)