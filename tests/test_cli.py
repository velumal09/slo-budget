import pytest
import json

from slo_budget.cli import main


def test_budget_text(capsys):
    assert main(["budget", "--slo", "99.9"]) == 0
    assert "43m 12s" in capsys.readouterr().out


def test_budget_json(capsys):
    main(["budget", "--slo", "99.95", "--window-days", "30", "--json"])
    data = json.loads(capsys.readouterr().out)
    assert data["allowed_downtime_seconds"] == pytest.approx(1296)


def test_status_exit_code_when_missed(capsys):
    assert main(["status", "--slo", "99.9", "--good", "998000", "--total", "1000000"]) == 2
    assert "SLO MISSED" in capsys.readouterr().out


def test_alerts_table(capsys):
    assert main(["alerts", "--slo", "99.9"]) == 0
    out = capsys.readouterr().out
    assert "14.4x" in out and "page" in out


def test_invalid_input_returns_1(capsys):
    assert main(["budget", "--slo", "120"]) == 1
    assert "error:" in capsys.readouterr().err
