from flask import Flask, render_template, request, jsonify, redirect, url_for, session
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
import requests
import os
import json
import tempfile
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()  # reads .env locally; no-op in production if the file isn't there

app = Flask(__name__)
app.secret_key = os.environ['SECRET_KEY']
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL', 'sqlite:///users.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
# pool_pre_ping: test a pooled connection is still alive before using it, and
# transparently reconnect if not. Without this, a hosted Postgres provider
# (like Supabase's pooler) silently closing an idle connection in the
# background causes the *next* query to throw instead of just reconnecting.
app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {'pool_pre_ping': True, 'pool_recycle': 300}
app.config['UPLOAD_FOLDER'] = 'static/uploads'
app.config['MAX_CONTENT_LENGTH'] = 8 * 1024 * 1024  # reject any request body over 8MB outright

db = SQLAlchemy(app)

limiter = Limiter(get_remote_address, app=app, default_limits=['200 per hour'])

ALLOWED_IMAGE_EXTENSIONS = {'jpg', 'jpeg', 'png', 'webp'}


def allowed_image(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_IMAGE_EXTENSIONS


def spoonacular_get(path, params):
    """Call Spoonacular and return (data, error_response_or_None).

    Centralizes the failure handling: network errors, timeouts, non-200s,
    and payloads that aren't the shape we expect (Spoonacular returns an
    error object, not a list/dict with the usual fields, once you're out
    of quota or the key is bad).
    """
    try:
        response = requests.get(
            f'https://api.spoonacular.com/{path}',
            params={**params, 'apiKey': SPOONACULAR_API_KEY},
            timeout=10,
        )
    except requests.RequestException:
        return None, (jsonify({'error': 'Recipe service is unreachable right now. Try again shortly.'}), 502)

    if response.status_code == 402:
        return None, (jsonify({'error': 'Recipe API quota exceeded for today. Try again tomorrow.'}), 503)
    if not response.ok:
        return None, (jsonify({'error': 'Recipe service returned an error.'}), 502)

    try:
        data = response.json()
    except ValueError:
        return None, (jsonify({'error': 'Recipe service returned an invalid response.'}), 502)

    return data, None


@app.errorhandler(413)
def too_large(e):
    return jsonify({'error': 'File too large. Max upload size is 8MB.'}), 413

SPOONACULAR_API_KEY = os.environ['SPOONACULAR_API_KEY']

# Load the model once at startup, not on every request.
from ultralytics import YOLO
FOOD_MODEL = YOLO('food_best.pt')

# ── Models ───────────────────────────────────────────────────
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    profile_pic = db.Column(db.String(200), default='default_profile.png')
    history = db.relationship('History', backref='user', lazy=True)

class History(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    ingredients = db.Column(db.String(500), nullable=False)
    recipes = db.Column(db.Text, nullable=False)
    date = db.Column(db.DateTime, default=datetime.utcnow)

with app.app_context():
    db.create_all()
    os.makedirs('static/uploads', exist_ok=True)

# ── Pages ────────────────────────────────────────────────────
@app.route('/')
def home():
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
@limiter.limit('10 per minute')
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        user = User.query.filter_by(email=email).first()
        if user and check_password_hash(user.password, password):
            session['user_id'] = user.id
            session['user_name'] = user.name
            session['user_pic'] = user.profile_pic
            return redirect(url_for('home'))
        return render_template('login.html', error='Invalid email or password')
    return render_template('login.html')

@app.route('/signup', methods=['GET', 'POST'])
@limiter.limit('10 per minute')
def signup():
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        password = request.form.get('password')
        confirm = request.form.get('confirm-password')
        if password != confirm:
            return render_template('signup.html', error='Passwords do not match')
        existing = User.query.filter_by(email=email).first()
        if existing:
            return render_template('signup.html', error='Email already registered')
        hashed = generate_password_hash(password)
        new_user = User(name=name, email=email, password=hashed)
        db.session.add(new_user)
        db.session.commit()
        session['user_id'] = new_user.id
        session['user_name'] = new_user.name
        session['user_pic'] = new_user.profile_pic
        return redirect(url_for('home'))
    return render_template('signup.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('home'))

@app.route('/profile')
def profile():
    if not session.get('user_id'):
        return redirect(url_for('login'))
    user = User.query.get(session['user_id'])
    history = History.query.filter_by(user_id=user.id).order_by(History.date.desc()).all()
    parsed_history = []
    for h in history:
        parsed_history.append({
            'id': h.id,
            'ingredients': h.ingredients.split(','),
            'recipes': json.loads(h.recipes),
            'date': h.date.strftime('%d %b %Y, %H:%M')
        })
    return render_template('profile.html', user=user, history=parsed_history)

@app.route('/update-profile', methods=['POST'])
def update_profile():
    if not session.get('user_id'):
        return redirect(url_for('login'))
    user = User.query.get(session['user_id'])

    name = request.form.get('name')
    if name:
        user.name = name
        session['user_name'] = name

    email = request.form.get('email')
    if email and email != user.email:
        existing = User.query.filter_by(email=email).first()
        if existing:
            history = History.query.filter_by(user_id=user.id).order_by(History.date.desc()).all()
            parsed_history = [{'id': h.id, 'ingredients': h.ingredients.split(','), 'recipes': json.loads(h.recipes), 'date': h.date.strftime('%d %b %Y, %H:%M')} for h in history]
            return render_template('profile.html', user=user, history=parsed_history, error='Email already in use')
        user.email = email

    new_password = request.form.get('new_password')
    current_password = request.form.get('current_password')
    if new_password and current_password:
        if not check_password_hash(user.password, current_password):
            history = History.query.filter_by(user_id=user.id).order_by(History.date.desc()).all()
            parsed_history = [{'id': h.id, 'ingredients': h.ingredients.split(','), 'recipes': json.loads(h.recipes), 'date': h.date.strftime('%d %b %Y, %H:%M')} for h in history]
            return render_template('profile.html', user=user, history=parsed_history, error='Current password is incorrect')
        user.password = generate_password_hash(new_password)

    if 'profile_pic' in request.files:
        file = request.files['profile_pic']
        if file and file.filename != '':
            from PIL import Image as PILImage
            pic_path = f'static/uploads/profile_{user.id}.jpg'
            img = PILImage.open(file).convert('RGB')
            img = img.resize((200, 200))
            img.save(pic_path, 'JPEG')
            user.profile_pic = f'uploads/profile_{user.id}.jpg'
            session['user_pic'] = user.profile_pic

    db.session.commit()
    return redirect(url_for('profile'))

# ── Remove Profile Picture ───────────────────────────────────
@app.route('/remove-profile-pic', methods=['POST'])
def remove_profile_pic():
    if not session.get('user_id'):
        return jsonify({'error': 'Not logged in'}), 401
    user = User.query.get(session['user_id'])

    if user.profile_pic != 'default_profile.png':
        old_path = os.path.join('static', user.profile_pic)
        if os.path.exists(old_path):
            os.remove(old_path)

    user.profile_pic = 'default_profile.png'
    session['user_pic'] = 'default_profile.png'
    db.session.commit()

    return jsonify({'success': True})

@app.route('/delete-history/<int:history_id>', methods=['POST'])
def delete_history(history_id):
    if not session.get('user_id'):
        return jsonify({'error': 'Not logged in'}), 401
    h = History.query.get(history_id)
    if h and h.user_id == session['user_id']:
        db.session.delete(h)
        db.session.commit()
    return jsonify({'success': True})

@app.route('/try-ai')
def try_ai():
    return render_template('contact.html')

# ── AI & Recipes ─────────────────────────────────────────────
@app.route('/analyze', methods=['POST'])
@limiter.limit('15 per minute')
def analyze():
    import uuid

    if not session.get('user_id'):
        return jsonify({'error': 'Please sign in to use AI recognition.'}), 401

    if 'image' not in request.files or request.files['image'].filename == '':
        return jsonify({'error': 'No image uploaded.'}), 400

    file = request.files['image']
    if not allowed_image(file.filename):
        return jsonify({'error': 'Unsupported file type. Use JPG, PNG, or WEBP.'}), 400

    # Unique filename: a fixed 'temp_upload.jpg' gets overwritten by concurrent
    # requests once more than one user hits this route at the same time.
    # tempfile.gettempdir() resolves to the right OS temp folder on Windows or Linux.
    img_path = os.path.join(tempfile.gettempdir(), f'upload_{uuid.uuid4().hex}.jpg')
    file.save(img_path)

    from PIL import Image, UnidentifiedImageError
    try:
        img = Image.open(img_path).convert('RGB')
        img.save(img_path, 'JPEG')
    except UnidentifiedImageError:
        os.remove(img_path)
        return jsonify({'error': 'That file is not a readable image.'}), 400

    try:
        results = FOOD_MODEL(img_path, conf=0.05)
    finally:
        os.remove(img_path)

    ingredients = []
    for r in results:
        for box in r.boxes:
            name = FOOD_MODEL.names[int(box.cls)]
            if name not in ingredients:
                ingredients.append(name)

    if not ingredients:
        ingredients = ['vegetables']

    ingredient_query = ','.join(ingredients)
    recipes, error = spoonacular_get('recipes/findByIngredients', {'ingredients': ingredient_query, 'number': 6})
    if error:
        return error

    results_list = [{'name': r['title'], 'image': r['image'], 'id': r['id']} for r in recipes]

    if session.get('user_id'):
        h = History(
            user_id=session['user_id'],
            ingredients=','.join(ingredients),
            recipes=json.dumps(results_list)
        )
        db.session.add(h)
        db.session.commit()

    return jsonify({'ingredients': ingredients, 'recipes': results_list})

@app.route('/recipes-by-ingredients', methods=['POST'])
@limiter.limit('15 per minute')
def recipes_by_ingredients():
    data = request.get_json(silent=True)
    if not data or not data.get('ingredients'):
        return jsonify({'error': 'No ingredients provided.'}), 400

    ingredients = ','.join(data['ingredients'])
    recipes, error = spoonacular_get('recipes/findByIngredients', {'ingredients': ingredients, 'number': 6})
    if error:
        return error

    results_list = [{'name': r['title'], 'image': r['image'], 'id': r['id']} for r in recipes]
    return jsonify({'recipes': results_list})

@app.route('/recipe/<int:recipe_id>')
@limiter.limit('30 per minute')
def get_recipe(recipe_id):
    recipe, error = spoonacular_get(f'recipes/{recipe_id}/information', {})
    if error:
        return error

    ingredients = [i['original'] for i in recipe.get('extendedIngredients', [])]
    instructions = []
    if recipe.get('analyzedInstructions'):
        for step in recipe['analyzedInstructions'][0]['steps']:
            instructions.append(step['step'])

    if session.get('user_id'):
        recipe_data = [{'name': recipe['title'], 'image': recipe['image'], 'id': recipe_id}]
        h = History(
            user_id=session['user_id'],
            ingredients='viewed recipe',
            recipes=json.dumps(recipe_data)
        )
        db.session.add(h)
        db.session.commit()

    return jsonify({
        'name': recipe['title'],
        'image': recipe['image'],
        'time': recipe.get('readyInMinutes', 'N/A'),
        'servings': recipe.get('servings', 'N/A'),
        'ingredients': ingredients,
        'instructions': instructions
    })

if __name__ == '__main__':
    # Local dev only. In production, gunicorn imports `app` directly (see Procfile)
    # and this block never runs.
    app.run(debug=os.environ.get('FLASK_DEBUG', '0') == '1')