import json
from datetime import datetime

import pytest

import eia


def row(period, fuel, value):
    return {"period": period, "fueltype": fuel, "value": str(value)}


def test_shares_exclude_storage_and_count_integrated_solar_as_solar():
    rows = [
        row("2026-12-22T04", "NG", 50),
        row("2026-12-22T04", "NUC", 30),
        row("2026-12-22T04", "WND", 10),
        row("2026-12-22T04", "WAT", 5),
        row("2026-12-22T04", "SUN", 3),
        row("2026-12-22T04", "SNB", 2),
        row("2026-12-22T04", "BAT", 40),
        row("2026-12-22T04", "PS", 60),
    ]

    mix = eia.summarize(rows)

    assert mix.shares["gas"] == pytest.approx(50)
    assert mix.shares["solar"] == pytest.approx(5)
    assert mix.renewable_share == pytest.approx(20)
    assert sum(mix.shares.values()) == pytest.approx(100)


def test_hours_are_eastern_and_partly_reported_hours_are_dropped():
    rows = [
        row("2026-12-22T04", "NG", 50),
        row("2026-12-22T04", "NUC", 30),
        row("2026-12-22T04", "WND", 20),
        # Next hour has no gas or nuclear yet, so it would read as 100% renewable.
        row("2026-12-22T05", "WND", 20),
    ]

    mix = eia.summarize(rows)

    assert mix.hours == [datetime(2026, 12, 21, 23)]
    assert mix.least_green[1] == pytest.approx(20)


def test_window_keeps_only_the_latest_hours():
    rows = []
    for hour in range(5):
        rows += [row(f"2026-12-22T{hour:02d}", "NG", 60), row(f"2026-12-22T{hour:02d}", "NUC", 40)]

    mix = eia.summarize(rows, window_hours=2)

    assert mix.hours == [datetime(2026, 12, 21, 22), datetime(2026, 12, 21, 23)]


def test_saved_copy_is_served_and_flagged_when_eia_is_unreachable(tmp_path, monkeypatch):
    saved = tmp_path / "isne_fuel_mix.json"
    saved.write_text(json.dumps([row("2026-12-22T04", "NG", 70), row("2026-12-22T04", "NUC", 30)]))
    monkeypatch.setattr(eia, "CACHE_FILE", saved)
    monkeypatch.setattr(eia, "_state", {"mix": None, "next_check": 0.0})

    def unreachable():
        raise ConnectionError("no network")

    monkeypatch.setattr(eia, "fetch_rows", unreachable)

    mix = eia.get_fuel_mix()

    assert mix is not None
    assert mix.is_live is False
    assert mix.shares["gas"] == pytest.approx(70)


def test_no_data_at_all_returns_none(tmp_path, monkeypatch):
    monkeypatch.setattr(eia, "CACHE_FILE", tmp_path / "missing.json")
    monkeypatch.setattr(eia, "_state", {"mix": None, "next_check": 0.0})

    def unreachable():
        raise ConnectionError("no network")

    monkeypatch.setattr(eia, "fetch_rows", unreachable)

    assert eia.get_fuel_mix() is None
