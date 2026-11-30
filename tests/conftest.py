"""
Shared pytest fixtures for FoodRescue tests.
"""
import pytest
from datetime import datetime, timedelta
from app import create_app, db
from app.models import User, Organization, Donation, DonationRequest


@pytest.fixture(scope="session")
def app():
    test_app = create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "WTF_CSRF_ENABLED": False,
        "SECRET_KEY": "test-secret",
        "SERVER_NAME": "localhost",
    })
    with test_app.app_context():
        db.create_all()
        _seed(test_app)
        yield test_app
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def runner(app):
    return app.test_cli_runner()


def _seed(app):
    admin = User(name="Admin", email="admin@test.com", role="admin", city="Mumbai", is_verified=True)
    admin.set_password("Admin@123")

    donor = User(name="Test Donor", email="donor@test.com", role="donor", city="Mumbai", is_verified=True)
    donor.set_password("Donor@123")

    ngo = User(name="Test NGO", email="ngo@test.com", role="ngo", city="Mumbai", is_verified=True)
    ngo.set_password("NGO@1234")

    db.session.add_all([admin, donor, ngo])
    db.session.flush()

    db.session.add_all([
        Organization(user_id=admin.id, org_name="Admin Org", org_type="Platform", is_verified=True),
        Organization(user_id=donor.id, org_name="Test Restaurant", org_type="Restaurant", is_verified=True),
        Organization(user_id=ngo.id, org_name="Test NGO Org", org_type="NGO", capacity=100, is_verified=True),
    ])

    now = datetime.utcnow()
    donation = Donation(
        donor_id=donor.id,
        food_name="Test Biryani",
        category="Cooked",
        quantity_kg=10.0,
        meal_portions=40,
        preparation_time=now - timedelta(hours=1),
        pickup_deadline=now + timedelta(hours=8),
        pickup_location="123 Test Street",
        city="Mumbai",
        allergens="None",
        status="available",
    )
    db.session.add(donation)
    db.session.commit()
