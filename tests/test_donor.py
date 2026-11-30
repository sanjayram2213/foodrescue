"""
Tests for donor workflows: post donation, view donation, cancel.
"""
from datetime import datetime, timedelta


def login_donor(client):
    client.get("/auth/logout", follow_redirects=True)
    client.post("/auth/login", data={"email": "donor@test.com", "password": "Donor@123"}, follow_redirects=True)


def logout(client):
    client.get("/auth/logout", follow_redirects=True)


class TestDonorDashboard:
    def test_dashboard_loads(self, client):
        login_donor(client)
        resp = client.get("/donor/dashboard")
        assert resp.status_code == 200
        assert b"My Donations" in resp.data
        logout(client)

    def test_add_donation_page_loads(self, client):
        login_donor(client)
        resp = client.get("/donor/add")
        assert resp.status_code == 200
        assert b"Post a Food Donation" in resp.data
        logout(client)

    def test_add_donation_post(self, client):
        login_donor(client)
        now = datetime.utcnow()
        resp = client.post("/donor/add", data={
            "food_name": "Test Pasta",
            "category": "Cooked",
            "quantity_kg": "5.0",
            "meal_portions": "20",
            "preparation_time": (now - timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M"),
            "pickup_deadline": (now + timedelta(hours=6)).strftime("%Y-%m-%dT%H:%M"),
            "pickup_location": "10 Test Lane",
            "city": "Mumbai",
            "allergens": "Gluten",
            "is_urgent": "",
        }, follow_redirects=True)
        assert resp.status_code == 200
        assert b"successfully" in resp.data or b"My Donations" in resp.data
        logout(client)

    def test_view_donation(self, client):
        login_donor(client)
        # The seeded donation is ID 1
        resp = client.get("/donor/donation/1")
        assert resp.status_code == 200
        assert b"Test Biryani" in resp.data
        logout(client)

    def test_cancel_donation(self, client):
        login_donor(client)
        # Add a donation to cancel
        now = datetime.utcnow()
        client.post("/donor/add", data={
            "food_name": "To Cancel",
            "category": "Cooked",
            "quantity_kg": "2.0",
            "meal_portions": "10",
            "preparation_time": (now - timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M"),
            "pickup_deadline": (now + timedelta(hours=4)).strftime("%Y-%m-%dT%H:%M"),
            "pickup_location": "10 Test Lane",
            "city": "Mumbai",
            "allergens": "None",
        }, follow_redirects=True)
        from app.models import Donation
        d = Donation.query.filter_by(food_name="To Cancel").first()
        assert d is not None
        resp = client.post(f"/donor/donation/{d.id}/cancel", follow_redirects=True)
        assert resp.status_code == 200
        logout(client)
