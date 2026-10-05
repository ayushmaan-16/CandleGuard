"""Failure cases that must not enter a trading experiment."""

from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import pandas as pd

from research.validate_candles import audit_file


class CandleAuditTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = TemporaryDirectory()
        self.path = Path(self.temp.name) / "BTC_USDT-1h.feather"
        self.now = datetime(2026, 10, 1, 12, 30, tzinfo=timezone.utc)
        self.frame = pd.DataFrame(
            {
                "date": pd.to_datetime(["2026-10-01T10:00:00Z", "2026-10-01T11:00:00Z"]),
                "open": [100.0, 101.0],
                "high": [102.0, 103.0],
                "low": [99.0, 100.0],
                "close": [101.0, 102.0],
                "volume": [5.0, 4.0],
            }
        )

    def tearDown(self) -> None:
        self.temp.cleanup()

    def audit(self) -> list[str]:
        self.frame.to_feather(self.path)
        return audit_file(self.path, "BTC/USDT", self.now)["errors"]

    def test_valid_closed_candles(self) -> None:
        self.assertEqual(self.audit(), [])

    def test_duplicate_and_gap_are_rejected(self) -> None:
        self.frame.loc[1, "date"] = self.frame.loc[0, "date"]
        self.assertIn("duplicate_timestamp", self.audit())
        self.frame.loc[1, "date"] = pd.Timestamp("2026-10-01T12:00:00Z")
        self.frame.to_feather(self.path)
        result = audit_file(self.path, "BTC/USDT", self.now)
        self.assertIn("missing_or_irregular_hour", result["errors"])
        self.assertEqual(result["irregular_interval_count"], 1)
        self.assertEqual(result["irregular_interval_examples"][0]["elapsed_hours"], 2.0)

    def test_bad_ohlc_and_unfinished_candle_are_rejected(self) -> None:
        self.frame.loc[1, "high"] = 99.0
        self.assertIn("invalid_ohlc_relationship", self.audit())
        self.frame.loc[1, "high"] = 103.0
        self.frame.loc[1, "date"] = pd.Timestamp("2026-10-01T12:00:00Z")
        self.assertIn("unfinished_last_candle", self.audit())

    def test_bad_price_and_volume_are_rejected(self) -> None:
        self.frame.loc[1, "close"] = 0.0
        self.frame.loc[1, "volume"] = -1.0
        errors = self.audit()
        self.assertIn("nonpositive_price", errors)
        self.assertIn("negative_volume", errors)

    def test_window_excludes_earlier_gap_without_changing_raw_file(self) -> None:
        self.frame.loc[1, "date"] = pd.Timestamp("2026-10-01T12:00:00Z")
        self.frame.to_feather(self.path)
        result = audit_file(
            self.path,
            "BTC/USDT",
            datetime(2026, 10, 1, 14, 0, tzinfo=timezone.utc),
            start=datetime(2026, 10, 1, 12, 0, tzinfo=timezone.utc),
        )
        self.assertEqual(result["source_rows"], 2)
        self.assertEqual(result["rows"], 1)
        self.assertEqual(result["errors"], [])


if __name__ == "__main__":
    unittest.main()
