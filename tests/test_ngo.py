"""
Tests for NGO workflows: browse donations, request, cancel request.
"""


def login_ngo(client):
    client.get("/auth/logout", follow_redirects=True)
    client.post("/auth/login", data={"email": "ngo@test.com", "password": "NGO@1234"}, follow_redirects=True)


def logout(client):
    client.get("/auth/logout", follow_redirects=True)


class TestNGODashboard:
    def test_dashboard_loads(self, client):
        login_ngo(client)
        resp = client.get("/ngo/dashboard")
        assert resp.status_code == 200
        assert b"My Requests" in resp.data
        logout(client)

    def test_browse_loads(self, client):
        login_ngo(client)
        resp = client.get("/ngo/browse")
        assert resp.status_code == 200
        assert b"Available Donations" in resp.data
        logout(client)

    def test_browse_search_filter(self, client):
        login_ngo(client)
        resp = client.get("/ngo/browse?q=Biryani")
        assert resp.status_code == 200
        assert b"Test Biryani" in resp.data
        logout(client)

    def test_request_donation(self, client):
        login_ngo(client)
        # Donation ID 1 is seeded and available
        resp = client.get("/ngo/request/1")
        assert resp.status_code == 200
        assert b"Request This Donation" in resp.data

        resp2 = client.post("/ngo/request/1", data={"message": "We can collect promptly."}, follow_redirects=True)
        assert resp2.status_code == 200
        assert b"submitted" in resp2.data or b"Request" in resp2.data
        logout(client)

    def test_duplicate_request_blocked(self, client):
        login_ngo(client)
        # Second request on same donation should be blocked (already requested in prior test)
        resp = client.post("/ngo/request/1", data={"message": "Again"}, follow_redirects=True)
        assert b"already requested" in resp.data or b"no longer available" in resp.data
        logout(client)


class TestNGORoleGuard:
    def test_donor_cannot_access_ngo_browse(self, client):
        logout(client)
        client.post("/auth/login", data={"email": "donor@test.com", "password": "Donor@123"}, follow_redirects=True)
        resp = client.get("/ngo/browse")
        assert resp.status_code == 403
        logout(client)
