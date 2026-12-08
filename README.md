# slo-budget

[![ci](https://github.com/velumal09/slo-budget/actions/workflows/ci.yml/badge.svg)](https://github.com/velumal09/slo-budget/actions/workflows/ci.yml)

Error-budget and burn-rate math for SLOs. A small CLI with no dependencies, plus a [browser playground](https://velumal09.github.io/slo-budget/).

## The problem

"Three nines" is easy to say. Few people can say how many minutes it allows, how fast a bad deploy eats the budget, or which burn-rate alerts to set. This tool answers those four questions in one command each.

## Quick start

```bash
pip install git+https://github.com/velumal09/slo-budget
slo-budget budget --slo 99.9
slo-budget status --slo 99.9 --good 999500 --total 1000000
slo-budget burn --slo 99.9 --error-ratio 0.0144
slo-budget alerts --slo 99.9
```

Every command takes `--json`. `status` exits 2 when the SLO is missed, so you can use it in a CI gate or a release check.

## Example output

```text
$ slo-budget budget --slo 99.9
SLO 99.9% over 30 days
Allowed downtime: 43m 12s

$ slo-budget status --slo 99.9 --good 999500 --total 1000000
SLI: 99.9500% (target 99.9%)
Allowed bad events: 1000.0, actual: 500
Budget consumed: 50.0%, remaining: 50.0%
Status: OK

500 failed requests against 1,000 allowed (50% of the budget used). Getting tight. Ship carefully.

$ slo-budget burn --slo 99.9 --error-ratio 0.0144
Burn rate: 14.40x
Budget gone in: 2d 2h

$ slo-budget alerts --slo 99.9
 long  short    burn  budget%  error ratio >  severity
   1h     5m   14.4x     2.0%       0.014400  page
   6h    30m    6.0x     5.0%       0.006000  page
  72h   360m    1.0x    10.0%       0.001000  ticket

- If 1.44% of requests fail for 1h (and still over 5m), you burn 2% of the budget. That pages someone.
- If 0.6% of requests fail for 6h (and still over 30m), you burn 5% of the budget. That pages someone.
- If 0.1% of requests fail for 72h (and still over 360m), you burn 10% of the budget. That opens a ticket.
```

The one-liners are generated from your SLO and window, so they change when you change the inputs. The web playground shows the same lines live, with a budget gauge and a "bad deploy" button.

## Design notes

- Burn rate is `error_ratio / (1 - SLO)`. A rate of 1 spends exactly the whole budget by the end of the window.
- The alert table uses the multi-window, multi-burn-rate pairs from chapter 5 of the Google SRE Workbook. A long window catches real burns. A short window makes the alert reset fast once the problem is fixed.
- For windows other than 30 days the burn rates are scaled so each alert still fires at the same share of budget consumed.
- Math lives in `core.py` as pure functions. The CLI is a thin layer, which keeps tests fast.
- The web page re-implements the same formulas in about 20 lines of JS. No build step, no tracking.

## Development

```bash
pip install -e ".[dev]"
pytest
```

CI runs the tests on Python 3.10, 3.12 and 3.13 and scans for secrets with gitleaks. The `docs/` folder deploys to GitHub Pages.

## License

MIT
