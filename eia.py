"""Hourly generation by fuel for ISO New England, from the EIA Open Data API.

Source: Form EIA-930, Hourly Electric Grid Monitor.
"""
from __future__ import annotations

import json
import logging
import os
import threading
import time
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import requests

log = logging.getLogger(__name__)

API_URL = "https://api.eia.gov/v2/electricity/rto/fuel-type-data/data/"
RESPONDENT = "ISNE"
EASTERN = ZoneInfo("America/New_York")
CACHE_FILE = Path(__file__).parent / "data" / "cache" / "isne_fuel_mix.json"

REFRESH_SECONDS = 30 * 60
RETRY_SECONDS = 5 * 60
WINDOW_HOURS = 7 * 24

# Chart stacking order, bottom to top.
GROUPS = [
    ("nuclear", "Nuclear", ("NUC",)),
    ("gas", "Natural gas", ("NG",)),
    ("fossil_other", "Oil and coal", ("OIL", "COL")),
    ("other", "Other", ("OTH",)),
    ("hydro", "Hydro", ("WAT",)),
    ("wind", "Wind", ("WND",)),
    ("solar", "Solar", ("SUN", "SNB")),
]
GROUP_LABELS = {key: label for key, label, _ in GROUPS}
RENEWABLE_GROUPS = ("hydro", "wind", "solar")
# Storage re-delivers energy generated earlier, so it is not counted as a source.
STORAGE_CODES = {"BAT", "PS", "UES", "OES"}
_CODE_TO_GROUP = {code: key for key, _, codes in GROUPS for code in codes}


@dataclass
class FuelMix:
    hours: list[datetime]            # start of each hour, Eastern time, naive
    series: dict[str, list[float]]   # group key -> MWh per hour
    shares: dict[str, float]         # group key -> percent of the window's generation
    renewable_share: float           # wind + solar + hydro, percent of the window
    hourly_renewable: list[float]    # percent, per hour
    is_live: bool                    # False when served from the saved copy

    @property
    def start(self) -> datetime:
        return self.hours[0]

    @property
    def end(self) -> datetime:
        return self.hours[-1] + timedelta(hours=1)

    @property
    def greenest(self) -> tuple[datetime, float]:
        i = max(range(len(self.hours)), key=self.hourly_renewable.__getitem__)
        return self.hours[i], self.hourly_renewable[i]

    @property
    def least_green(self) -> tuple[datetime, float]:
        i = min(range(len(self.hours)), key=self.hourly_renewable.__getitem__)
        return self.hours[i], self.hourly_renewable[i]


def summarize(rows: list[dict], window_hours: int = WINDOW_HOURS, is_live: bool = True) -> FuelMix | None:
    """Turn raw EIA rows into per-hour series and shares for the latest window."""
    by_hour: dict[str, dict[str, float]] = {}
    for row in rows:
        code = row.get("fueltype")
        raw = row.get("value")
        if raw is None or code in STORAGE_CODES:
            continue
        try:
            value = max(float(raw), 0.0)
        except (TypeError, ValueError):
            continue
        group = _CODE_TO_GROUP.get(code, "other")
        hour = by_hour.setdefault(row["period"], {})
        hour[group] = hour.get(group, 0.0) + value

    # An hour without both of the region's two largest sources is still being reported.
    periods = sorted(p for p, mix in by_hour.items() if mix.get("gas") and mix.get("nuclear"))
    periods = periods[-window_hours:]
    if not periods:
        return None

    hours = [
        datetime.strptime(p, "%Y-%m-%dT%H").replace(tzinfo=timezone.utc).astimezone(EASTERN).replace(tzinfo=None)
        for p in periods
    ]
    series = {key: [by_hour[p].get(key, 0.0) for p in periods] for key, _, _ in GROUPS}
    hourly_total = [sum(series[key][i] for key in series) for i in range(len(periods))]
    total = sum(hourly_total)
    shares = {key: 100 * sum(values) / total for key, values in series.items()}
    hourly_renewable = [
        100 * sum(series[key][i] for key in RENEWABLE_GROUPS) / hourly_total[i]
        for i in range(len(periods))
    ]
    return FuelMix(
        hours=hours,
        series=series,
        shares=shares,
        renewable_share=sum(shares[key] for key in RENEWABLE_GROUPS),
        hourly_renewable=hourly_renewable,
        is_live=is_live,
    )


def fetch_rows(window_hours: int = WINDOW_HOURS) -> list[dict]:
    """Fetch recent hourly rows. Asks for two extra days because EIA lags about a day."""
    start = datetime.now(timezone.utc) - timedelta(hours=window_hours + 48)
    params = {
        "api_key": os.environ.get("EIA_API_KEY", "DEMO_KEY"),
        "frequency": "hourly",
        "data[0]": "value",
        "facets[respondent][]": RESPONDENT,
        "start": start.strftime("%Y-%m-%dT%H"),
        "sort[0][column]": "period",
        "sort[0][direction]": "asc",
        "length": 5000,
    }
    response = requests.get(API_URL, params=params, timeout=20)
    response.raise_for_status()
    rows = response.json()["response"]["data"]
    if not rows:
        raise ValueError("EIA returned no rows")
    return rows


_lock = threading.Lock()
_state: dict = {"mix": None, "next_check": 0.0}


def get_fuel_mix() -> FuelMix | None:
    """Latest fuel mix, refreshed at most every 30 minutes.

    Falls back to the last saved copy when EIA can't be reached, and to None
    when there is no saved copy either.
    """
    with _lock:
        if time.time() < _state["next_check"]:
            return _state["mix"]
        try:
            rows = fetch_rows()
            mix = summarize(rows)
            if mix is None:
                raise ValueError("EIA rows contained no complete hours")
            CACHE_FILE.parent.mkdir(parents=True, exist_ok=True)
            CACHE_FILE.write_text(json.dumps(rows), encoding="utf-8")
            _state.update(mix=mix, next_check=time.time() + REFRESH_SECONDS)
        except Exception as error:  # network, HTTP, rate limit, or malformed payload
            log.warning("EIA fetch failed: %s", error)
            saved = None
            if CACHE_FILE.exists():
                try:
                    saved = summarize(json.loads(CACHE_FILE.read_text(encoding="utf-8")), is_live=False)
                except (ValueError, KeyError, OSError) as cache_error:
                    log.warning("Saved EIA copy unreadable: %s", cache_error)
            _state.update(mix=saved, next_check=time.time() + RETRY_SECONDS)
        return _state["mix"]
