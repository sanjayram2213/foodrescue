from datetime import datetime
from flask import Blueprint, render_template, redirect, url_for, flash, request, abort
from flask_login import login_required, current_user
from flask_wtf import FlaskForm
from wtforms import TextAreaField, SubmitField
from wtforms.validators import Optional, Length
from .. import db
from ..models import Donation, DonationRequest, User

ngo_bp = Blueprint("ngo", __name__)

CATEGORIES = ["Cooked", "Raw", "Packaged", "Bakery", "Beverages", "Dairy", "Produce", "Other"]


def _ngo_required(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != "ngo":
            abort(403)
        return f(*args, **kwargs)
    return decorated


class RequestForm(FlaskForm):
    message = TextAreaField("Message to Donor (optional)", validators=[Optional(), Length(max=500)])
    submit = SubmitField("Request This Donation")


@ngo_bp.route("/dashboard")
@login_required
@_ngo_required
def dashboard():
    my_requests = (
        DonationRequest.query
        .filter_by(ngo_user_id=current_user.id)
        .order_by(DonationRequest.created_at.desc())
        .all()
    )
    stats = {
        "total_requests": len(my_requests),
        "pending": sum(1 for r in my_requests if r.status == "pending"),
        "approved": sum(1 for r in my_requests if r.status == "approved"),
        "completed": sum(1 for r in my_requests if r.status == "completed"),
    }
    return render_template("ngo/dashboard.html", my_requests=my_requests, stats=stats)


@ngo_bp.route("/browse")
@login_required
@_ngo_required
def browse():
    q = request.args.get("q", "").strip()
    category = request.args.get("category", "")
    city = request.args.get("city", "").strip()
    urgent_only = request.args.get("urgent", "")

    now = datetime.utcnow()
    query = Donation.query.filter(
        Donation.status == "available",
        Donation.pickup_deadline > now,
    )
    if q:
        query = query.filter(Donation.food_name.ilike(f"%{q}%"))
    if category:
        query = query.filter(Donation.category == category)
    if city:
        query = query.filter(Donation.city.ilike(f"%{city}%"))
    if urgent_only:
        query = query.filter(Donation.is_urgent == True)

    donations = query.order_by(Donation.pickup_deadline.asc()).all()

    # ids already requested by this NGO
    requested_ids = {
        r.donation_id for r in DonationRequest.query
        .filter_by(ngo_user_id=current_user.id)
        .filter(DonationRequest.status.in_(["pending", "approved"]))
        .all()
    }

    return render_template(
        "ngo/browse.html",
        donations=donations,
        categories=CATEGORIES,
        requested_ids=requested_ids,
        q=q, category=category, city=city, urgent_only=urgent_only,
    )


@ngo_bp.route("/request/<int:donation_id>", methods=["GET", "POST"])
@login_required
@_ngo_required
def request_donation(donation_id):
    donation = Donation.query.get_or_404(donation_id)
    if donation.status != "available" or donation.is_expired:
        flash("This donation is no longer available.", "warning")
        return redirect(url_for("ngo.browse"))

    existing = DonationRequest.query.filter_by(
        donation_id=donation_id,
        ngo_user_id=current_user.id
    ).filter(DonationRequest.status.in_(["pending", "approved"])).first()
    if existing:
        flash("You have already requested this donation.", "info")
        return redirect(url_for("ngo.browse"))

    form = RequestForm()
    if form.validate_on_submit():
        req = DonationRequest(
            donation_id=donation_id,
            ngo_user_id=current_user.id,
            message=form.message.data,
        )
        db.session.add(req)
        db.session.commit()
        flash("Your request has been submitted! The donor will review it.", "success")
        return redirect(url_for("ngo.dashboard"))
    return render_template("ngo/request_donation.html", donation=donation, form=form)


@ngo_bp.route("/request/<int:request_id>/cancel", methods=["POST"])
@login_required
@_ngo_required
def cancel_request(request_id):
    req = DonationRequest.query.get_or_404(request_id)
    if req.ngo_user_id != current_user.id:
        abort(403)
    if req.status not in ("pending",):
        flash("Cannot cancel a request that is already processed.", "warning")
        return redirect(url_for("ngo.dashboard"))
    req.status = "cancelled"
    db.session.commit()
    flash("Request cancelled.", "info")
    return redirect(url_for("ngo.dashboard"))
