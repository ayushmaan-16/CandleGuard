# Setup verification and research exchange

Checked 1 October 2026 on the Windows host that contains this checkout. These are observed results, not installation instructions.

## Environment

| Check | Result | Meaning |
| --- | --- | --- |
| Git | 2.52.0.windows.1; `origin` points to `ayushmaan-16/CandleGuard` | Local source-control setup works. Repository commit status is tracked by Git, not this dated setup check. |
| Docker client | 29.1.3 | Installed. |
| Docker Compose | v2.40.3-desktop.1 | Installed. |
| Docker daemon | 29.1.3, Linux, Docker Desktop | Responded successfully once queried outside the filesystem sandbox. |
| Container smoke test | Existing `hello-world` image ran successfully | Docker can start Linux containers. |
| WSL2 | Ubuntu-24.04, WSL version 2 | Distribution is installed and started for read-only checks. |
| Python in Ubuntu | 3.12.3 | Available for scripts if needed; Docker remains the preferred Freqtrade runtime. |
| Ubuntu capacity | About 5.8 GiB available RAM and 922 GiB free filesystem space during check | Enough to begin small data and baseline work; watch actual FreqAI memory use. |
| Windows Python / uv | Not found on PowerShell PATH | No blocker for a Docker workflow. |
| Freqtrade image | Official `freqtradeorg/freqtrade` 2026.9, digest `sha256:9d67afb8eb5f4e1210f4fb067efcbd5e005bd4f1c27f6f3888b8b9fc7f9b5199` | Downloaded, version-checked, and pinned in `compose.yaml`. |

The first sandboxed WSL query returned access denied; an escalated read-only query succeeded. A sandboxed Docker query also lacked access to the Docker pipe; an escalated query and container smoke test succeeded. These were tool permission limits, not failed installations.

## Decision: Binance spot for the research phase

Use Binance `BTC/USDT` and `ETH/USDT` **spot**, closed 1-hour candles, and simulated orders. Binance is on [Freqtrade's supported spot exchange list](https://www.freqtrade.io/en/stable/) and Freqtrade documents the `binance` exchange ID in its [exchange notes](https://www.freqtrade.io/en/stable/exchanges/). The [Binance India site](https://www.binance.com/en-IN) advertises its India service and FIU-IND registration. This is evidence for choosing a research venue, not an account-specific eligibility determination.

Local public-network checks returned HTTP 200 for Binance's `exchangeInfo` and hourly `klines` endpoints, plus the checksum for an August 2026 monthly BTCUSDT 1-hour archive file. Binance's [Spot API documentation](https://developers.binance.com/en/docs/products/spot/rest-api) identifies `data-api.binance.vision` as a public-data endpoint, and its [public-data repository](https://github.com/binance/binance-public-data) documents spot monthly archives and checksums. `exchangeInfo` reported both BTCUSDT and ETHUSDT as `TRADING` with `isSpotTradingAllowed: true`, and reported a 5 USDT minimum notional at the time checked. That filter can change, so fetch it again in implementation.

Why this venue: first-class Freqtrade support, public API access from this machine, downloadable history with checksums, and both intended spot pairs. A local INR venue such as CoinDCX could be studied later, but would need a separate Freqtrade compatibility and pair/cost study. Mixing data or fee assumptions from different exchanges would compromise the experiment.

## Limits before implementation

- Public data access does not prove that a particular account can trade or that authenticated APIs are available in India. The initial bot needs no account, API key, or trading capital.
- The public API and both spot pairs were reachable from inside the pinned container during this check; future network and exchange availability can change.
- The seven-day smoke sample and the April 2023–September 2026 research window passed the local candle audit. The full raw history contains one documented exchange-halt gap. Freqtrade file checksums are recorded; Binance monthly archive checksums were not used for this API download.
- Published spot fee examples are not an account-specific schedule. The first baselines use 0.1% per side and a higher effective-cost stress scenario; actual spread and slippage remain unmeasured. Freqtrade [applies a specified backtest fee at entry and exit](https://docs.freqtrade.io/en/stable/backtesting/).
- A Freqtrade runtime is pinned and version-checked. The first non-ML baseline and passive comparisons are documented in [the benchmark report](BASELINE_DEVELOPMENT.md). No paper bot is running.

## Reproducible first data check

The pinned container queried Binance spot markets and returned both `BTC/USDT` and `ETH/USDT` as active. It downloaded 178 hourly candles per pair, from 24 September 2026 00:00 UTC through 1 October 2026 09:00 UTC. Both files passed the audit for duplicates, ordering, hourly gaps, completed candles, finite and valid OHLCV values. The exact checksums and command are in [the smoke manifest](../research/manifests/2026-10-01-smoke.json). The raw Feather files and machine-generated audit remain local and Git-ignored.

From the repository root, the commands are:

```powershell
docker compose run --rm freqtrade --version
docker compose run --rm freqtrade list-pairs --exchange binance --trading-mode spot --base BTC ETH --quote USDT --one-column
docker compose run --rm freqtrade show-config --config /freqtrade/configs/dry_run.example.json
docker compose run --rm freqtrade download-data --config /freqtrade/configs/dry_run.example.json --days 7 --timeframes 1h
docker compose run --rm --entrypoint python freqtrade /freqtrade/research/validate_candles.py --data-dir /freqtrade/user_data/data/binance --output /freqtrade/user_data/data/binance/sample-manifest.json
docker compose run --rm --entrypoint python freqtrade -m unittest discover -s /freqtrade/tests -v
```

The `--days 7` command is an incremental download after data already exist; rerunning it later changes the files and checksums. The tracked smoke manifest describes that one run. Its original files are preserved under the ignored `user_data/snapshots/2026-10-01-smoke/` directory.

## Historical research window

The pinned runtime then downloaded history beginning 1 January 2022 for both pairs. The resulting raw files contain 41,627 hourly candles each, through 1 October 2026 11:00 UTC. Exact file checksums, the download command, and the local frozen snapshot path are in [the history manifest](../research/manifests/2026-10-01-history.json). The raw files remain outside Git; keep a backup if reproducing these exact checksums later matters.

The whole-file audit flags one missing hour for each pair: 24 March 2023 13:00 UTC. [Binance announced](https://www.binance.com/en/support/announcement/detail/813a31506e9f478ea8c1058b425df87a) that spot trading would resume at 14:00 UTC after temporary maintenance. We leave the missing candle absent and exclude the affected interval from the first research window. This is a documented data limitation, not a silent cleaning step.

The interval **1 April 2023 00:00 UTC through 30 September 2026 23:00 UTC** passes the gap, timestamp, and OHLCV checks: 30,696 consecutive candles per pair. Development uses 1 April 2023–31 March 2026. The final 1 April–30 September 2026 holdout is reserved before strategy or model selection. Do not inspect holdout strategy results while adjusting features, horizons, or thresholds.

To repeat the research-window audit against the frozen local snapshot:

```powershell
docker compose run --rm --entrypoint python freqtrade /freqtrade/research/validate_candles.py --data-dir /freqtrade/user_data/snapshots/2026-10-01-history/binance --start-utc 2023-04-01 --end-utc 2026-10-01
```

The next build task is to test additional fill-cost assumptions and risk limits, then define the ML experiment contract before training.
