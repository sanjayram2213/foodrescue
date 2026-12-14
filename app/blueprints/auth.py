from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SelectField, IntegerField, SubmitField
from wtforms.validators import DataRequired, Email, Length, EqualTo, Optional, NumberRange
from urllib.parse import urlsplit
from .. import db
from ..models import User, Organization

auth_bp = Blueprint("auth", __name__)


class RegistrationForm(FlaskForm):
    name = StringField("Full Name / Organization Name", validators=[DataRequired(), Length(min=2, max=120)])
    email = StringField("Email", validators=[DataRequired(), Email()])
    phone = StringField("Phone Number", validators=[Optional(), Length(max=20)])
    address = StringField("Address", validators=[Optional(), Length(max=255)])
    city = StringField("City", validators=[DataRequired(), Length(max=80)])
    role = SelectField("Account Type", choices=[
        ("donor", "Food Donor (Restaurant / Hotel / Individual)"),
        ("ngo",   "NGO / Food Receiver"),
    ], validators=[DataRequired()])
    org_name = StringField("Organization Name", validators=[Optional(), Length(max=150)])
    org_type = StringField("Organization Type", validators=[Optional(), Length(max=80)])
    capacity = IntegerField("Daily Meal Capacity (NGOs only)", validators=[Optional(), NumberRange(min=0)])
    registration_number = StringField("Reg. Number (optional)", validators=[Optional(), Length(max=80)])
    password = PasswordField("Password", validators=[DataRequired(), Length(min=6)])
    confirm_password = PasswordField("Confirm Password", validators=[DataRequired(), EqualTo("password")])
    submit = SubmitField("Create Account")


class LoginForm(FlaskForm):
    email = StringField("Email", validators=[DataRequired(), Email()])
    password = PasswordField("Password", validators=[DataRequired()])
    submit = SubmitField("Sign In")


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return _redirect_dashboard(current_user.role)
    form = RegistrationForm()
    if form.validate_on_submit():
        if User.query.filter_by(email=form.email.data.lower()).first():
            flash("An account with that email already exists.", "danger")
            return render_template("auth/register.html", form=form)

        user = User(
            name=form.name.data.strip(),
            email=form.email.data.lower().strip(),
            phone=form.phone.data,
            address=form.address.data,
            city=form.city.data.strip(),
            role=form.role.data,
            is_verified=(form.role.data == "donor"),  # donors auto-verified; NGOs need admin approval
        )
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.flush()  # get user.id before creating org

        org_name = form.org_name.data.strip() if form.org_name.data else form.name.data.strip()
        org = Organization(
            user_id=user.id,
            org_name=org_name,
            org_type=form.org_type.data or ("Donor" if form.role.data == "donor" else "NGO"),
            registration_number=form.registration_number.data,
            capacity=form.capacity.data or 0,
            is_verified=(form.role.data == "donor"),
        )
        db.session.add(org)
        db.session.commit()

        if form.role.data == "ngo":
            flash("Account created! Your NGO account is pending admin verification.", "info")
        else:
            flash("Account created successfully! Please sign in.", "success")
        return redirect(url_for("auth.login"))

    return render_template("auth/register.html", form=form)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return _redirect_dashboard(current_user.role)
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data.lower()).first()
        if user and user.check_password(form.password.data):
            if not user.is_active:
                flash("Your account has been deactivated. Contact support.", "danger")
                return render_template("auth/login.html", form=form)
            login_user(user)
            flash(f"Welcome back, {user.name}!", "success")
            next_page = request.args.get("next")
            return redirect(next_page if _is_safe_next_target(next_page) else _redirect_url(user.role))
        flash("Invalid email or password.", "danger")
    return render_template("auth/login.html", form=form)


def _is_safe_next_target(target):
    if not target:
        return False
    parsed = urlsplit(target)
    return (
        parsed.scheme == ""
        and parsed.netloc == ""
        and target.startswith("/")
        and not target.startswith("//")
        and "\\" not in target
    )


@auth_bp.route("/logout")
@login_required
def logout():
    logout_user()
    flash("You have been signed out.", "info")
    return redirect(url_for("auth.login"))


def _redirect_dashboard(role):
    return redirect(_redirect_url(role))


def _redirect_url(role):
    if role == "admin":
        return url_for("admin.dashboard")
    if role == "ngo":
        return url_for("ngo.dashboard")
    return url_for("donor.dashboard")
