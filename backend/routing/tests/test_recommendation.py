from dataclasses import dataclass, field

import pytest

from routing.risk import RiskLevel
from routing.services.recommendation import explain, rank_routes


@dataclass
class FakeRoute:
    name: str
    duration_minutes: int = 600
    average_risk: float = 0.0
    miles: dict = field(default_factory=dict)
    is_blocked: bool = False

    def miles_at(self, level):
        return self.miles.get(level, 0)


def best(*routes):
    return rank_routes(routes)[0].name


@pytest.mark.parametrize(
    ("safer", "riskier"),
    [
        ({"miles": {RiskLevel.HIGH: 90}}, {"miles": {RiskLevel.SEVERE: 5}}),
        ({"average_risk": 0.9}, {"miles": {RiskLevel.HIGH: 5}}),
        ({"average_risk": 0.2}, {"average_risk": 0.3}),
        (
            {"miles": {RiskLevel.SEVERE: 300}},
            {"miles": {RiskLevel.NO_TRAVEL: 1}, "is_blocked": True},
        ),
    ],
)
def test_risk_criteria_beat_travel_time_in_order(safer, riskier):
    assert (
        best(
            FakeRoute("riskier", duration_minutes=300, **riskier),
            FakeRoute("safer", duration_minutes=900, **safer),
        )
        == "safer"
    )


def test_travel_time_breaks_a_tie():
    assert best(FakeRoute("slow", 700), FakeRoute("fast", 600)) == "fast"


def test_explanation_names_the_deciding_criterion_and_its_cost():
    ranked = rank_routes([FakeRoute("A", 600, miles={RiskLevel.SEVERE: 45}), FakeRoute("B", 670)])
    assert explain(ranked) == (
        "Fewer Severe miles: 0 vs 45 on the fastest route, which would save 1 h 10 min."
    )


def test_no_recommendation_text_when_every_route_is_blocked():
    routes = [FakeRoute("A", is_blocked=True), FakeRoute("B", is_blocked=True)]
    assert "later departure" in explain(rank_routes(routes))
