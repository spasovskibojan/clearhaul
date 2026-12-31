from routing.services.schedule import HOUR, DrivingSchedule


def test_no_rest_on_a_short_drive():
    schedule = DrivingSchedule(8 * HOUR, include_rests=True)
    assert schedule.rests == []
    assert schedule.elapsed_seconds(8 * HOUR) == 8 * HOUR


def test_break_after_eight_hours_and_night_after_eleven():
    schedule = DrivingSchedule(12 * HOUR, include_rests=True)
    assert schedule.elapsed_seconds(8 * HOUR) == 8 * HOUR
    assert schedule.elapsed_seconds(9 * HOUR) == 9.5 * HOUR
    assert schedule.elapsed_seconds(11 * HOUR) == 11.5 * HOUR
    assert schedule.elapsed_seconds(12 * HOUR) == 22.5 * HOUR


def test_second_shift_gets_its_own_break():
    schedule = DrivingSchedule(20 * HOUR, include_rests=True)
    assert [rest.after_driving_seconds / HOUR for rest in schedule.rests] == [8, 11, 19]


def test_rests_can_be_turned_off():
    schedule = DrivingSchedule(30 * HOUR, include_rests=False)
    assert schedule.elapsed_seconds(30 * HOUR) == 30 * HOUR
