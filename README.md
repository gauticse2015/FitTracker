# Lite Health Tracker

A simple, lite web-based health tracker system built with Python + Flask. Features user auth, profile/BMI calc, membership plans, and daily activity tracking.

## Features
- User registration/login (email/password validated)
- Profile management (age, gender, height in cm, weights, mobile) + auto BMI/category
- Tailored membership plans (offerings, expected results, comparison table)
- Daily activity tracker (steps, exercise/yoga/gym, water/sleep; past-date logging, weekly summary with flags/suggestions/motivation)
- Modern Bootstrap UI (responsive, health-themed)
- JSON-based persistence (no external DB)

## Folder Structure
```
zed-base/
├── src/
│   └── health_tracker/
│       ├── __init__.py
│       ├── app.py          # Main Flask app/routes
│       ├── templates/      # All HTML templates
│       └── static/
│           └── css/
│               └── style.css
├── data/                   # Runtime JSON storage (users.json, profiles.json, activities.json)
├── run.py                  # Entry point to run app
├── requirements.txt        # Dependencies
└── README.md
```

## Installation
1. Clone/setup project.
2. Create virtual env: `python -m venv venv`
3. Activate: `source venv/bin/activate` (Linux/Mac) or `venv\Scripts\activate` (Win)
4. Install: `pip install -r requirements.txt`

## Run the Application
```bash
python run.py
```
- Access: http://127.0.0.1:5000
- Data auto-created in `./data/`
- Debug mode on for dev.

## Future Plans
- Add user dashboards with charts (e.g. via Chart.js for progress viz)
- Integrate real auth (JWT, OAuth)
- Mobile responsiveness + PWA
- Backend API for mobile apps
- ML-based personalized plans/BMI predictions
- Deploy to Heroku/AWS with PostgreSQL
- More trackers (nutrition, mood)
