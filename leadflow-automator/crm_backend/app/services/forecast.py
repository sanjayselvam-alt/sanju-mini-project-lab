from collections import defaultdict
from decimal import Decimal
from typing import Iterable

STAGE_PROBABILITY = {"New": 10, "Qualified": 30, "Proposal": 65, "Won": 100, "Lost": 0}


def build_forecast(deals: Iterable[object]) -> dict:
    """Build a transparent stage-probability forecast; it is not a trained prediction model."""
    open_pipeline = Decimal("0")
    weighted_pipeline = Decimal("0")
    won_revenue = Decimal("0")
    monthly: dict[str, dict] = defaultdict(
        lambda: {"open_amount": Decimal("0"), "weighted_amount": Decimal("0"), "deal_count": 0}
    )
    currency = "INR"

    for deal in deals:
        amount = Decimal(str(deal.amount or 0))
        currency = deal.currency or currency
        if deal.stage == "Won":
            won_revenue += amount
            continue
        if deal.stage == "Lost":
            continue
        probability = deal.probability
        if probability is None:
            probability = STAGE_PROBABILITY.get(deal.stage, 10)
        weighted = amount * Decimal(probability) / Decimal("100")
        open_pipeline += amount
        weighted_pipeline += weighted
        month = deal.expected_close_date.strftime("%Y-%m") if deal.expected_close_date else "Unscheduled"
        monthly[month]["open_amount"] += amount
        monthly[month]["weighted_amount"] += weighted
        monthly[month]["deal_count"] += 1

    months = [
        {"month": key, **value}
        for key, value in sorted(monthly.items(), key=lambda item: (item[0] == "Unscheduled", item[0]))
    ]
    return {
        "currency": currency,
        "open_pipeline": open_pipeline.quantize(Decimal("0.01")),
        "weighted_pipeline": weighted_pipeline.quantize(Decimal("0.01")),
        "won_revenue": won_revenue.quantize(Decimal("0.01")),
        "months": months,
        "methodology": "Open deal amount multiplied by the CRM probability percentage; won deals are reported separately. This is a deterministic planning estimate, not guaranteed revenue.",
    }
