"""Command line interface."""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict

from . import __version__
from .core import (
    allowed_downtime_seconds,
    budget_status,
    burn_rate,
    burn_rate_table,
    explain_alert,
    explain_status,
    format_duration,
    time_to_exhaustion_hours,
)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="slo-budget", description="SLO error-budget calculator")
    p.add_argument("--version", action="version", version=__version__)
    sub = p.add_subparsers(dest="cmd", required=True)

    b = sub.add_parser("budget", help="allowed downtime for an SLO")
    b.add_argument("--slo", type=float, required=True, help="target in percent, e.g. 99.9")
    b.add_argument("--window-days", type=float, default=30)
    b.add_argument("--json", action="store_true")

    s = sub.add_parser("status", help="budget consumed from request counts")
    s.add_argument("--slo", type=float, required=True)
    s.add_argument("--good", type=int, required=True)
    s.add_argument("--total", type=int, required=True)
    s.add_argument("--json", action="store_true")

    r = sub.add_parser("burn", help="burn rate and time to exhaustion for an error ratio")
    r.add_argument("--slo", type=float, required=True)
    r.add_argument("--error-ratio", type=float, required=True, help="e.g. 0.005 for 0.5%%")
    r.add_argument("--window-days", type=float, default=30)
    r.add_argument("--budget-remaining", type=float, default=1.0, help="fraction, 1.0 = full")
    r.add_argument("--json", action="store_true")

    a = sub.add_parser("alerts", help="suggested multi-window burn-rate alerts")
    a.add_argument("--slo", type=float, required=True)
    a.add_argument("--window-days", type=float, default=30)
    a.add_argument("--json", action="store_true")
    return p


def run(args: argparse.Namespace, out=None) -> int:
    out = out or sys.stdout
    if args.cmd == "budget":
        secs = allowed_downtime_seconds(args.slo, args.window_days)
        data = {"slo": args.slo, "window_days": args.window_days,
                "allowed_downtime_seconds": secs, "allowed_downtime": format_duration(secs)}
        if args.json:
            print(json.dumps(data, indent=2), file=out)
        else:
            print(f"SLO {args.slo}% over {args.window_days:g} days", file=out)
            print(f"Allowed downtime: {format_duration(secs)}", file=out)
    elif args.cmd == "status":
        st = budget_status(args.slo, args.good, args.total)
        if args.json:
            print(json.dumps({**asdict(st), "meaning": explain_status(st)}, indent=2), file=out)
        else:
            print(f"SLI: {st.sli:.4f}% (target {st.slo}%)", file=out)
            print(f"Allowed bad events: {st.allowed_bad:.1f}, actual: {st.actual_bad}", file=out)
            print(f"Budget consumed: {st.consumed_pct:.1f}%, remaining: {st.remaining_pct:.1f}%", file=out)
            print("Status: " + ("OK" if st.met else "SLO MISSED"), file=out)
            print(f"\n{explain_status(st)}", file=out)
        return 0 if st.met else 2
    elif args.cmd == "burn":
        rate = burn_rate(args.slo, args.error_ratio)
        hours = time_to_exhaustion_hours(args.slo, args.error_ratio, args.window_days,
                                         args.budget_remaining)
        data = {"burn_rate": rate, "hours_to_exhaustion": hours}
        if args.json:
            print(json.dumps(data, indent=2), file=out)
        else:
            print(f"Burn rate: {rate:.2f}x", file=out)
            print(f"Budget gone in: {format_duration(hours * 3600)}", file=out)
    elif args.cmd == "alerts":
        rows = burn_rate_table(args.slo, args.window_days)
        if args.json:
            print(json.dumps([{**asdict(r), "meaning": explain_alert(r)} for r in rows], indent=2), file=out)
        else:
            print(f"{'long':>5} {'short':>6} {'burn':>7} {'budget%':>8} {'error ratio >':>14}  severity", file=out)
            for r in rows:
                print(f"{r.long_window:>5} {r.short_window:>6} {r.burn_rate:>6.1f}x "
                      f"{r.budget_consumed_pct:>7.1f}% {r.error_ratio_threshold:>14.6f}  {r.severity}", file=out)
            print("", file=out)
            for r in rows:
                print(f"- {explain_alert(r)}", file=out)
    return 0


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return run(args)
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
