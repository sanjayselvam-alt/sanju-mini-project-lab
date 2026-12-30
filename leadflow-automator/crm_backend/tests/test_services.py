from datetime import date
from decimal import Decimal
from types import SimpleNamespace

from app.services.forecast import build_forecast
from app.services.scoring import score_lead


def test_lead_score_is_bounded_and_explainable():
    result = score_lead(
        has_company=True,
        industry="Software",
        lead_source="referral",
        recent_activity_count=5,
        status="Qualified",
    )
    assert result.score == 100
    assert result.score <= 100
    assert len(result.reasons) >= 4


def test_lead_score_does_not_infer_from_personal_attributes():
    result = score_lead(
        has_company=False,
        industry=None,
        lead_source=None,
        recent_activity_count=0,
        status="New",
    )
    assert result.score == 0
    assert result.reasons == ["Not enough business-context signals yet"]


def test_forecast_separates_won_lost_and_weighted_pipeline():
    deals = [
        SimpleNamespace(amount=Decimal("1000"), currency="INR", stage="Proposal", probability=65, expected_close_date=date(2027, 1, 10)),
        SimpleNamespace(amount=Decimal("500"), currency="INR", stage="Won", probability=100, expected_close_date=date(2026, 12, 1)),
        SimpleNamespace(amount=Decimal("900"), currency="INR", stage="Lost", probability=0, expected_close_date=date(2027, 2, 1)),
    ]
    result = build_forecast(deals)
    assert result["open_pipeline"] == Decimal("1000.00")
    assert result["weighted_pipeline"] == Decimal("650.00")
    assert result["won_revenue"] == Decimal("500.00")
    assert result["months"] == [
        {"month": "2027-01", "open_amount": Decimal("1000"), "weighted_amount": Decimal("650.00"), "deal_count": 1}
    ]


def test_forecast_handles_unscheduled_deals():
    deal = SimpleNamespace(amount=Decimal("200"), currency="INR", stage="New", probability=10, expected_close_date=None)
    result = build_forecast([deal])
    assert result["months"][0]["month"] == "Unscheduled"
    assert result["weighted_pipeline"] == Decimal("20.00")
