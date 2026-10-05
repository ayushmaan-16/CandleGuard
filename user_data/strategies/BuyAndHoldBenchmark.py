"""Research-only passive benchmark: buy each pair once and hold to period end."""

from pandas import DataFrame

from freqtrade.strategy import IStrategy


class BuyAndHoldBenchmark(IStrategy):
    INTERFACE_VERSION = 3
    can_short = False
    timeframe = "1h"
    # Match the SMA baseline's first eligible backtest candle.
    startup_candle_count = 50
    process_only_new_candles = True
    use_exit_signal = False
    trailing_stop = False
    stoploss = -0.99
    minimal_roi = {"0": 100.0}

    def populate_indicators(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        return dataframe

    def populate_entry_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        # Freqtrade ignores further entries while a pair is held. This adapter is
        # for finite offline backtests, where open positions are closed at the end.
        dataframe["enter_long"] = 0
        dataframe.loc[dataframe["volume"] > 0, ["enter_long", "enter_tag"]] = (
            1,
            "passive_entry",
        )
        return dataframe

    def populate_exit_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        dataframe["exit_long"] = 0
        return dataframe
