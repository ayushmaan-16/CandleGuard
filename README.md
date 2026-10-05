# CandleGuard

CandleGuard is a local research project for testing whether selective, cost-aware predictions can improve BTC and ETH spot-trading decisions. The first release will use simulated funds only. Its central question is whether an ML-based policy can beat simple alternatives **after fees and risk are counted**.

**Current status (6 October 2026):** the data pipeline and first non-ML benchmarks work. There is no trained model, running paper bot, or real-money trading. Binance BTC/USDT and ETH/USDT 1-hour candles have been audited. The April–September 2026 final holdout has not been used to evaluate a strategy.

| Development-period comparison | Wallet return | Maximum wallet drawdown |
| --- | ---: | ---: |
| Hold cash | 0% | 0% |
| 20/50-hour moving-average rule | −1.30% | 12.67% |
| Buy and hold BTC/ETH at roughly the rule's average invested amount | +8.43% | 15.84% |

These are simulated results on a 1,000 USDT wallet from April 2023 through March 2026, using a stated 0.1% fee on both entry and exit. The buy-and-hold result comes from buying BTC and ETH once and closing both positions at the preselected backtest end. It is not an ML result, an annual return, or realized profit. See [the full benchmark report](docs/BASELINE_DEVELOPMENT.md) for stakes, higher-cost and higher-exposure scenarios, limitations, and commands.

## How the project works

1. Collect public Binance spot candles and validate their timestamps and prices.
2. Use only information available when a candle closes to form a signal.
3. Backtest with Freqtrade, accounting for entries, exits, fees, and portfolio limits.
4. Compare cash, passive holding, a simple rule, and later an ML policy on declared periods.
5. Reserve a final historical holdout, then observe the selected procedure in paper trading.

Initial scope is BTC/USDT and ETH/USDT spot, closed 1-hour candles, long or cash, and local storage. Four-hour return forecasts are a research candidate; 1- and 8-hour alternatives will be compared on development data. News and social-post inputs are deferred. [The roadmap](docs/ROADMAP.md) defines the phases and completion gates.

Freqtrade supplies exchange integration, candle backtesting, and simulated order state. CandleGuard's own code supplies data checks, strategies, and eventually models and independent risk decisions. The default Compose service only prints the Freqtrade version; it does **not** start a bot.

## Quick start

Prerequisites: Git, Docker Desktop with Linux containers, and Docker Compose. These commands use PowerShell from the repository root and require no exchange account or API key:

```powershell
git clone https://github.com/ayushmaan-16/CandleGuard.git
cd CandleGuard
docker compose run --rm freqtrade --version
docker compose run --rm --entrypoint python freqtrade -m unittest discover -s /freqtrade/tests -v
```

The Freqtrade image is pinned in [compose.yaml](compose.yaml), and [dry_run.example.json](configs/dry_run.example.json) has simulated funds, blank credentials, and a stopped initial state. The [setup notes](docs/SETUP_AND_EXCHANGE.md) explain the verified Windows/WSL environment and Binance choice.

**Historical data and backtest exports are not in Git.** The exact October 2026 candle snapshot and ZIP exports are local under ignored `user_data/` directories. Their paths and SHA-256 hashes are recorded in the [history manifest](research/manifests/2026-10-01-history.json) and [benchmark ledger](research/manifests/2026-10-05-baselines.json). A fresh clone can run the tests immediately, but reproducing the recorded backtests requires that snapshot. A new Binance download may yield different bytes; validate it and record a new manifest before comparing results.

With the frozen snapshot present, materialize the research window and run the first development-only backtest:

```powershell
docker compose run --rm --entrypoint python freqtrade /freqtrade/research/create_window.py
docker compose run --rm freqtrade backtesting --config /freqtrade/configs/dry_run.example.json --strategy SmaCrossBaseline --datadir /freqtrade/user_data/data/binance-research-2023-2026 --timerange 20230401-20260401 --fee 0.001 --cache none
```

The timerange ends before the reserved holdout. Detailed commands for all baseline scenarios are in [the benchmark report](docs/BASELINE_DEVELOPMENT.md). The source tree contains validators in `research/`, strategies in `user_data/strategies/`, tests in `tests/`, and project notes in `docs/`. Local candles, models, databases, and trade exports remain Git-ignored.

## Next milestone

Add realistic spread/slippage scenarios and verify risk-limit behavior; then freeze the feature set, prediction target, chronological folds, and model-selection rules before ML training. A model that fails to improve on cash and passive holding is a valid research finding. Historical backtests do not establish future profitability.
