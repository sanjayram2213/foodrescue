"""
init_db.py – Initialize the FoodRescue database and populate sample data.
Run once before starting the app: python init_db.py
"""
import sys
import os
from datetime import datetime, timedelta

# Ensure app package is importable
sys.path.insert(0, os.path.dirname(__file__))

from app import create_app, db
from app.models import User, Organization, Donation, DonationRequest, DonationStatusHistory, ReportedIssue

app = create_app()

with app.app_context():
    db.drop_all()
    db.create_all()
    print("Tables created.")

    # ── Admin ─────────────────────────────────────────────────────────────
    admin = User(name="FoodRescue Admin", email="admin@foodrescue.org",
                 role="admin", city="Mumbai", is_verified=True)
    admin.set_password("Admin@123")
    db.session.add(admin)

    # ── Donors ────────────────────────────────────────────────────────────
    donor1 = User(name="Green Bistro Restaurant", email="donor@greenbistro.com",
                  role="donor", city="Mumbai", phone="9876543210",
                  address="45 Marine Drive, Mumbai", is_verified=True)
    donor1.set_password("Donor@123")

    donor2 = User(name="Sunrise Hotel", email="contact@sunrisehotel.com",
                  role="donor", city="Delhi", phone="9123456780",
                  address="12 Connaught Place, Delhi", is_verified=True)
    donor2.set_password("Donor@123")

    donor3 = User(name="FreshMart Supermarket", email="surplus@freshmart.com",
                  role="donor", city="Bangalore", phone="9988776655",
                  address="88 MG Road, Bangalore", is_verified=True)
    donor3.set_password("Donor@123")

    db.session.add_all([donor1, donor2, donor3])

    # ── NGOs ──────────────────────────────────────────────────────────────
    ngo1 = User(name="Hope Foundation", email="contact@hopefoundation.org",
                role="ngo", city="Mumbai", phone="9000011111",
                address="23 Dharavi, Mumbai", is_verified=True)
    ngo1.set_password("NGO@1234")

    ngo2 = User(name="Delhi Hunger Project", email="info@delhihunger.org",
                role="ngo", city="Delhi", phone="9222233333",
                address="5 Lajpat Nagar, Delhi", is_verified=True)
    ngo2.set_password("NGO@1234")

    ngo3 = User(name="Bangalore Food Bank", email="hello@bangalorefoodbank.org",
                role="ngo", city="Bangalore", phone="9444455555",
                address="10 Jayanagar, Bangalore", is_verified=False)
    ngo3.set_password("NGO@1234")

    db.session.add_all([ngo1, ngo2, ngo3])
    db.session.flush()

    # ── Organizations ─────────────────────────────────────────────────────
    orgs = [
        Organization(user_id=admin.id, org_name="FoodRescue Platform", org_type="Platform", is_verified=True),
        Organization(user_id=donor1.id, org_name="Green Bistro", org_type="Restaurant", is_verified=True),
        Organization(user_id=donor2.id, org_name="Sunrise Hotel", org_type="Hotel", is_verified=True),
        Organization(user_id=donor3.id, org_name="FreshMart", org_type="Supermarket", is_verified=True),
        Organization(user_id=ngo1.id, org_name="Hope Foundation", org_type="NGO", capacity=200, is_verified=True),
        Organization(user_id=ngo2.id, org_name="Delhi Hunger Project", org_type="NGO", capacity=150, is_verified=True),
        Organization(user_id=ngo3.id, org_name="Bangalore Food Bank", org_type="NGO", capacity=100, is_verified=False),
    ]
    db.session.add_all(orgs)
    db.session.flush()

    # ── Donations ─────────────────────────────────────────────────────────
    now = datetime.utcnow()

    donations_data = [
        dict(donor_id=donor1.id, food_name="Vegetable Biryani", category="Cooked",
             quantity_kg=25.0, meal_portions=80, allergens="Nuts",
             preparation_time=now - timedelta(hours=2),
             pickup_deadline=now + timedelta(hours=4),
             pickup_location="45 Marine Drive, Mumbai", city="Mumbai",
             description="Freshly prepared vegetable biryani from today's lunch.", is_urgent=True, status="available"),

        dict(donor_id=donor1.id, food_name="Paneer Butter Masala", category="Cooked",
             quantity_kg=10.0, meal_portions=35, allergens="Dairy",
             preparation_time=now - timedelta(hours=1),
             pickup_deadline=now + timedelta(hours=6),
             pickup_location="45 Marine Drive, Mumbai", city="Mumbai",
             description="Surplus dinner preparation.", is_urgent=False, status="available"),

        dict(donor_id=donor2.id, food_name="Assorted Sandwiches", category="Packaged",
             quantity_kg=8.0, meal_portions=50, allergens="Gluten, Dairy",
             preparation_time=now - timedelta(hours=3),
             pickup_deadline=now + timedelta(hours=5),
             pickup_location="12 Connaught Place, Delhi", city="Delhi",
             description="Freshly wrapped sandwiches from buffet.", is_urgent=True, status="available"),

        dict(donor_id=donor2.id, food_name="Dal Makhani & Rice", category="Cooked",
             quantity_kg=30.0, meal_portions=100, allergens="Dairy",
             preparation_time=now - timedelta(hours=4),
             pickup_deadline=now + timedelta(hours=8),
             pickup_location="12 Connaught Place, Delhi", city="Delhi",
             description="Leftover from banquet event.", is_urgent=False, status="requested"),

        dict(donor_id=donor3.id, food_name="Fresh Fruits Basket", category="Produce",
             quantity_kg=20.0, meal_portions=60, allergens="None",
             preparation_time=now - timedelta(hours=1),
             pickup_deadline=now + timedelta(hours=24),
             pickup_location="88 MG Road, Bangalore", city="Bangalore",
             description="Unsold fruits approaching best-before date.", is_urgent=False, status="available"),

        dict(donor_id=donor3.id, food_name="Whole Wheat Bread Loaves", category="Bakery",
             quantity_kg=15.0, meal_portions=45, allergens="Gluten",
             preparation_time=now - timedelta(hours=5),
             pickup_deadline=now + timedelta(hours=10),
             pickup_location="88 MG Road, Bangalore", city="Bangalore",
             description="End-of-day surplus from in-store bakery.", is_urgent=False, status="completed"),

        dict(donor_id=donor1.id, food_name="Chicken Curry", category="Cooked",
             quantity_kg=12.0, meal_portions=40, allergens="None",
             preparation_time=now - timedelta(days=2),
             pickup_deadline=now - timedelta(days=1),
             pickup_location="45 Marine Drive, Mumbai", city="Mumbai",
             description="Yesterday's dinner surplus.", is_urgent=False, status="expired"),
    ]

    donation_objs = []
    for d in donations_data:
        obj = Donation(**d)
        db.session.add(obj)
        donation_objs.append(obj)
    db.session.flush()

    # ── Requests ──────────────────────────────────────────────────────────
    # ngo1 requests donation[3] (dal makhani, status=requested)
    req1 = DonationRequest(donation_id=donation_objs[3].id, ngo_user_id=ngo1.id,
                           status="approved", message="We can collect within 2 hours.")
    # ngo2 requests donation[3] but got rejected
    req2 = DonationRequest(donation_id=donation_objs[3].id, ngo_user_id=ngo2.id,
                           status="rejected", message="We have capacity for 100 meals.")
    # ngo2 requested bread (completed)
    req3 = DonationRequest(donation_id=donation_objs[5].id, ngo_user_id=ngo2.id,
                           status="completed", message="Will pick up at 6 PM.",
                           pickup_confirmed_at=now - timedelta(hours=2))
    db.session.add_all([req1, req2, req3])

    # ── Status History ─────────────────────────────────────────────────────
    history = [
        DonationStatusHistory(donation_id=donation_objs[3].id, changed_by_id=donor2.id,
                              old_status="available", new_status="requested",
                              note="Approved for Hope Foundation"),
        DonationStatusHistory(donation_id=donation_objs[5].id, changed_by_id=donor3.id,
                              old_status="requested", new_status="completed",
                              note="Marked complete by donor"),
        DonationStatusHistory(donation_id=donation_objs[6].id, changed_by_id=None,
                              old_status="available", new_status="expired",
                              note="Auto-expired by system"),
    ]
    db.session.add_all(history)

    # ── Reported Issue ─────────────────────────────────────────────────────
    issue = ReportedIssue(reporter_id=ngo1.id,
                          subject="Donor contact number unreachable",
                          description="Tried calling the donor at Green Bistro but the number listed was unreachable. Missed pickup.",
                          status="open")
    db.session.add(issue)

    db.session.commit()
    print("Sample data inserted successfully.")
    print("\nDemo accounts:")
    print("  Admin : admin@foodrescue.org  / Admin@123")
    print("  Donor : donor@greenbistro.com / Donor@123")
    print("  NGO   : contact@hopefoundation.org / NGO@1234")
    print("\nRun: python run.py")
