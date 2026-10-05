"""Check baseline signals and their past-only indicator calculation."""

import unittest

import pandas as pd

from user_data.strategies.SmaCrossBaseline import SmaCrossBaseline


class SmaBaselineTests(unittest.TestCase):
    def make_frame(self) -> pd.DataFrame:
        return pd.DataFrame(
            {"close": [100.0] * 55 + [110.0] * 30 + [90.0] * 35, "volume": [1.0] * 120}
        )

    def test_signals_follow_completed_history(self) -> None:
        strategy = SmaCrossBaseline({})
        frame = strategy.populate_indicators(self.make_frame(), {})
        frame = strategy.populate_entry_trend(frame, {})
        frame = strategy.populate_exit_trend(frame, {})
        self.assertEqual(frame.loc[:49, "enter_long"].sum(), 0)
        self.assertEqual(frame["enter_long"].sum(), 1)
        self.assertEqual(frame["exit_long"].sum(), 1)
        self.assertLess(
            frame.index[frame["enter_long"] == 1][0],
            frame.index[frame["exit_long"] == 1][0],
        )

    def test_future_prices_do_not_change_earlier_indicators(self) -> None:
        strategy = SmaCrossBaseline({})
        first = self.make_frame()
        changed = self.make_frame()
        changed.loc[90:, "close"] = 10000.0
        first = strategy.populate_indicators(first, {})
        changed = strategy.populate_indicators(changed, {})
        pd.testing.assert_frame_equal(
            first.loc[:89, ["sma_fast", "sma_slow"]],
            changed.loc[:89, ["sma_fast", "sma_slow"]],
        )


if __name__ == "__main__":
    unittest.main()
