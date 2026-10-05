"""A deliberately simple, fixed-rule hourly BTC/ETH benchmark."""

from pandas import DataFrame

from freqtrade.strategy import IStrategy


class SmaCrossBaseline(IStrategy):
    INTERFACE_VERSION = 3
    can_short = False
    timeframe = "1h"
    startup_candle_count = 50
    process_only_new_candles = True
    use_exit_signal = True
    exit_profit_only = False
    trailing_stop = False

    # Fixed before the development backtest; these are benchmark rules, not tuned values.
    stoploss = -0.10
    minimal_roi = {"0": 100.0}

    def populate_indicators(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        dataframe["sma_fast"] = dataframe["close"].rolling(20, min_periods=20).mean()
        dataframe["sma_slow"] = dataframe["close"].rolling(50, min_periods=50).mean()
        return dataframe

    def populate_entry_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        dataframe["enter_long"] = 0
        crossed_up = (
            (dataframe["sma_fast"] > dataframe["sma_slow"])
            & (dataframe["sma_fast"].shift(1) <= dataframe["sma_slow"].shift(1))
            & (dataframe["volume"] > 0)
        )
        dataframe.loc[crossed_up, ["enter_long", "enter_tag"]] = (1, "sma_20_over_50")
        return dataframe

    def populate_exit_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        dataframe["exit_long"] = 0
        crossed_down = (
            (dataframe["sma_fast"] < dataframe["sma_slow"])
            & (dataframe["sma_fast"].shift(1) >= dataframe["sma_slow"].shift(1))
            & (dataframe["volume"] > 0)
        )
        dataframe.loc[crossed_down, ["exit_long", "exit_tag"]] = (1, "sma_20_under_50")
        return dataframe
