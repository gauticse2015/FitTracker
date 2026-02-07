from flask import Flask, render_template, request, redirect, url_for, session, flash
import json
import os
import re
from datetime import datetime, date, timedelta
from werkzeug.security import generate_password_hash, check_password_hash

# Industry structure paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEMPLATE_FOLDER = os.path.join(BASE_DIR, 'templates')
STATIC_FOLDER = os.path.join(BASE_DIR, 'static')
DATA_DIR = os.path.join(BASE_DIR, '..', 'data')

app = Flask(__name__, template_folder=TEMPLATE_FOLDER, static_folder=STATIC_FOLDER)
app.secret_key = 'secret_key_for_session'
USERS_FILE = os.path.join(DATA_DIR, 'users.json')
PROFILES_FILE = os.path.join(DATA_DIR, 'profiles.json')
ACTIVITIES_FILE = os.path.join(DATA_DIR, 'activities.json')

def is_valid_email(email):
    return re.match(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', email) is not None

def is_valid_username(username):
    return len(username) >= 3 and username.isalnum()

def is_valid_password(password):
    return len(password) >= 6 and any(c.isupper() for c in password) and any(c.isdigit() for c in password)

def load_json(file_path):
    os.makedirs(os.path.dirname(file_path), exist_ok=True)
    if os.path.exists(file_path):
        with open(file_path, 'r') as f:
            return json.load(f)
    return {} if 'users' in file_path else []

def save_json(file_path, data):
    os.makedirs(os.path.dirname(file_path), exist_ok=True)
    with open(file_path, 'w') as f:
        json.dump(data, f, indent=4)

def init_data():
    os.makedirs(DATA_DIR, exist_ok=True)
    users = load_json(USERS_FILE)
    if not users:
        save_json(USERS_FILE, {})
    profiles = load_json(PROFILES_FILE)
    if not profiles:
        save_json(PROFILES_FILE, [])
    activities = load_json(ACTIVITIES_FILE)
    if not activities:
        save_json(ACTIVITIES_FILE, [])

# Initialize data on import
init_data()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        if not is_valid_username(username):
            flash('Username must be at least 3 characters and alphanumeric.')
            return render_template('register.html')
        if not is_valid_email(email):
            flash('Invalid email format.')
            return render_template('register.html')
        if not is_valid_password(password):
            flash('Password must be at least 6 characters, include uppercase and digit.')
            return render_template('register.html')
        hashed_password = generate_password_hash(password)
        users = load_json(USERS_FILE)
        if any(u['username'] == username or u['email'] == email for u in users.values()):
            flash('Username or email already exists.')
            return render_template('register.html')
        user_id = max(users.keys(), default=0) + 1
        users[str(user_id)] = {'id': user_id, 'username': username, 'email': email, 'password': hashed_password}
        save_json(USERS_FILE, users)
        flash('Registration successful! Please login.')
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        if not is_valid_email(email):
            flash('Invalid email format.')
            return render_template('login.html')
        users = load_json(USERS_FILE)
        user = next((u for u in users.values() if u['email'] == email), None)
        if user and check_password_hash(user['password'], password):
            session['user_id'] = user['id']
            session['username'] = user['username']
            return redirect(url_for('dashboard'))
        flash('Invalid email or password.')
    return render_template('login.html')

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    profiles = load_json(PROFILES_FILE)
    profile = next((p for p in profiles if p['user_id'] == session['user_id']), None)
    return render_template('dashboard.html', profile=profile, username=session['username'])

@app.route('/profile', methods=['GET', 'POST'])
def profile():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    if request.method == 'POST':
        age = int(request.form['age'])
        gender = request.form['gender']
        height_cm = float(request.form['height'])
        current_weight = float(request.form['current_weight'])
        optimal_weight = float(request.form['optimal_weight'])
        mobile = request.form['mobile']
        profiles = load_json(PROFILES_FILE)
        existing = next((i for i, p in enumerate(profiles) if p['user_id'] == session['user_id']), None)
        new_profile = {
            'user_id': session['user_id'],
            'age': age,
            'gender': gender,
            'height': height_cm,
            'current_weight': current_weight,
            'optimal_weight': optimal_weight,
            'mobile': mobile
        }
        if existing is not None:
            profiles[existing] = new_profile
        else:
            profiles.append(new_profile)
        save_json(PROFILES_FILE, profiles)
        flash('Profile data saved. Calculating BMI...')
        return redirect(url_for('calculate_bmi'))
    profiles = load_json(PROFILES_FILE)
    profile = next((p for p in profiles if p['user_id'] == session['user_id']), None)
    return render_template('profile.html', profile=profile)

@app.route('/calculate_bmi')
def calculate_bmi():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    profiles = load_json(PROFILES_FILE)
    profile_idx = next((i for i, p in enumerate(profiles) if p['user_id'] == session['user_id']), None)
    if profile_idx is None:
        flash('Profile not found.')
        return redirect(url_for('profile'))
    profile = profiles[profile_idx]
    height_m = profile['height'] / 100
    bmi = profile['current_weight'] / (height_m ** 2)
    if bmi < 18.5:
        category = 'Underweight'
    elif bmi < 25:
        category = 'Near Optimal'
    elif bmi < 30:
        category = 'Overweight'
    else:
        category = 'Obese'
    profiles[profile_idx]['category'] = category
    save_json(PROFILES_FILE, profiles)
    flash(f'BMI calculated: {bmi:.2f} - {category}')
    return redirect(url_for('plans'))

@app.route('/plans')
def plans():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    profiles = load_json(PROFILES_FILE)
    profile = next((p for p in profiles if p['user_id'] == session['user_id']), None)
    if not profile or 'category' not in profile:
        flash('Please update profile first to see plans.')
        return redirect(url_for('profile'))
    category = profile['category']
    bmi = profile['current_weight'] / ((profile['height'] / 100) ** 2)
    plans = {
        'Underweight': [
            {'name': 'Weight Gain Program', 'desc': 'Build muscle with trainer guidance.', 'price': '$49/mo', 'tips': 'Focus on calorie surplus: 3x/week strength training (squats, deadlifts), protein-rich diet (eggs, nuts, dairy).',
             'offerings': ['Personal trainer sessions (3x/week)', 'Basic workout plans', 'Weekly progress tracking'],
             'expected_results': {'weekly': '0.5-1kg gain', 'monthly': '2-4kg muscle gain'}},
            {'name': 'Nutrition + Training', 'desc': 'Personal trainer + nutritionist for balanced gain.', 'price': '$79/mo', 'recommended': True, 'tips': 'Custom meal plans + progressive overload workouts; track weekly weight gain of 0.5kg.',
             'offerings': ['Dedicated trainer + nutritionist', 'Customized meal plans', 'Advanced tracking app access', 'Bi-weekly consultations'],
             'expected_results': {'weekly': '0.75-1.5kg gain', 'monthly': '3-6kg muscle gain'}}
        ],
        'Near Optimal': [
            {'name': 'Maintenance Program', 'desc': 'Weekly check-ins to stay optimal.', 'price': '$29/mo', 'tips': 'Balanced macros: 150min moderate cardio + strength 2x/week; maintain 2000-2500 cal daily.',
             'offerings': ['Weekly check-ins', 'Standard fitness routines', 'Basic nutrition advice'],
             'expected_results': {'weekly': 'Maintain weight', 'monthly': 'Improved energy & strength'}},
            {'name': 'Advanced Fitness', 'desc': 'Trainer sessions for peak performance.', 'price': '$59/mo', 'recommended': True, 'tips': 'HIIT + yoga; monitor body comp, adjust for activity level.',
             'offerings': ['Personal trainer (4x/month)', 'Performance metrics tracking', 'Yoga & HIIT classes', 'Monthly body comp scans'],
             'expected_results': {'weekly': 'Maintain + 5% strength boost', 'monthly': 'Optimal body comp'}}
        ],
        'Overweight': [
            {'name': 'Weight Loss Program', 'desc': 'Exercise-focused with personal trainer.', 'price': '$59/mo', 'tips': 'Cardio 4x/week (brisk walk/run) + resistance training; 500 cal deficit diet.',
             'offerings': ['Trainer-led cardio sessions', 'Resistance training plans', 'Weekly weigh-ins'],
             'expected_results': {'weekly': '0.5-1kg loss', 'monthly': '2-4kg fat loss'}},
            {'name': 'Exercise + Diet', 'desc': 'Personal trainer + nutritionist assigned.', 'price': '$89/mo', 'recommended': True, 'tips': 'Meal prep with veggies/protein; 45min sessions, aim 0.5-1kg loss/week.',
             'offerings': ['Trainer + nutritionist', 'Personalized diet plans', 'Exercise + meal tracking', 'Monthly health reviews'],
             'expected_results': {'weekly': '0.75-1.25kg loss', 'monthly': '3-5kg fat loss'}}
        ],
        'Obese': [
            {'name': 'Weight Loss Program', 'desc': 'Exercise-focused with personal trainer.', 'price': '$69/mo', 'tips': 'Low-impact: swimming/walking 5x/week, build to weights; consult doctor first.',
             'offerings': ['Supervised low-impact workouts', 'Gradual strength building', 'Weekly monitoring'],
             'expected_results': {'weekly': '0.5-1kg loss', 'monthly': '2-4kg fat loss'}},
            {'name': 'Exercise + Diet', 'desc': 'Personal trainer + nutritionist assigned.', 'price': '$99/mo', 'recommended': True, 'tips': 'Structured 1200-1800 cal diet + supervised workouts; target 1kg/week loss safely.',
             'offerings': ['Full trainer + nutritionist support', 'Custom low-cal meal plans', 'Supervised sessions', 'Bi-weekly medical check'],
             'expected_results': {'weekly': '0.75-1.5kg loss', 'monthly': '3-6kg fat loss'}}
        ]
    }
    category_plans = plans.get(category, [])
    return render_template('plans.html', profile=profile, category=category, plans=category_plans, bmi=bmi)

@app.route('/tracker', methods=['GET', 'POST'])
def tracker():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    if request.method == 'POST':
        log_date = request.form.get('date', date.today().isoformat())
        log_date_obj = datetime.fromisoformat(log_date).date()
        if log_date_obj > date.today():
            flash('Cannot log future dates!')
            return redirect(url_for('tracker'))
        steps = int(request.form.get('steps', 0))
        exercise_time = float(request.form.get('exercise_time', 0))
        yoga_time = float(request.form.get('yoga_time', 0))
        gym_sessions = int(request.form.get('gym_sessions', 0))
        water_intake = float(request.form.get('water_intake', 0))
        sleep_hours = float(request.form.get('sleep_hours', 0))
        notes = request.form.get('notes', '')
        activities = load_json(ACTIVITIES_FILE)
        # Update or add entry for selected date
        existing = next((i for i, a in enumerate(activities) if a['user_id'] == session['user_id'] and a['date'] == log_date), None)
        entry = {
            'user_id': session['user_id'],
            'date': log_date,
            'steps': steps,
            'exercise_time': exercise_time,
            'yoga_time': yoga_time,
            'gym_sessions': gym_sessions,
            'water_intake': water_intake,
            'sleep_hours': sleep_hours,
            'notes': notes
        }
        if existing is not None:
            activities[existing] = entry
        else:
            activities.append(entry)
        save_json(ACTIVITIES_FILE, activities)
        flash(f'Activity logged for {log_date}!')
        return redirect(url_for('tracker'))
    # GET: show form + history + weekly summary
    activities = load_json(ACTIVITIES_FILE)
    user_activities = [a for a in activities if a['user_id'] == session['user_id']]
    user_activities.sort(key=lambda x: x['date'], reverse=True)
    # Simple overall stats
    total_steps = sum(a.get('steps', 0) for a in user_activities)
    avg_steps = round(total_steps / len(user_activities)) if user_activities else 0
    # Weekly summary (last 7 days)
    today = date.today()
    week_ago = today - timedelta(days=7)
    weekly_acts = [a for a in user_activities if datetime.fromisoformat(a['date']).date() >= week_ago]
    weekly_steps = sum(a.get('steps', 0) for a in weekly_acts)
    weekly_exercise = sum(a.get('exercise_time', 0) for a in weekly_acts)
    weekly_yoga = sum(a.get('yoga_time', 0) for a in weekly_acts)
    weekly_gym = sum(a.get('gym_sessions', 0) for a in weekly_acts)
    weekly_water = sum(a.get('water_intake', 0) for a in weekly_acts)
    weekly_sleep = sum(a.get('sleep_hours', 0) for a in weekly_acts) / max(len(weekly_acts), 1)
    # Flags & suggestions (example quotas: 10k steps/day, 30min exercise, etc.)
    flags = []
    suggestions = []
    if len(weekly_acts) > 0:
        avg_week_steps = weekly_steps / len(weekly_acts)
        if avg_week_steps < 7000:
            flags.append('Steps lagging')
            suggestions.append('Aim for 10k steps daily - try evening walks.')
        if weekly_exercise / len(weekly_acts) < 20:
            flags.append('Exercise time low')
            suggestions.append('Schedule 30min daily cardio or yoga.')
        if weekly_sleep < 7:
            flags.append('Sleep insufficient')
            suggestions.append('Prioritize 7-9hrs sleep for recovery.')
    # Motivational
    motivations = [
        "Great effort! Consistency is key to progress.",
        "You're building healthy habits - keep going!",
        "Small daily wins lead to big transformations."
    ]
    motivation = motivations[len(weekly_acts) % len(motivations)]
    today_date = date.today().isoformat()
    return render_template('tracker.html', activities=user_activities, avg_steps=avg_steps,
                           weekly_steps=weekly_steps, weekly_exercise=weekly_exercise,
                           weekly_yoga=weekly_yoga, weekly_gym=weekly_gym,
                           weekly_water=weekly_water, weekly_sleep=round(weekly_sleep, 1),
                           flags=flags, suggestions=suggestions, motivation=motivation,
                           today_date=today_date)

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(debug=True)
