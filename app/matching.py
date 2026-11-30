"""
Smart Matching Engine
---------------------
Ranks NGOs against a donation using a rule-based scoring algorithm.
Factors considered:
  - City proximity          (40 pts)
  - NGO capacity vs meal portions needed (30 pts)
  - Pickup urgency           (20 pts)
  - NGO account age / reliability (10 pts)

No trained ML model is used. Scores are computed deterministically and
the reasoning for each factor is returned alongside the score so users
can understand how matches were made.
"""

from datetime import datetime
from .models import User, Organization, Donation


def _city_score(donation: Donation, ngo_user: User) -> tuple[int, str]:
    """40 pts if same city, 20 pts if either city is blank (unknown), 0 otherwise."""
    d_city = (donation.city or "").strip().lower()
    n_city = (ngo_user.city or "").strip().lower()
    if not d_city or not n_city:
        return 20, "City information incomplete – partial proximity score"
    if d_city == n_city:
        return 40, f"Same city ({donation.city})"
    return 0, f"Different city (donation: {donation.city}, NGO: {ngo_user.city})"


def _capacity_score(donation: Donation, org: Organization) -> tuple[int, str]:
    """30 pts if NGO capacity ≥ portions, scaled otherwise."""
    capacity = org.capacity if org else 0
    portions = donation.meal_portions or 1
    if capacity <= 0:
        return 10, "NGO capacity not specified"
    ratio = min(capacity / portions, 1.0)
    pts = round(ratio * 30)
    if ratio >= 1.0:
        return pts, f"NGO can handle all {portions} meal portions (capacity: {capacity})"
    return pts, f"NGO capacity ({capacity}) covers {round(ratio*100)}% of {portions} portions"


def _urgency_score(donation: Donation) -> tuple[int, str]:
    """20 pts for urgent / expiring within 3 hours, graduated otherwise."""
    now = datetime.utcnow()
    delta = (donation.pickup_deadline - now).total_seconds() / 3600  # hours remaining
    if donation.is_urgent or delta <= 3:
        return 20, "Urgent donation – pickup deadline within 3 hours"
    if delta <= 12:
        return 12, f"Pickup deadline in {round(delta, 1)} hours"
    if delta <= 24:
        return 6, f"Pickup deadline in {round(delta, 1)} hours"
    return 2, f"Pickup deadline in {round(delta)} hours"


def _reliability_score(ngo_user: User) -> tuple[int, str]:
    """Up to 10 pts based on account age and verification status."""
    pts = 0
    reasons = []
    if ngo_user.is_verified:
        pts += 7
        reasons.append("Verified NGO account")
    days_active = (datetime.utcnow() - ngo_user.created_at).days
    if days_active >= 180:
        pts += 3
        reasons.append("Active for 6+ months")
    elif days_active >= 30:
        pts += 1
        reasons.append("Active for 1+ month")
    return pts, "; ".join(reasons) if reasons else "New or unverified account"


def compute_match_score(donation: Donation, ngo_user: User) -> dict:
    """
    Returns a dict with keys:
      score (int 0-100), grade (str), factors (list of dicts with name/pts/reason)
    """
    org = ngo_user.organization

    city_pts, city_reason = _city_score(donation, ngo_user)
    cap_pts, cap_reason = _capacity_score(donation, org)
    urg_pts, urg_reason = _urgency_score(donation)
    rel_pts, rel_reason = _reliability_score(ngo_user)

    total = city_pts + cap_pts + urg_pts + rel_pts

    if total >= 80:
        grade = "Excellent"
    elif total >= 60:
        grade = "Good"
    elif total >= 40:
        grade = "Fair"
    else:
        grade = "Low"

    return {
        "ngo_user_id": ngo_user.id,
        "ngo_name": ngo_user.name,
        "org_name": org.org_name if org else ngo_user.name,
        "score": total,
        "grade": grade,
        "factors": [
            {"name": "Location",    "pts": city_pts, "max": 40, "reason": city_reason},
            {"name": "Capacity",    "pts": cap_pts,  "max": 30, "reason": cap_reason},
            {"name": "Urgency",     "pts": urg_pts,  "max": 20, "reason": urg_reason},
            {"name": "Reliability", "pts": rel_pts,  "max": 10, "reason": rel_reason},
        ],
    }


def rank_ngos_for_donation(donation: Donation) -> list[dict]:
    """Return all verified NGO users ranked by match score (descending)."""
    ngo_users = (
        User.query
        .filter_by(role="ngo", is_active=True)
        .all()
    )
    scores = [compute_match_score(donation, u) for u in ngo_users]
    scores.sort(key=lambda x: x["score"], reverse=True)
    return scores
