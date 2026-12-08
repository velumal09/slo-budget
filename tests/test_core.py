import math

import pytest

from slo_budget import (
    allowed_downtime_seconds, budget_status, burn_rate, burn_rate_table,
    format_duration, time_to_exhaustion_hours,
)


def test_three_nines_30d():
    assert allowed_downtime_seconds(99.9, 30) == pytest.approx(2592, rel=1e-9)
    assert format_duration(2592) == "43m 12s"


def test_four_nines_year():
    assert allowed_downtime_seconds(99.99, 365) == pytest.approx(3153.6)


@pytest.mark.parametrize("slo", [0, 100, -1, 101])
def test_bad_slo(slo):
    with pytest.raises(ValueError):
        allowed_downtime_seconds(slo)


def test_burn_rate_one_is_on_budget():
    assert burn_rate(99.9, 0.001) == pytest.approx(1.0)


def test_14_4x_burn_exhausts_in_50_hours():
    # 720h / 14.4 = 50h
    assert time_to_exhaustion_hours(99.9, 0.0144, 30) == pytest.approx(50)


def test_no_errors_never_exhausts():
    assert math.isinf(time_to_exhaustion_hours(99.9, 0))
    assert format_duration(float("inf")) == "never"


def test_budget_status_met_and_missed():
    ok = budget_status(99.9, 999_500, 1_000_000)
    assert ok.met and ok.consumed_pct == pytest.approx(50)
    bad = budget_status(99.9, 998_000, 1_000_000)
    assert not bad.met and bad.remaining_pct < 0


def test_budget_status_validation():
    with pytest.raises(ValueError):
        budget_status(99.9, 5, 0)
    with pytest.raises(ValueError):
        budget_status(99.9, 11, 10)


def test_alert_table_30d():
    rows = burn_rate_table(99.9)
    assert [r.burn_rate for r in rows] == [14.4, 6.0, 1.0]
    assert rows[0].error_ratio_threshold == pytest.approx(0.0144)


def test_alert_table_scales_for_7d_window():
    rows = burn_rate_table(99.9, window_days=7)
    assert rows[0].burn_rate == pytest.approx(14.4 * 30 / 7, abs=0.01)


def test_explain_alert_one_liner():
    from slo_budget import explain_alert
    line = explain_alert(burn_rate_table(99.9)[0])
    assert line == ("If 1.44% of requests fail for 1h (and still over 5m), "
                    "you burn 2% of the budget. That pages someone.")
    assert "opens a ticket" in explain_alert(burn_rate_table(99.9)[2])


def test_explain_status_moods():
    from slo_budget import explain_status
    assert "untouched" in explain_status(budget_status(99.9, 1000, 1000))
    assert "Safe to ship" in explain_status(budget_status(99.9, 999_800, 1_000_000))
    assert "SLO missed" in explain_status(budget_status(99.9, 998_000, 1_000_000))
