from dataclasses import dataclass, field

from django.db.models import IntegerChoices


class RiskLevel(IntegerChoices):
    LOW = 0, "Low"
    MODERATE = 1, "Moderate"
    HIGH = 2, "High"
    SEVERE = 3, "Severe"
    NO_TRAVEL = 4, "No Travel"

    @property
    def key(self):
        return self.name.lower()


@dataclass(frozen=True)
class Condition:
    """Lower limits of Moderate, High, Severe and No Travel for one weather condition."""

    name: str
    unit: str
    limits: tuple
    no_travel_at_limit: bool

    def level(self, value):
        if value == self.limits[-1] and not self.no_travel_at_limit:
            return RiskLevel.SEVERE
        return RiskLevel(sum(value >= limit for limit in self.limits))

    def severity(self, value):
        """Risk level plus the position inside its band (0 to 5), for smooth map colors."""
        level = self.level(value)
        lower = (0, *self.limits)[level]
        upper = (*self.limits, self.limits[-1] * 1.5)[level]
        return level + min((value - lower) / (upper - lower), 0.99)


WIND = Condition("wind", "mph", (25, 35, 45, 55), no_travel_at_limit=True)
RAIN = Condition("rain", "in/hr", (0.10, 0.25, 0.50, 1.00), no_travel_at_limit=False)
SNOW = Condition("snow", "in/hr", (0.5, 1.0, 2.0, 3.0), no_travel_at_limit=False)
CONDITIONS = (WIND, RAIN, SNOW)

# Wind risk goes up one level when the load is heavier than this.
LOAD_LIMIT_LB = {RiskLevel.HIGH: 40_000, RiskLevel.SEVERE: 30_000}


@dataclass(frozen=True)
class Weather:
    wind: float
    gust: float
    rain: float
    snow: float
    temperature: float

    def value(self, condition):
        return getattr(self, condition.name)


@dataclass
class RiskAssessment:
    level: RiskLevel
    reasons: list = field(default_factory=list)


def assess(weather, load_lb):
    """The worst single condition decides the risk level of a checkpoint."""
    worst = RiskLevel.LOW
    reasons = []
    for condition in CONDITIONS:
        value = weather.value(condition)
        level = condition.level(value)
        reason = f"{condition.name.capitalize()} {value:g} {condition.unit}"
        if condition is WIND and _is_load_critical(level, load_lb):
            level = RiskLevel(level + 1)
            reason += f" with a {load_lb:,} lb load"
        if level > RiskLevel.LOW:
            reasons.append(reason)
        worst = max(worst, level)
    return RiskAssessment(worst, reasons)


def severity(weather, load_lb):
    wind_severity = WIND.severity(weather.wind)
    if _is_load_critical(WIND.level(weather.wind), load_lb):
        wind_severity += 1
    return max(wind_severity, RAIN.severity(weather.rain), SNOW.severity(weather.snow))


def _is_load_critical(wind_level, load_lb):
    return wind_level in LOAD_LIMIT_LB and load_lb > LOAD_LIMIT_LB[wind_level]
