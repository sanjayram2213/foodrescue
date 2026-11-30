from flask import Blueprint, render_template
from ..models import User, Donation
from .. import db

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def index():
    total_donations = Donation.query.count()
    total_meals = db.session.query(db.func.sum(Donation.meal_portions)).filter_by(status="completed").scalar() or 0
    total_ngos = User.query.filter_by(role="ngo").count()
    total_donors = User.query.filter_by(role="donor").count()
    from datetime import datetime
    recent_donations = (
        Donation.query
        .filter_by(status="available")
        .filter(Donation.pickup_deadline > datetime.utcnow())
        .order_by(Donation.created_at.desc())
        .limit(6)
        .all()
    )
    return render_template(
        "index.html",
        total_donations=total_donations,
        total_meals=total_meals,
        total_ngos=total_ngos,
        total_donors=total_donors,
        recent_donations=recent_donations,
    )


@main_bp.route("/about")
def about():
    return render_template("about.html")
