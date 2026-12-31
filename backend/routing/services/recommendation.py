from routing.risk import RiskLevel


def rank_routes(routes):
    """Best first. No Travel comes before the assessment's four criteria, in their order.

    Values are compared as shown to the driver (whole miles, two decimals of risk), so a
    difference too small to see never outweighs travel time.
    """
    return sorted(routes, key=_ranking_key)


def _ranking_key(route):
    return (
        route.is_blocked,
        route.miles_at(RiskLevel.NO_TRAVEL),
        route.miles_at(RiskLevel.SEVERE),
        route.miles_at(RiskLevel.HIGH),
        route.average_risk,
        route.duration_minutes,
    )


def explain(ranked_routes):
    best, *others = ranked_routes
    if best.is_blocked:
        return "Every route crosses No Travel conditions. Choose a later departure."
    if not others:
        return "This is the only route found."

    fastest = min(others, key=lambda route: route.duration_minutes)
    saved_minutes = best.duration_minutes - fastest.duration_minutes
    if saved_minutes <= 0:
        return f"{_main_advantage(best, others[0], 'the next best route')}, and no route is faster."
    advantage = _main_advantage(best, fastest, "the fastest route")
    return f"{advantage}, which would save {_format_minutes(saved_minutes)}."


def _main_advantage(best, other, other_name):
    if other.is_blocked:
        return f"No Travel conditions close {other_name}"

    comparisons = [
        ("Fewer Severe miles", best.miles_at(RiskLevel.SEVERE), other.miles_at(RiskLevel.SEVERE)),
        ("Fewer High miles", best.miles_at(RiskLevel.HIGH), other.miles_at(RiskLevel.HIGH)),
        ("Lower average risk", f"{best.average_risk:.2f}", f"{other.average_risk:.2f}"),
    ]
    for label, best_value, other_value in comparisons:
        if best_value != other_value:
            return f"{label}: {best_value} vs {other_value} on {other_name}"
    return f"Same weather risk as {other_name}"


def _format_minutes(minutes):
    hours, minutes = divmod(minutes, 60)
    return f"{hours} h {minutes} min" if hours else f"{minutes} min"
