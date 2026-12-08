"""SLO error-budget and burn-rate math."""
from .core import (
    allowed_downtime_seconds,
    budget_status,
    burn_rate,
    burn_rate_table,
    time_to_exhaustion_hours,
    format_duration,
)

__all__ = [
    "allowed_downtime_seconds",
    "budget_status",
    "burn_rate",
    "burn_rate_table",
    "time_to_exhaustion_hours",
    "format_duration",
]
__version__ = "0.1.0"
