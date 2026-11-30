"""
Tests for the Smart Matching Engine.
"""
import pytest
from datetime import datetime, timedelta
from app.models import User, Donation
from app.matching import compute_match_score, rank_ngos_for_donation


class TestMatchingEngine:
    def test_same_city_gives_max_location_score(self, app):
        with app.app_context():
            ngo = User.query.filter_by(email="ngo@test.com").first()
            donation = Donation.query.filter_by(food_name="Test Biryani").first()
            # Both are in Mumbai
            result = compute_match_score(donation, ngo)
            city_factor = next(f for f in result["factors"] if f["name"] == "Location")
            assert city_factor["pts"] == 40

    def test_score_range(self, app):
        with app.app_context():
            ngo = User.query.filter_by(email="ngo@test.com").first()
            donation = Donation.query.filter_by(food_name="Test Biryani").first()
            result = compute_match_score(donation, ngo)
            assert 0 <= result["score"] <= 100

    def test_grade_assigned(self, app):
        with app.app_context():
            ngo = User.query.filter_by(email="ngo@test.com").first()
            donation = Donation.query.filter_by(food_name="Test Biryani").first()
            result = compute_match_score(donation, ngo)
            assert result["grade"] in ("Excellent", "Good", "Fair", "Low")

    def test_rank_ngos_returns_list(self, app):
        with app.app_context():
            donation = Donation.query.filter_by(food_name="Test Biryani").first()
            ranked = rank_ngos_for_donation(donation)
            assert isinstance(ranked, list)
            assert len(ranked) >= 1

    def test_ranked_descending(self, app):
        with app.app_context():
            donation = Donation.query.filter_by(food_name="Test Biryani").first()
            ranked = rank_ngos_for_donation(donation)
            scores = [r["score"] for r in ranked]
            assert scores == sorted(scores, reverse=True)

    def test_urgent_donation_gets_max_urgency_score(self, app):
        with app.app_context():
            from app.matching import _urgency_score
            ngo = User.query.filter_by(email="ngo@test.com").first()
            urgent_donation = Donation(
                donor_id=1,
                food_name="Urgent Test",
                category="Cooked",
                quantity_kg=5,
                meal_portions=20,
                preparation_time=datetime.utcnow() - timedelta(hours=1),
                pickup_deadline=datetime.utcnow() + timedelta(hours=1),  # 1 hour left
                pickup_location="Test",
                city="Mumbai",
                is_urgent=True,
            )
            pts, reason = _urgency_score(urgent_donation)
            assert pts == 20
