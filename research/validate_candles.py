"""Audit local Freqtrade OHLCV files before research use."""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd

EXPECTED_COLUMNS = ("date", "open", "high", "low", "close", "volume")
TIMEFRAME = timedelta(hours=1)


def audit_file(
    path: Path,
    pair: str,
    now: datetime,
    start: datetime | None = None,
    end: datetime | None = None,
) -> dict:
    result = {"pair": pair, "file": str(path), "errors": []}
    if not path.is_file():
        result["errors"].append("file_missing")
        return result

    result["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
    frame = pd.read_feather(path)
    result["source_rows"] = len(frame)
    missing_columns = set(EXPECTED_COLUMNS) - set(frame.columns)
    if missing_columns:
        result["errors"].append(f"columns_missing:{','.join(sorted(missing_columns))}")
        return result
    dates = pd.to_datetime(frame["date"], utc=True, errors="coerce")
    if dates.isna().any():
        result["errors"].append("invalid_timestamp")
        return result
    if start is not None or end is not None:
        selected = pd.Series(True, index=frame.index)
        if start is not None:
            selected &= dates >= start
        if end is not None:
            selected &= dates < end
        frame = frame.loc[selected].reset_index(drop=True)
        dates = dates.loc[selected].reset_index(drop=True)
    result["rows"] = len(frame)
    if frame.empty:
        result["errors"].append("empty_window")
        return result
    result["first_open_utc"] = dates.iloc[0].isoformat()
    result["last_open_utc"] = dates.iloc[-1].isoformat()
    if dates.duplicated().any():
        result["errors"].append("duplicate_timestamp")
    if not dates.is_monotonic_increasing:
        result["errors"].append("out_of_order_timestamp")
    if not (
        (dates.dt.minute == 0)
        & (dates.dt.second == 0)
        & (dates.dt.microsecond == 0)
        & (dates.dt.nanosecond == 0)
    ).all():
        result["errors"].append("off_hour_timestamp")
    gaps = dates.diff().iloc[1:]
    irregular = gaps[gaps != pd.Timedelta(TIMEFRAME)]
    if not irregular.empty:
        result["errors"].append("missing_or_irregular_hour")
        result["irregular_interval_count"] = len(irregular)
        result["irregular_interval_examples"] = [
            {
                "previous_open_utc": dates.iloc[index - 1].isoformat(),
                "next_open_utc": dates.iloc[index].isoformat(),
                "elapsed_hours": round(delta / pd.Timedelta(hours=1), 6),
            }
            for index, delta in irregular.iloc[:10].items()
        ]
    if dates.iloc[-1].to_pydatetime() + TIMEFRAME > now:
        result["errors"].append("unfinished_last_candle")

    values = {name: pd.to_numeric(frame[name], errors="coerce") for name in EXPECTED_COLUMNS[1:]}
    if any(not np.isfinite(series.to_numpy(dtype=float)).all() for series in values.values()):
        result["errors"].append("nonfinite_ohlcv")
        return result
    if any((values[name] <= 0).any() for name in ("open", "high", "low", "close")):
        result["errors"].append("nonpositive_price")
    if (values["volume"] < 0).any():
        result["errors"].append("negative_volume")
    if (
        (values["high"] < values["open"])
        | (values["high"] < values["close"])
        | (values["high"] < values["low"])
        | (values["low"] > values["open"])
        | (values["low"] > values["close"])
    ).any():
        result["errors"].append("invalid_ohlc_relationship")
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--start-utc", help="Inclusive candle-open time, e.g. 2023-04-01")
    parser.add_argument("--end-utc", help="Exclusive candle-open time, e.g. 2026-10-01")
    args = parser.parse_args()
    start = pd.to_datetime(args.start_utc, utc=True).to_pydatetime() if args.start_utc else None
    end = pd.to_datetime(args.end_utc, utc=True).to_pydatetime() if args.end_utc else None
    if start is not None and end is not None and start >= end:
        parser.error("--start-utc must be earlier than --end-utc")
    now = datetime.now(timezone.utc)
    checks = [
        audit_file(args.data_dir / f"{pair.replace('/', '_')}-1h.feather", pair, now, start, end)
        for pair in ("BTC/USDT", "ETH/USDT")
    ]
    report = {
        "exchange": "binance",
        "market": "spot",
        "timeframe": "1h",
        "checked_at_utc": now.isoformat(),
        "window_start_utc_inclusive": start.isoformat() if start else None,
        "window_end_utc_exclusive": end.isoformat() if end else None,
        "status": "pass" if all(not check["errors"] for check in checks) else "fail",
        "checks": checks,
    }
    output = json.dumps(report, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(output, encoding="utf-8")
    print(output, end="")
    return 0 if report["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
