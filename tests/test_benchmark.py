"""Reproduce the published results from the two sanitized historical CSV files."""

from decimal import Decimal
from pathlib import Path

import pytest

from src.benchmark import main, summarize


def test_historical_totals_are_separate():
    data = summarize()
    assert len(data) == 9
    for lot, arms, scores in [
        ("0.1 test", "ABC", [8, 17, 17]),
        ("0.2 regression", "BCD", [18, 17, 18]),
        ("0.2 final", "BCD", [19, 19, 19]),
    ]:
        for arm, count in zip(arms, scores, strict=True):
            group = data[lot, arm]
            assert group["tasks"] == f"{count}/20"
            assert group["false"].startswith("0/")
    assert data["0.1 test", "C"]["calls"] == 61
    assert data["0.1 test", "B"]["refusals"] == "6/7"
    assert data["0.2 regression", "C"]["plans"] == "11/13"


def test_final_metrics_and_costs():
    data = summarize()
    for arm, expected_ms, usd, reads in [
        ("B", 805, "0.00006936", 17),
        ("C", 2368.5, "0.00028945", 21),
        ("D", 1193, "0.000132885", 21),
    ]:
        row = data["0.2 final", arm]
        assert row["plans"] == "15/15" and row["rescues"] == "12/12"
        assert row["refusals"] == "4/5" and row["evidence"] == "18/19"
        assert row["median_ms"] == expected_ms
        assert row["mean_usd"] == Decimal(usd)
        assert row["simulated_reads"] == reads


def test_missing_or_duplicate_measurement_fails(tmp_path):
    path = Path(__file__).resolve().parents[1] / "datasets"
    raw = (path / "phase-0.1.csv").read_text().splitlines()
    for change in (raw[:-1], raw + [raw[-1]]):
        (tmp_path / "phase-0.1.csv").write_text("\n".join(change))
        with pytest.raises(ValueError):
            summarize(tmp_path)


def test_cli_labels_provider_and_counts(capsys):
    main()
    out = capsys.readouterr().out
    assert "Ollama" in out and "Nebius" in out and "0.2 final" in out
    assert "12/12" in out
