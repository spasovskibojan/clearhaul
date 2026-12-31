import pytest

from routing.risk import RAIN, SNOW, WIND, RiskLevel, Weather, assess, severity


def weather(wind=0, rain=0, snow=0):
    return Weather(wind=wind, gust=wind, rain=rain, snow=snow, temperature=50)


@pytest.mark.parametrize(
    ("condition", "value", "expected"),
    [
        (WIND, 24.9, RiskLevel.LOW),
        (WIND, 25, RiskLevel.MODERATE),
        (WIND, 34.9, RiskLevel.MODERATE),
        (WIND, 35, RiskLevel.HIGH),
        (WIND, 45, RiskLevel.SEVERE),
        (WIND, 54.9, RiskLevel.SEVERE),
        (WIND, 55, RiskLevel.NO_TRAVEL),
        (RAIN, 0.09, RiskLevel.LOW),
        (RAIN, 0.10, RiskLevel.MODERATE),
        (RAIN, 0.25, RiskLevel.HIGH),
        (RAIN, 0.50, RiskLevel.SEVERE),
        (RAIN, 1.00, RiskLevel.SEVERE),
        (RAIN, 1.01, RiskLevel.NO_TRAVEL),
        (SNOW, 0.49, RiskLevel.LOW),
        (SNOW, 0.5, RiskLevel.MODERATE),
        (SNOW, 1.0, RiskLevel.HIGH),
        (SNOW, 2.0, RiskLevel.SEVERE),
        (SNOW, 3.0, RiskLevel.SEVERE),
        (SNOW, 3.01, RiskLevel.NO_TRAVEL),
    ],
)
def test_thresholds(condition, value, expected):
    assert condition.level(value) == expected


@pytest.mark.parametrize(
    ("wind", "load_lb", "expected"),
    [
        (34, 80_000, RiskLevel.MODERATE),
        (40, 40_000, RiskLevel.HIGH),
        (40, 40_001, RiskLevel.SEVERE),
        (50, 30_000, RiskLevel.SEVERE),
        (50, 30_001, RiskLevel.NO_TRAVEL),
        (55, 0, RiskLevel.NO_TRAVEL),
    ],
)
def test_load_rules(wind, load_lb, expected):
    assert assess(weather(wind=wind), load_lb).level == expected


def test_worst_condition_decides_and_every_cause_is_listed():
    risk = assess(weather(wind=38, rain=0.12, snow=0.1), load_lb=42_000)
    assert risk.level == RiskLevel.SEVERE
    assert risk.reasons == ["Wind 38 mph with a 42,000 lb load", "Rain 0.12 in/hr"]


@pytest.mark.parametrize("load_lb", [0, 35_000, 45_000])
def test_heatmap_severity_never_contradicts_the_checkpoint_level(load_lb):
    for wind in range(0, 100):
        sample = weather(wind=wind)
        assert int(severity(sample, load_lb)) == assess(sample, load_lb).level
