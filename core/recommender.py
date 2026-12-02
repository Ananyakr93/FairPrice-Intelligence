"""Scenario based explanation generation and evidence-aware ranking."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Candidate:
    category: str
    tone: str
    text: str


def generate(platform, increase, segment, reason, objective):
    """Create five editable templates without an external model or training data."""
    pct = f"{increase:g}%"
    service = {
        "Food delivery": "reliable deliveries and customer support",
        "Quick commerce": "reliable delivery and product availability",
        "Travel booking": "reliable booking support and travel options",
    }.get(platform, "reliable service")
    reason_text = {
        "Operational costs": "increased delivery and operating costs",
        "Service quality": "our investment in service quality",
        "Customer benefit": f"the service benefits customers receive, including {service}",
        "Transparent explanation": "the costs involved in providing this service",
    }.get(reason, "the costs involved in providing this service")
    empathy = (f"We understand price matters, especially for {segment.lower()} customers. "
               if segment and segment != "All customers" else "We understand price matters. ")
    objective_line = "We hope you will continue choosing us." if objective == "Improve willingness to buy" else "Thank you for your understanding."
    return [
        Candidate("Operational costs", "Transparent", f"{empathy}Due to {reason_text}, prices will increase by {pct}. This helps us maintain {service}. {objective_line}"),
        Candidate("Service quality", "Benefit-oriented", f"We are adjusting prices by {pct} to continue improving {service}. We will keep working to make every order worthwhile."),
        Candidate("Transparency and empathy", "Empathetic", f"{empathy}From [date], prices will be {pct} higher. We want to be clear about this change and welcome your feedback."),
        Candidate("Customer benefit", "Customer-focused", f"A {pct} price adjustment helps us continue offering {service}. We appreciate your continued support."),
        Candidate("Generic announcement", "Neutral", f"We would like to inform you that prices on {platform.lower()} have been revised by {pct}, effective [date]."),
    ]


def rank_with_evidence(candidates, analysis, platform, increase):
    """Return evidence matches; never fabricate scores for generated wording."""
    # The existing instrument measured fixed explanations, not these newly
    # generated variants. Never transfer a score to different generated text.
    rows = []
    for candidate in candidates:
        rows.append({
            "candidate": candidate,
            "measured": False,
            "willingness": None,
            "interval": None,
        })
    return rows
