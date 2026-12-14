"""
Tests for authentication workflows: register, login, logout, role guards.
"""


def login(client, email, password):
    return client.post("/auth/login", data={"email": email, "password": password}, follow_redirects=True)


def logout(client):
    return client.get("/auth/logout", follow_redirects=True)


class TestLogin:
    def test_login_page_loads(self, client):
        logout(client)
        resp = client.get("/auth/login")
        assert resp.status_code == 200
        assert b"Sign In" in resp.data

    def test_login_rejects_external_next_redirect(self, client):
        logout(client)
        resp = client.post(
            "/auth/login?next=https://evil.example/phishing",
            data={"email": "donor@test.com", "password": "Donor@123"},
        )
        assert resp.status_code == 302
        assert resp.headers["Location"].startswith("/donor/dashboard")

    def test_login_allows_relative_next_redirect(self, client):
        logout(client)
        resp = client.post(
            "/auth/login?next=/donor/add",
            data={"email": "donor@test.com", "password": "Donor@123"},
        )
        assert resp.status_code == 302
        assert resp.headers["Location"] == "/donor/add"

    def test_login_valid_donor(self, client):
        logout(client)
        resp = login(client, "donor@test.com", "Donor@123")
        assert resp.status_code == 200
        assert b"Welcome back" in resp.data or b"My Donations" in resp.data
        logout(client)

    def test_login_invalid_password(self, client):
        logout(client)
        resp = login(client, "donor@test.com", "wrongpassword")
        assert b"Invalid email or password" in resp.data

    def test_login_nonexistent_user(self, client):
        logout(client)
        resp = login(client, "nobody@test.com", "whatever")
        assert b"Invalid email or password" in resp.data

    def test_logout(self, client):
        login(client, "donor@test.com", "Donor@123")
        resp = logout(client)
        assert b"signed out" in resp.data or b"Sign In" in resp.data


class TestRegister:
    def test_register_page_loads(self, client):
        logout(client)
        resp = client.get("/auth/register")
        assert resp.status_code == 200
        assert b"Create Your Account" in resp.data

    def test_register_donor(self, client):
        logout(client)
        resp = client.post("/auth/register", data={
            "name": "New Donor",
            "email": "newdonor@test.com",
            "password": "Pass@1234",
            "confirm_password": "Pass@1234",
            "role": "donor",
            "city": "Delhi",
        }, follow_redirects=True)
        assert resp.status_code == 200
        assert b"created" in resp.data.lower() or b"Sign In" in resp.data

    def test_register_duplicate_email(self, client):
        logout(client)
        # First registration
        client.post("/auth/register", data={
            "name": "Dup User",
            "email": "dup@test.com",
            "password": "Pass@1234",
            "confirm_password": "Pass@1234",
            "role": "donor",
            "city": "Delhi",
        }, follow_redirects=True)
        # Second with same email
        resp = client.post("/auth/register", data={
            "name": "Dup User 2",
            "email": "dup@test.com",
            "password": "Pass@1234",
            "confirm_password": "Pass@1234",
            "role": "donor",
            "city": "Delhi",
        }, follow_redirects=True)
        assert b"already exists" in resp.data


class TestRoleGuards:
    def test_donor_dashboard_requires_login(self, client):
        logout(client)
        resp = client.get("/donor/dashboard", follow_redirects=True)
        assert b"Sign In" in resp.data or b"log in" in resp.data.lower()

    def test_ngo_cannot_access_donor_dashboard(self, client):
        logout(client)
        login(client, "ngo@test.com", "NGO@1234")
        resp = client.get("/donor/dashboard")
        assert resp.status_code == 403
        logout(client)

    def test_donor_cannot_access_admin_dashboard(self, client):
        logout(client)
        login(client, "donor@test.com", "Donor@123")
        resp = client.get("/admin/dashboard")
        assert resp.status_code == 403
        logout(client)
