from datetime import datetime
from flask import Blueprint, render_template, redirect, url_for, flash, request, abort, jsonify
from flask_login import login_required, current_user
from .. import db
from ..models import User, Organization, Donation, DonationRequest, ReportedIssue

admin_bp = Blueprint("admin", __name__)


def _admin_required(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != "admin":
            abort(403)
        return f(*args, **kwargs)
    return decorated


@admin_bp.route("/dashboard")
@login_required
@_admin_required
def dashboard():
    total_users = User.query.filter(User.role != "admin").count()
    total_donors = User.query.filter_by(role="donor").count()
    total_ngos = User.query.filter_by(role="ngo").count()
    pending_ngos = User.query.filter_by(role="ngo", is_verified=False, is_active=True).count()
    total_donations = Donation.query.count()
    available_donations = Donation.query.filter_by(status="available").count()
    completed_donations = Donation.query.filter_by(status="completed").count()
    total_requests = DonationRequest.query.count()
    total_meals = db.session.query(db.func.sum(Donation.meal_portions)).filter_by(status="completed").scalar() or 0
    open_issues = ReportedIssue.query.filter_by(status="open").count()
    completion_rate = round((completed_donations / total_donations * 100), 1) if total_donations else 0

    # chart data: donations per status
    status_labels = ["available", "requested", "completed", "expired", "cancelled"]
    status_counts = [Donation.query.filter_by(status=s).count() for s in status_labels]

    # recent activity
    recent_donations = Donation.query.order_by(Donation.created_at.desc()).limit(5).all()
    recent_requests = DonationRequest.query.order_by(DonationRequest.created_at.desc()).limit(5).all()

    return render_template(
        "admin/dashboard.html",
        total_users=total_users,
        total_donors=total_donors,
        total_ngos=total_ngos,
        pending_ngos=pending_ngos,
        total_donations=total_donations,
        available_donations=available_donations,
        completed_donations=completed_donations,
        total_requests=total_requests,
        total_meals=total_meals,
        open_issues=open_issues,
        completion_rate=completion_rate,
        status_labels=status_labels,
        status_counts=status_counts,
        recent_donations=recent_donations,
        recent_requests=recent_requests,
    )


@admin_bp.route("/users")
@login_required
@_admin_required
def users():
    role_filter = request.args.get("role", "")
    q = request.args.get("q", "").strip()
    query = User.query
    if role_filter:
        query = query.filter_by(role=role_filter)
    if q:
        query = query.filter(
            (User.name.ilike(f"%{q}%")) | (User.email.ilike(f"%{q}%"))
        )
    users_list = query.order_by(User.created_at.desc()).all()
    return render_template("admin/users.html", users=users_list, role_filter=role_filter, q=q)


@admin_bp.route("/users/<int:user_id>/verify", methods=["POST"])
@login_required
@_admin_required
def verify_user(user_id):
    user = User.query.get_or_404(user_id)
    user.is_verified = True
    if user.organization:
        user.organization.is_verified = True
    db.session.commit()
    flash(f"{user.name} has been verified.", "success")
    return redirect(url_for("admin.users"))


@admin_bp.route("/users/<int:user_id>/toggle", methods=["POST"])
@login_required
@_admin_required
def toggle_user(user_id):
    user = User.query.get_or_404(user_id)
    if user.role == "admin":
        flash("Cannot deactivate admin accounts.", "danger")
        return redirect(url_for("admin.users"))
    user.is_active = not user.is_active
    db.session.commit()
    state = "activated" if user.is_active else "deactivated"
    flash(f"{user.name} has been {state}.", "info")
    return redirect(url_for("admin.users"))


@admin_bp.route("/donations")
@login_required
@_admin_required
def donations():
    status_filter = request.args.get("status", "")
    q = request.args.get("q", "").strip()
    query = Donation.query
    if status_filter:
        query = query.filter_by(status=status_filter)
    if q:
        query = query.filter(Donation.food_name.ilike(f"%{q}%"))
    donations_list = query.order_by(Donation.created_at.desc()).all()
    return render_template("admin/donations.html", donations=donations_list, status_filter=status_filter, q=q)


@admin_bp.route("/issues")
@login_required
@_admin_required
def issues():
    issues_list = ReportedIssue.query.order_by(ReportedIssue.created_at.desc()).all()
    return render_template("admin/issues.html", issues=issues_list)


@admin_bp.route("/issues/<int:issue_id>/resolve", methods=["POST"])
@login_required
@_admin_required
def resolve_issue(issue_id):
    issue = ReportedIssue.query.get_or_404(issue_id)
    issue.status = "resolved"
    issue.resolved_at = datetime.utcnow()
    db.session.commit()
    flash("Issue marked as resolved.", "success")
    return redirect(url_for("admin.issues"))


@admin_bp.route("/analytics")
@login_required
@_admin_required
def analytics():
    total_donations = Donation.query.count()
    total_meals = db.session.query(db.func.sum(Donation.meal_portions)).filter_by(status="completed").scalar() or 0
    completed = Donation.query.filter_by(status="completed").count()
    pending = Donation.query.filter_by(status="available").count()
    completion_rate = round((completed / total_donations * 100), 1) if total_donations else 0

    # Donations by category
    from sqlalchemy import func
    cat_data = db.session.query(Donation.category, func.count(Donation.id)).group_by(Donation.category).all()
    cat_labels = [r[0] for r in cat_data]
    cat_counts = [r[1] for r in cat_data]

    # Donations by city
    city_data = db.session.query(Donation.city, func.count(Donation.id)).group_by(Donation.city).order_by(func.count(Donation.id).desc()).limit(8).all()
    city_labels = [r[0] for r in city_data]
    city_counts = [r[1] for r in city_data]

    # Monthly donations (last 6 months)
    from sqlalchemy import extract
    monthly_data = (
        db.session.query(
            extract("month", Donation.created_at).label("month"),
            func.count(Donation.id)
        )
        .group_by("month")
        .order_by("month")
        .all()
    )
    import calendar
    monthly_labels = [calendar.month_abbr[int(r[0])] for r in monthly_data]
    monthly_counts = [r[1] for r in monthly_data]

    return render_template(
        "admin/analytics.html",
        total_donations=total_donations,
        total_meals=total_meals,
        completed=completed,
        pending=pending,
        completion_rate=completion_rate,
        cat_labels=cat_labels,
        cat_counts=cat_counts,
        city_labels=city_labels,
        city_counts=city_counts,
        monthly_labels=monthly_labels,
        monthly_counts=monthly_counts,
    )
