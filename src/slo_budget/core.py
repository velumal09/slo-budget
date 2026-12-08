"""Core math. Pure functions, no I/O."""
from __future__ import annotations

from dataclasses import dataclass
from typing import List

# Multi-window alert pairs from the Google SRE Workbook (ch. 5).
# (long window hours, short window minutes, burn rate, % of budget consumed, severity)
DEFAULT_ALERTS = [
    (1, 5, 14.4, 2.0, "page"),
    (6, 30, 6.0, 5.0, "page"),
    (72, 360, 1.0, 10.0, "ticket"),
]


def _check_slo(slo: float) -> None:
    if not 0 < slo < 100:
        raise ValueError("slo must be a percentage between 0 and 100 (exclusive)")


def allowed_downtime_seconds(slo: float, window_days: float = 30) -> float:
    """Seconds of full outage the SLO permits over the window."""
    _check_slo(slo)
    if window_days <= 0:
        raise ValueError("window_days must be positive")
    return window_days * 86400 * (1 - slo / 100)


def burn_rate(slo: float, error_ratio: float) -> float:
    """How fast the budget burns. 1.0 means exactly on budget for the window."""
    _check_slo(slo)
    if error_ratio < 0:
        raise ValueError("error_ratio must be >= 0")
    return error_ratio / (1 - slo / 100)


def time_to_exhaustion_hours(slo: float, error_ratio: float, window_days: float = 30,
                             budget_remaining: float = 1.0) -> float:
    """Hours until the remaining budget is gone at the current error ratio.

    budget_remaining is a fraction (1.0 = full budget). Returns inf if no errors.
    """
    if not 0 <= budget_remaining <= 1:
        raise ValueError("budget_remaining must be between 0 and 1")
    rate = burn_rate(slo, error_ratio)
    if rate == 0:
        return float("inf")
    return (window_days * 24 * budget_remaining) / rate


@dataclass
class BudgetStatus:
    slo: float
    total: int
    good: int
    allowed_bad: float
    actual_bad: int
    consumed_pct: float
    remaining_pct: float
    sli: float
    met: bool


def budget_status(slo: float, good: int, total: int) -> BudgetStatus:
    """Budget state from request counts over the window."""
    _check_slo(slo)
    if total <= 0:
        raise ValueError("total must be positive")
    if not 0 <= good <= total:
        raise ValueError("good must be between 0 and total")
    allowed_bad = total * (1 - slo / 100)
    bad = total - good
    consumed = bad / allowed_bad * 100
    return BudgetStatus(
        slo=slo,
        total=total,
        good=good,
        allowed_bad=allowed_bad,
        actual_bad=bad,
        consumed_pct=consumed,
        remaining_pct=100 - consumed,
        sli=good / total * 100,
        met=bad <= allowed_bad,
    )


@dataclass
class AlertRow:
    long_window: str
    short_window: str
    burn_rate: float
    budget_consumed_pct: float
    error_ratio_threshold: float
    severity: str


def burn_rate_table(slo: float, window_days: float = 30) -> List[AlertRow]:
    """Suggested multi-window burn-rate alerts for an SLO.

    The error ratio threshold is burn_rate * (1 - SLO). Rates are scaled when the
    window is not 30 days so that the budget-consumed percentage stays the same.
    """
    _check_slo(slo)
    scale = 30 / window_days
    rows = []
    for long_h, short_m, rate, pct, sev in DEFAULT_ALERTS:
        r = rate * scale
        rows.append(AlertRow(
            long_window=f"{long_h}h",
            short_window=f"{short_m}m",
            burn_rate=round(r, 2),
            budget_consumed_pct=pct,
            error_ratio_threshold=r * (1 - slo / 100),
            severity=sev,
        ))
    return rows


def format_duration(seconds: float) -> str:
    """Human readable duration, e.g. 43m 12s."""
    if seconds == float("inf"):
        return "never"
    seconds = int(round(seconds))
    parts = []
    for unit, size in (("d", 86400), ("h", 3600), ("m", 60), ("s", 1)):
        if seconds >= size or (unit == "s" and not parts):
            n, seconds = divmod(seconds, size)
            parts.append(f"{n}{unit}")
    return " ".join(parts)


def _pct(x: float) -> str:
    """Format a ratio as a percent without trailing noise, e.g. 0.0144 -> 1.44%."""
    return f"{x * 100:.4g}%"


def explain_alert(row: "AlertRow") -> str:
    """One plain-English line for an alert row."""
    action = "pages someone" if row.severity == "page" else "opens a ticket"
    return (f"If {_pct(row.error_ratio_threshold)} of requests fail for {row.long_window} "
            f"(and still over {row.short_window}), you burn {row.budget_consumed_pct:g}% "
            f"of the budget. That {action}.")


def explain_status(st: "BudgetStatus") -> str:
    """One plain-English line for a budget status."""
    if st.consumed_pct <= 0:
        return "No failures yet. The whole error budget is untouched."
    if st.consumed_pct < 50:
        mood = "Plenty of room. Safe to ship."
    elif st.consumed_pct < 80:
        mood = "Getting tight. Ship carefully."
    elif st.consumed_pct <= 100:
        mood = "Nearly out. Slow down risky changes."
    else:
        mood = "SLO missed. Freeze risky releases and fix reliability first."
    return (f"{st.actual_bad:,} failed requests against {st.allowed_bad:,.0f} allowed "
            f"({st.consumed_pct:.0f}% of the budget used). {mood}")
