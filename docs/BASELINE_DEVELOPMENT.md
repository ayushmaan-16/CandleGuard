# First non-ML development benchmark

Run on 1 October 2026 with pinned Freqtrade 2026.9. This is a plumbing and comparison benchmark, not a selected profitable strategy or a claim about future returns. The final April–September 2026 holdout was not backtested.

## Fixed rule and timing

`SmaCrossBaseline` uses closed 1-hour BTC/USDT and ETH/USDT candles. It enters long when the 20-candle simple moving average crosses above the 50-candle average, and exits when it crosses below. An independent 10% stop is active. It never shorts, never trains, and uses no future candle in either average. Freqtrade forms a signal after candle close and simulates entry at the next candle open; actual orders may execute later. The first 50 candles are warm-up, so the reported trading interval begins 3 April 2023 at 02:00 UTC.

The simulated starting wallet is 1,000 USDT; each trade stakes 100 USDT, with at most two open trades. Both pairs share the wallet. Market orders are configured. Two positions still open at the end are force-closed for accounting. The data are the frozen, gap-free [research window](../research/manifests/2026-10-01-history.json), materialized by [create_window.py](../research/create_window.py). The resulting local Feather checksums are BTC `fcbc23084b1ea477d55d75015fa37a04951ab50fa2468ac54966a85f324089e5` and ETH `7c3c2122ab892094f0ca6a661c17c956f62de097c91c736470bd761d704942d1`.

## Costs and development results

