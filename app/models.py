from datetime import datetime
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from . import db


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), nullable=False)  # donor | ngo | admin
    phone = db.Column(db.String(20))
    address = db.Column(db.String(255))
    city = db.Column(db.String(80))
    is_active = db.Column(db.Boolean, default=True)
    is_verified = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships
    organization = db.relationship("Organization", back_populates="user", uselist=False, cascade="all, delete-orphan")
    donations = db.relationship("Donation", back_populates="donor", cascade="all, delete-orphan")
    requests = db.relationship("DonationRequest", back_populates="ngo_user", cascade="all, delete-orphan")

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f"<User {self.email} [{self.role}]>"


class Organization(db.Model):
    __tablename__ = "organizations"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    org_name = db.Column(db.String(150), nullable=False)
    org_type = db.Column(db.String(80))          # Restaurant | Hotel | NGO | Supermarket etc.
    registration_number = db.Column(db.String(80))
    capacity = db.Column(db.Integer, default=0)   # meals NGO can handle per day
    is_verified = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    user = db.relationship("User", back_populates="organization")

    def __repr__(self):
        return f"<Organization {self.org_name}>"


class Donation(db.Model):
    __tablename__ = "donations"

    id = db.Column(db.Integer, primary_key=True)
    donor_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    food_name = db.Column(db.String(150), nullable=False)
    category = db.Column(db.String(80), nullable=False)   # Cooked | Raw | Packaged | Bakery | Beverages
    quantity_kg = db.Column(db.Float, nullable=False)
    meal_portions = db.Column(db.Integer, nullable=False)
    preparation_time = db.Column(db.DateTime, nullable=False)
    pickup_deadline = db.Column(db.DateTime, nullable=False)
    pickup_location = db.Column(db.String(255), nullable=False)
    city = db.Column(db.String(80), nullable=False)
    allergens = db.Column(db.String(255), default="None")
    description = db.Column(db.Text)
    status = db.Column(db.String(30), default="available")  # available | requested | completed | expired | cancelled
    is_urgent = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    donor = db.relationship("User", back_populates="donations")
    requests = db.relationship("DonationRequest", back_populates="donation", cascade="all, delete-orphan")
    status_history = db.relationship("DonationStatusHistory", back_populates="donation", cascade="all, delete-orphan")

    @property
    def is_expired(self):
        return datetime.utcnow() > self.pickup_deadline

    @property
    def is_safe_to_display(self):
        return not self.is_expired and self.status == "available"

    def __repr__(self):
        return f"<Donation {self.food_name} [{self.status}]>"


class DonationRequest(db.Model):
    __tablename__ = "donation_requests"

    id = db.Column(db.Integer, primary_key=True)
    donation_id = db.Column(db.Integer, db.ForeignKey("donations.id"), nullable=False)
    ngo_user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    status = db.Column(db.String(30), default="pending")   # pending | approved | rejected | completed | cancelled
    message = db.Column(db.Text)
    pickup_confirmed_at = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    donation = db.relationship("Donation", back_populates="requests")
    ngo_user = db.relationship("User", back_populates="requests")

    def __repr__(self):
        return f"<DonationRequest donation={self.donation_id} ngo={self.ngo_user_id} [{self.status}]>"


class DonationStatusHistory(db.Model):
    __tablename__ = "donation_status_history"

    id = db.Column(db.Integer, primary_key=True)
    donation_id = db.Column(db.Integer, db.ForeignKey("donations.id"), nullable=False)
    changed_by_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    old_status = db.Column(db.String(30))
    new_status = db.Column(db.String(30))
    note = db.Column(db.Text)
    changed_at = db.Column(db.DateTime, default=datetime.utcnow)

    donation = db.relationship("Donation", back_populates="status_history")

    def __repr__(self):
        return f"<StatusHistory donation={self.donation_id} {self.old_status}->{self.new_status}>"


class ReportedIssue(db.Model):
    __tablename__ = "reported_issues"

    id = db.Column(db.Integer, primary_key=True)
    reporter_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    subject = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(30), default="open")   # open | in_review | resolved | closed
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    resolved_at = db.Column(db.DateTime)

    reporter = db.relationship("User", foreign_keys=[reporter_id])

    def __repr__(self):
        return f"<Issue {self.subject} [{self.status}]>"
