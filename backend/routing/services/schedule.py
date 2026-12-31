from dataclasses import dataclass

HOUR = 3600
MAX_SHIFT_SECONDS = 11 * HOUR
BREAK_AFTER_SECONDS = 8 * HOUR
BREAK_SECONDS = HOUR // 2
OFF_DUTY_SECONDS = 10 * HOUR


@dataclass(frozen=True)
class Rest:
    after_driving_seconds: int
    duration_seconds: int


class DrivingSchedule:
    """Turns driving time into elapsed time, with FMCSA hours-of-service rests if asked.

    Models the 11-hour driving limit and the 30-minute break after 8 hours.
    """

    def __init__(self, driving_seconds, include_rests):
        self.rests = _required_rests(driving_seconds) if include_rests else []

    def elapsed_seconds(self, driving_seconds):
        """Elapsed time on arrival at a point, before any rest taken there."""
        return driving_seconds + sum(
            rest.duration_seconds
            for rest in self.rests
            if rest.after_driving_seconds < driving_seconds
        )


def _required_rests(driving_seconds):
    rests = []
    shift_start = 0
    while shift_start < driving_seconds:
        rests.append(Rest(shift_start + BREAK_AFTER_SECONDS, BREAK_SECONDS))
        rests.append(Rest(shift_start + MAX_SHIFT_SECONDS, OFF_DUTY_SECONDS))
        shift_start += MAX_SHIFT_SECONDS
    return [rest for rest in rests if rest.after_driving_seconds < driving_seconds]
