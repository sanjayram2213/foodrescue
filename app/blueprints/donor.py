from datetime import datetime
from flask import Blueprint, render_template, redirect, url_for, flash, request, abort
from flask_login import login_required, current_user
from flask_wtf import FlaskForm
from wtforms import StringField, FloatField, IntegerField, SelectField, TextAreaField, DateTimeLocalField, BooleanField, SubmitField
from wtforms.validators import DataRequired, Length, NumberRange, Optional
from .. import db
from ..models import Donation, DonationRequest, DonationStatusHistory
from ..matching import rank_ngos_for_donation

donor_bp = Blueprint("donor", __name__)

CATEGORIES = [
    ("Cooked", "Cooked Food"),
    ("Raw", "Raw / Uncooked Ingredients"),
    ("Packaged", "Packaged / Sealed"),
    ("Bakery", "Bakery & Pastries"),
    ("Beverages", "Beverages"),
    ("Dairy", "Dairy Products"),
    ("Produce", "Fresh Produce / Fruits & Vegetables"),
    ("Other", "Other"),
]


class DonationForm(FlaskForm):
    food_name = StringField("Food Name", validators=[DataRequired(), Length(max=150)])
    category = SelectField("Category", choices=CATEGORIES, validators=[DataRequired()])
    quantity_kg = FloatField("Quantity (kg)", validators=[DataRequired(), NumberRange(min=0.1)])
    meal_portions = IntegerField("Estimated Meal Portions", validators=[DataRequired(), NumberRange(min=1)])
    preparation_time = DateTimeLocalField("Preparation Date & Time", format="%Y-%m-%dT%H:%M", validators=[DataRequired()])
    pickup_deadline = DateTimeLocalField("Pickup Deadline", format="%Y-%m-%dT%H:%M", validators=[DataRequired()])
    pickup_location = StringField("Pickup Location / Address", validators=[DataRequired(), Length(max=255)])
    city = StringField("City", validators=[DataRequired(), Length(max=80)])
    allergens = StringField("Allergens (comma separated, or 'None')", validators=[Optional(), Length(max=255)])
    description = TextAreaField("Additional Notes", validators=[Optional(), Length(max=1000)])
    is_urgent = BooleanField("Mark as Urgent")
    submit = SubmitField("Post Donation")


def _donor_required(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != "donor":
            abort(403)
        return f(*args, **kwargs)
    return decorated


@donor_bp.route("/dashboard")
@login_required
@_donor_required
def dashboard():
    donations = (
        Donation.query
        .filter_by(donor_id=current_user.id)
        .order_by(Donation.created_at.desc())
        .all()
    )
    # auto-mark expired donations
    now = datetime.utcnow()
    changed = False
    for d in donations:
        if d.status == "available" and now > d.pickup_deadline:
            _change_status(d, "expired", current_user.id, "Auto-expired by system")
            changed = True
    if changed:
        db.session.commit()

    stats = {
        "total": len(donations),
        "available": sum(1 for d in donations if d.status == "available"),
        "completed": sum(1 for d in donations if d.status == "completed"),
        "pending_requests": DonationRequest.query.join(Donation)
            .filter(Donation.donor_id == current_user.id, DonationRequest.status == "pending")
            .count(),
    }
    return render_template("donor/dashboard.html", donations=donations, stats=stats)


@donor_bp.route("/add", methods=["GET", "POST"])
@login_required
@_donor_required
def add_donation():
    form = DonationForm()
    if form.validate_on_submit():
        donation = Donation(
            donor_id=current_user.id,
            food_name=form.food_name.data.strip(),
            category=form.category.data,
            quantity_kg=form.quantity_kg.data,
            meal_portions=form.meal_portions.data,
            preparation_time=form.preparation_time.data,
            pickup_deadline=form.pickup_deadline.data,
            pickup_location=form.pickup_location.data.strip(),
            city=form.city.data.strip(),
            allergens=form.allergens.data or "None",
            description=form.description.data,
            is_urgent=form.is_urgent.data,
        )
        db.session.add(donation)
        db.session.commit()
        flash("Donation posted successfully!", "success")
        return redirect(url_for("donor.dashboard"))
    return render_template("donor/add_donation.html", form=form)


@donor_bp.route("/donation/<int:donation_id>")
@login_required
@_donor_required
def view_donation(donation_id):
    donation = Donation.query.get_or_404(donation_id)
    if donation.donor_id != current_user.id:
        abort(403)
    matches = []
    if donation.status == "available" and not donation.is_expired:
        matches = rank_ngos_for_donation(donation)
    requests = DonationRequest.query.filter_by(donation_id=donation_id).all()
    history = DonationStatusHistory.query.filter_by(donation_id=donation_id).order_by(DonationStatusHistory.changed_at).all()
    return render_template("donor/view_donation.html", donation=donation, matches=matches, requests=requests, history=history)


@donor_bp.route("/donation/<int:donation_id>/approve/<int:request_id>", methods=["POST"])
@login_required
@_donor_required
def approve_request(donation_id, request_id):
    donation = Donation.query.get_or_404(donation_id)
    if donation.donor_id != current_user.id:
        abort(403)
    req = DonationRequest.query.get_or_404(request_id)
    if req.donation_id != donation_id:
        abort(400)
    # reject other pending requests
    for r in donation.requests:
        if r.id != req.id and r.status == "pending":
            r.status = "rejected"
    req.status = "approved"
    _change_status(donation, "requested", current_user.id, f"Approved for NGO: {req.ngo_user.name}")
    db.session.commit()
    flash("Request approved. The NGO has been notified.", "success")
    return redirect(url_for("donor.view_donation", donation_id=donation_id))


@donor_bp.route("/donation/<int:donation_id>/complete", methods=["POST"])
@login_required
@_donor_required
def mark_complete(donation_id):
    donation = Donation.query.get_or_404(donation_id)
    if donation.donor_id != current_user.id:
        abort(403)
    _change_status(donation, "completed", current_user.id, "Marked complete by donor")
    approved_req = next((r for r in donation.requests if r.status == "approved"), None)
    if approved_req:
        approved_req.status = "completed"
        approved_req.pickup_confirmed_at = datetime.utcnow()
    db.session.commit()
    flash("Donation marked as completed!", "success")
    return redirect(url_for("donor.dashboard"))


@donor_bp.route("/donation/<int:donation_id>/cancel", methods=["POST"])
@login_required
@_donor_required
def cancel_donation(donation_id):
    donation = Donation.query.get_or_404(donation_id)
    if donation.donor_id != current_user.id:
        abort(403)
    _change_status(donation, "cancelled", current_user.id, "Cancelled by donor")
    db.session.commit()
    flash("Donation cancelled.", "warning")
    return redirect(url_for("donor.dashboard"))


def _change_status(donation, new_status, user_id, note=""):
    old = donation.status
    donation.status = new_status
    history = DonationStatusHistory(
        donation_id=donation.id,
        changed_by_id=user_id,
        old_status=old,
        new_status=new_status,
        note=note,
    )
    db.session.add(history)
