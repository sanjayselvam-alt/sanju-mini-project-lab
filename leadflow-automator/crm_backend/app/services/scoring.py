from dataclasses import dataclass


@dataclass(frozen=True)
class LeadScore:
    score: int
    reasons: list[str]


def score_lead(
    *,
    has_company: bool,
    industry: str | None,
    lead_source: str | None,
    recent_activity_count: int,
    status: str,
) -> LeadScore:
    """Transparent business-context heuristic; never uses sensitive personal attributes."""
    score = 0
    reasons: list[str] = []

    if has_company:
        score += 20
        reasons.append("Company profile is linked (+20)")
    if industry and industry.strip():
        score += 15
        reasons.append("Company industry is known (+15)")
    source = (lead_source or "").strip().lower()
    if source in {"inbound", "referral", "website", "event"}:
        score += 25
        reasons.append("High-intent source: " + source + " (+25)")
    elif source:
        score += 10
        reasons.append("Lead source is recorded (+10)")
    activity_points = min(max(recent_activity_count, 0) * 5, 25)
    if activity_points:
        score += activity_points
        reasons.append("Recent engagement activity (+%d)" % activity_points)
    if status == "Qualified":
        score += 15
        reasons.append("Sales team marked lead qualified (+15)")

    return LeadScore(score=min(score, 100), reasons=reasons or ["Not enough business-context signals yet"])
