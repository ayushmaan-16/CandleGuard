"""Materialize the predeclared, gap-free research window from the frozen snapshot."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from validate_candles import audit_file


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "research/manifests/2026-10-01-history.json"
OUTPUT_DIR = ROOT / "user_data/data/binance-research-2023-2026"


def main() -> int:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    window = manifest["research_window"]
    start = pd.Timestamp(window["start_utc_inclusive"])
    end = pd.Timestamp(window["end_utc_exclusive"])
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    results = []

    for item in manifest["files"]:
        source = ROOT / item["file"]
        actual_hash = hashlib.sha256(source.read_bytes()).hexdigest()
        if actual_hash != item["sha256"]:
            raise ValueError(f"Frozen source checksum mismatch: {source}")
        frame = pd.read_feather(source)
        dates = pd.to_datetime(frame["date"], utc=True)
        subset = frame.loc[(dates >= start) & (dates < end)].reset_index(drop=True)
        if len(subset) != item["research_window_rows"]:
            raise ValueError(f"Unexpected candle count for {item['pair']}")
        target = OUTPUT_DIR / source.name
        subset.to_feather(target)
        result = audit_file(target, item["pair"], datetime.now(timezone.utc))
        if result["errors"]:
            raise ValueError(f"Research window failed audit: {result}")
        results.append(result)

    report = {
        "source_manifest": str(MANIFEST),
        "window_start_utc_inclusive": start.isoformat(),
        "window_end_utc_exclusive": end.isoformat(),
        "status": "pass",
        "checks": results,
    }
    (OUTPUT_DIR / "window-manifest.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
