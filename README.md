# FoodRescue – AI-Powered Food Redistribution Platform

FoodRescue connects food donors (restaurants, hotels, supermarkets, event organizers, individuals) with NGOs and food distribution organizations to reduce food waste.

## Features
- Role-based authentication (Donor, NGO, Admin)
- Donor dashboard: post surplus food donations with allergen info, pickup deadline, meal portions
- NGO dashboard: browse, search, filter, and request available donations
- Smart matching engine: ranks NGOs by proximity, capacity, and urgency
- Admin dashboard: manage users, verify NGOs, monitor platform activity
- Analytics: charts and statistics for donations, pickups, and completion rates

## Tech Stack
- **Backend**: Python Flask, Flask-Login, Flask-WTF, Flask-SQLAlchemy
- **Database**: SQLite
- **Frontend**: HTML5, CSS3, Bootstrap 5, Chart.js

## Installation

### Prerequisites
- Python 3.10+

### Steps

```bash
# 1. Clone or download the repository
cd foodrescue

# 2. Create a virtual environment
python -m venv venv

# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Set a strong, deployment-specific session secret
export SECRET_KEY="$(python -c 'import secrets; print(secrets.token_hex(32))')"

# 5. Initialize the database with sample data
python init_db.py

# 6. Run the application
python run.py
```

Open your browser at **http://127.0.0.1:5000**

## Demo Accounts

| Role  | Email                    | Password   |
|-------|--------------------------|------------|
| Admin | admin@foodrescue.org     | Admin@123  |
| Donor | donor@greenbistro.com    | Donor@123  |
| NGO   | contact@hopefoundation.org | NGO@1234 |

## Running Tests

```bash
pytest tests/ -v
```

## Project Structure

```
foodrescue/
├── app/
│   ├── __init__.py          # App factory
│   ├── models.py            # Database models
│   ├── blueprints/          # Route blueprints
│   │   ├── auth.py
│   │   ├── donor.py
│   │   ├── ngo.py
│   │   ├── admin.py
│   │   └── main.py
│   ├── matching.py          # Smart matching engine
│   ├── templates/           # Jinja2 HTML templates
│   └── static/              # CSS, JS assets
├── tests/                   # Automated tests
├── init_db.py               # DB init + sample data
├── run.py                   # Entry point
└── requirements.txt
```

## Food Safety Disclaimer
FoodRescue is a logistics and coordination platform. Food safety verification is the sole responsibility of authorized donors and recipient organizations. This application does not certify food as safe for consumption.