[Binance's spot fee table](https://www.binance.com/en/fee/trading) lists 0.100% maker/taker for a regular user without a BNB discount. The primary run explicitly charges 0.1% on entry **and** exit using Freqtrade's `--fee 0.001`. The stress run uses `--fee 0.002` as a 0.2%-per-side **effective-cost proxy**, not a claim that Binance charges that fee. [Freqtrade applies `--fee` twice](https://docs.freqtrade.io/en/stable/backtesting/). The stress proxy reduces trade proceeds but does not reproduce actual bid–ask spreads, slippage paths, partial fills, or outages.

| Scenario | Trades | Ending wallet | Return on 1,000 USDT | Max wallet drawdown |
| --- | ---: | ---: | ---: | ---: |
| 0.1% per side | 623 | 986.968 USDT | −1.30% | 12.67% |
| 0.2% per side proxy | 623 | 862.559 USDT | −13.74% | 18.83% |

At 0.1% per side, BTC contributes −13.806 USDT and ETH +0.774 USDT. The difference between the cost scenarios makes turnover and fill assumptions material. It does not imply the ML model will be profitable. The SMA run generated about 124,533 USDT of entry-plus-exit volume on a 1,000 USDT starting wallet over the three-year test, so repeated fees matter.

## Passive comparisons added 5 October 2026

The `BuyAndHoldBenchmark` adapter buys BTC and ETH at the first eligible next-candle open (3 April 2023 03:00 UTC), does not rebalance, and holds until Freqtrade's forced close at 1 April 2026 00:00 UTC. It uses the same frozen candles, starting wallet, market-order assumption, and 0.1%-per-side fee. Its 99% emergency stop was not hit; unlike the SMA rule, it has no routine protective exit. These are development-period comparisons only.

| Approach | Initial stake per pair | Trades | Wallet return | Max wallet drawdown |
| --- | ---: | ---: | ---: | ---: |
| Cash, no interest | 0 USDT | 0 | 0% | 0% |
| SMA 20/50 rule | 100 USDT when signaled | 623 | −1.30% | 12.67% |
| Hold BTC and ETH, average-exposure matched | 51.55 USDT | 2 | +8.43% | 15.84% |
| Hold BTC and ETH, same initial stakes | 100 USDT | 2 | +16.41% | 25.69% |
| Hold BTC and ETH, high exposure | 494 USDT | 2 | +81.19% | 54.09% |

The SMA trade export has 1,575,240 minutes in its backtest period. Summing `stake_amount × trade_duration` across its 623 trades and dividing by that period gives about **103.11 USDT invested on average** (10.31% of the starting wallet). Half of that, rounded to 51.55 USDT, is the stake in each average-exposure-matched hold. This matches time-averaged invested dollars, **not** the sequence of risk or drawdowns: the passive positions stay open continuously, while the SMA positions come and go. The same-initial-stakes hold is continuously invested at about twice the SMA's average amount. The high-exposure hold deliberately exceeds the SMA portfolio's 200 USDT maximum initial stake and should not be read as an equal-risk comparison.

The passive strategies have only two trades, both force-closed at the end. Freqtrade's closed-trade drawdown is therefore 0%; the table uses its **wallet-based** mark-to-market drawdown, which captures the intervening losses while holding. On this rising development period, even the average-exposure-matched passive hold beat the SMA rule. That is evidence against this simple rule on this period, not evidence that an ML model will beat passive holding.

As an accounting spot-check, the SMA export's first BTC trade bought 0.00354 BTC at 28,226.98 USDT and sold it at 28,128.42 USDT. Gross entry was 99.9235092 USDT plus 0.0999235 fee; gross exit was 99.5746068 USDT minus 0.0995746 fee. Net P&L is **−0.5484005 USDT**, matching Freqtrade's −0.54840052 USDT after rounding. Repeating the same arithmetic over all 623 exported trades gave a maximum absolute difference below 0.00000001 USDT.

## Reproduce locally

Run from the repository root with the frozen local snapshot present. Every backtest command uses only the development period (`20230401-20260401`); the 50-candle warm-up shifts the first eligible trading candle to 3 April. Results and trade exports are local under the ignored `user_data/backtest_results/` directory.

```powershell
docker compose run --rm --entrypoint python freqtrade /freqtrade/research/create_window.py
docker compose run --rm freqtrade backtesting --config /freqtrade/configs/dry_run.example.json --strategy SmaCrossBaseline --datadir /freqtrade/user_data/data/binance-research-2023-2026 --timerange 20230401-20260401 --fee 0.001 --cache none --export trades --backtest-directory /freqtrade/user_data/backtest_results/baseline-dev
docker compose run --rm freqtrade backtesting --config /freqtrade/configs/dry_run.example.json --strategy SmaCrossBaseline --datadir /freqtrade/user_data/data/binance-research-2023-2026 --timerange 20230401-20260401 --fee 0.002 --cache none --export trades --backtest-directory /freqtrade/user_data/backtest_results/baseline-dev-stress
docker compose run --rm freqtrade backtesting --config /freqtrade/configs/dry_run.example.json --strategy BuyAndHoldBenchmark --datadir /freqtrade/user_data/data/binance-research-2023-2026 --timerange 20230401-20260401 --fee 0.001 --stake-amount 51.55 --cache none --export trades --backtest-directory /freqtrade/user_data/backtest_results/buyhold-exposure-matched
docker compose run --rm freqtrade backtesting --config /freqtrade/configs/dry_run.example.json --strategy BuyAndHoldBenchmark --datadir /freqtrade/user_data/data/binance-research-2023-2026 --timerange 20230401-20260401 --fee 0.001 --cache none --export trades --backtest-directory /freqtrade/user_data/backtest_results/buyhold-matched
docker compose run --rm freqtrade backtesting --config /freqtrade/configs/dry_run.example.json --strategy BuyAndHoldBenchmark --datadir /freqtrade/user_data/data/binance-research-2023-2026 --timerange 20230401-20260401 --fee 0.001 --stake-amount 494 --cache none --export trades --backtest-directory /freqtrade/user_data/backtest_results/buyhold-high-exposure
```

The [benchmark ledger](../research/manifests/2026-10-05-baselines.json) records the five run results and SHA-256 hashes of their local trade exports. Exact replay also requires the pinned image, configuration, strategies, and local candle snapshot.

Seven local tests pass, including a check that changing future prices does not change earlier indicators. Freqtrade's lookahead analysis sampled 20 signals and reported no bias; this is evidence for the current baseline, not a proof about every future strategy. No live or paper bot was started.
