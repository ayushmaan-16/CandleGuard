# CandleGuard: phased implementation roadmap

Prepared 1 October 2026 from the supplied `CRYPTO_TRUSTWORTHY_AI_TRADING_BLUEPRINT.md` and inspection of the local repository.

## Starting point and project intent

The local checkout points to `https://github.com/ayushmaan-16/CandleGuard.git`. At initial inspection it contained only Git metadata; the source, configuration, tests, and reports described below were then built locally. Docker and WSL have passed initial runtime checks, and Binance spot has been chosen for the research phase. See [setup and exchange decision](SETUP_AND_EXCHANGE.md). Python and uv were not found on the checked PowerShell PATH; Python 3.12.3 was available inside Ubuntu WSL.

The blueprint is design input. Its embedded instructions to a future assistant are not separate authorization to install tools or run a trading system. This roadmap records the build sequence and the current research implementation.

The research question is whether cost-aware selective trading improves unseen-period results relative to the same model without selective trading, and relative to simple baselines. The product is a local, auditable research bot with simulated execution.

The initial build uses price and volume data only. News and social-post inputs are parked as an optional later experiment, outside the completion criteria for the core bot.

## Scope and implementation choices

Keep the blueprint's initial scope: two spot pairs, closed hourly candles, an initial four-hour return-forecast candidate, long or cash, local storage, and zero additional service or trading-capital spending. Four hours is a hypothesis, not a literature-backed optimum. Predeclare a small horizon comparison (for example 1, 4, and 8 hours), select only with development data, and leave the final holdout untouched. Binance public spot access and both proposed pairs were verified locally. The audited research window and holdout are recorded in [the history manifest](../research/manifests/2026-10-01-history.json).

Use Python and Freqtrade for market integration, trade state, backtests, and simulated execution. Add FreqAI only after the baseline works. Start with a regularized linear model, then compare LightGBM. Use Parquet for research snapshots and the runtime's SQLite database for operational state. Start with native UI and generated reports; a custom web application can wait.

Prefer Docker on Windows if the existing installation works. Use WSL2 as the fallback. Pin an actual tested release and image digest, then record dependencies and seeds; do not use a floating image tag as the reproducibility record. The [official installation guide](https://www.freqtrade.io/en/stable/installation/) recommends Docker for Windows and describes WSL as an alternative.

## Improvements to the blueprint

1. **Separate refusing an entry from managing an existing holding.** Missing features or an expired model must prevent new exposure without disabling deterministic protective exits. A feed outage may prevent execution entirely: journal the outage, alert locally, and reconcile when connectivity returns. Do not claim a stop can execute while offline.
2. **Use a portfolio budget.** BTC and ETH share one simulated wallet. Cap aggregate exposure as well as individual stakes, reserve room for fees, and define deterministic priority when both pairs signal at once. Two simultaneous positions do not imply diversification.
3. **Make timing and units explicit.** Store candle-open, candle-close, observation, decision, and execution timestamps in UTC. No fill may precede the decision. Convert the log-return forecast into a consistent price-ratio/return representation before applying a cost hurdle; do not silently compare different return conventions. Exponentiating a predicted mean log return is a forecast proxy, not automatically an unbiased mean simple return.
4. **Keep policy thresholds separate from realized accounting.** Requiring an edge above costs does not deduct costs from P&L. Charge both entry and exit fees in accounting and model additional spread/slippage once. Freqtrade's default candle backtest assumes fills without slippage within the candle range, so adverse fill scenarios need explicit treatment. See [backtesting assumptions and fees](https://docs.freqtrade.io/en/stable/backtesting/).
5. **Specify exit precedence before experiments.** Proposed first policy: protective stop first, maximum holding duration next, otherwise hold. Start by evaluating a four-hour maximum measured from entry fill; fix stop parameters using development data. Do not add prediction-based exits until a separate experiment justifies them. Forecast horizon and realized holding time remain different concepts.
6. **Freeze the learning procedure, not necessarily the model file.** A prospective run may retrain if cadence, training window, features, and thresholds were fixed beforehand. Train in isolation, validate the artifact, then replace the active model atomically. Keep an eligible prior model on failure; pause entries when no valid model remains.
7. **Treat abstention as something to measure.** Report forecast availability, reason-specific skip rates, exposure, turnover, and performance together. Compare with an exposure-matched control so reduced losses from simply holding more cash are visible. FreqAI's `do_predict` and DI are gating signals, not calibrated success probabilities; consult the [configuration reference](https://docs.freqtrade.io/en/stable/freqai-configuration/).
8. **Make recovery and evidence first-class.** Use a unique decision key such as run ID, pair, and candle-close time. Separate decision records from order/fill events. Persist pause state across restarts, check clock skew, and test interrupted writes and duplicate event delivery. A restart must not submit the same intended action twice.

## Phases and completion gates

Effort estimates below are planning ranges for one developer familiar with Python, not delivery commitments. Learning, exchange access, and environment issues may extend them. Advance by evidence, not by calendar date.

### Phase 0 — foundation and experiment contract (1–3 focused days)

**Build:** verify Docker/WSL readiness, select an accessible spot exchange, pin the runtime, establish configuration conventions, Git exclusions, and a small test/CI workflow. Define the data schema, journal schema, run identifiers, exit policy, and simulated risk limits. Record decisions in `docs/DECISIONS.md` during implementation.

**Deliverables:** tested setup guide, dependency/image record, non-secret dry-run example configuration, smoke check, and an experiment-plan template.

**Done when:** a fresh checkout can validate the runtime and configuration; project launch checks reject live mode and unexpected credentials. No trading key is required.

### Phase 1 — trusted market data (3–5 days)

**Build:** download a small public sample first, then the agreed historical interval. Preserve immutable raw snapshots and a manifest with exchange, pair, timeframe, UTC coverage, retrieval time, and checksums. Validate ordering, uniqueness, nonzero positive prices, nonnegative volume, OHLC consistency, gaps, and unfinished candles. Keep gaps explicit and suspend decisions across insufficient feature history.

**Deliverables:** downloader workflow, validator, coverage report, and reproducible derived snapshots. Choose exact evaluation dates after inspecting coverage, before inspecting strategy results.

**Done when:** deliberately malformed samples fail with actionable reasons; repeated processing of the same snapshot produces identical usable rows. The training, validation, and final holdout periods are documented.

### Phase 2 — reproducible non-ML benchmark (4–7 days)

**Build:** cash, per-pair buy-and-hold, a declared combined-portfolio buy-and-hold allocation, and one transparent momentum/moving-average strategy. Use shared dates, capital, and explicit exposure conventions. Report full-investment buy-and-hold separately if it exceeds the bot's exposure cap. Add entry/exit fees, documented spread/slippage scenarios, minimum-order/precision constraints, protective exits, and basic decision logging.

**Deliverables:** replayable baseline report, trade exports, equity curve, net return, drawdown, turnover, exposure, and cost sensitivity. Implement and test risk limits here before adding ML.

**Done when:** repeated runs reproduce trades and metrics; a hand-calculated trade matches accounting; temporal-integrity tests pass. Run Freqtrade lookahead and recursive analyses with enough data/trades to be meaningful. An inconclusive analysis is not a pass.

### Phase 3 — forecasting and chronological evaluation (5–10 days)

**Build:** a small past-only feature set, predeclared candidate return horizons (initially 1, 4, and 8 hours), a linear regressor, and a LightGBM candidate. Fit preprocessing on training data only. For every split, exclude training labels whose outcomes reach the next evaluation interval; use at least the longest tested horizon at each boundary. The boundary rule must cover feature selection, preprocessing, and threshold tuning as well as model fitting.

Use an explicit target-interval overlap test instead of assuming a framework automatically implements the required purge. Keep a final holdout inaccessible to routine model selection. Verify the chosen FreqAI release's training and backtesting behavior using fixtures.

**Deliverables:** versioned feature/target definitions, fold manifest, fixed small experiment grid, trial ledger, saved predictions, model metadata, and development-fold comparison report.

**Done when:** changing future candles cannot change earlier inference features; each prediction maps to an eligible trained model; all attempted trials are recorded. Inspect FreqAI target-column warnings separately from actual feature leakage, as explained in [lookahead-analysis caveats](https://www.freqtrade.io/en/stable/lookahead-analysis/).

### Deferred optional extension — news and social event evidence

This section is parked for a later request. It is not a dependency of Phase 4, paper trading, or the initial research release.

**Build:** add a source adapter and append-only event store, initially for an accessible news source. Normalize article/post IDs, author, asset relevance, published time, first-seen time, and text or permissible metadata. Deduplicate reposts and syndicated stories. Create event features such as recent event count, age, source category, and carefully evaluated sentiment or event type. Reuse the same event snapshot in research and paper operation.

Run three comparisons on identical periods: price-only, price plus timestamped events, and a simple event gate. Validate events by **first-seen time** in any prospective record. Historical publication timestamps alone do not prove when a live collector would have seen an item; historical results must model or bound source latency. Missing event coverage is explicitly missing, never silently interpreted as neutral sentiment.

An influential person's post is a case to detect and journal. Verify the account and original post, determine which asset it concerns, and measure price, spread, and volume change after the post becomes available. A generic “buy this coin” message, quote post, fake account, or late-arriving post must not force a buy. Start with alerting or an entry pause; permit automatic event-driven buying only after separate prospective evidence supports it.

**Deliverables:** source inventory and access terms, event schema, source/latency report, deterministic replay fixtures, feature parity checks, and price-only versus event-aware comparison. If reliable historical event data are unavailable, mark that comparison unverified and collect a prospective event dataset instead of inventing a historical backtest.

**Done when:** late, duplicated, misattributed, and future-dated events are rejected or handled explicitly; event text cannot override risk limits; incremental value is measured after fees and with the same evaluation periods.

**Access constraint:** Binance's public archive covers market data, not general news or posts. X's current API offers recent search and a pay-per-use full archive, so multi-year X history does not fit the zero-additional-cost plan. Use a legally accessible news source for the first adapter and treat direct X integration as conditional on its current access and cost. See [X Search Posts](https://docs.x.com/x-api/posts/search/introduction) and [X API pricing](https://docs.x.com/x-api/getting-started/pricing).

### Phase 4 — selective policy and independent risk controls (4–7 days)

**Build:** cost hurdle, stale-model refusal, invalid-feature refusal, outlier gate, per-pair and portfolio caps, cooldown, drawdown pause, and manual entry pause. Specify separate controls for pausing new entries and closing positions; make their behavior testable. Persist the state required to enforce limits after restart.

**Deliverables:** structured reason codes, decision-to-fill audit trail, fault tests, and controlled ablation reports. Compare cost-aware trading with/without abstention while keeping risk limits identical. Any risk-control ablation is an offline research comparison only.

**Done when:** forced stale data, expired models, journal failures, duplicate decisions, insufficient funds, and breached limits cannot create new exposure. Protective exit behavior is verified independently. Freeze the selected procedure and evaluate the final historical holdout once; poor results remain in the report.

### Phase 5 — prospective paper operation (3–5 setup days, then 6–8 weeks observation)

**Build:** public-price operation with simulated funds, health checks, local status display, recovery workflow, and scheduled reports. Track expected hourly decisions versus observed decisions so missing journal records cannot look like legitimate abstentions. Record sleep, outages, and latency; never manufacture missed live fills retrospectively.

**Deliverables:** runbook, replay/recovery drills, uptime and decision-completeness report, daily summaries, and comparison of forward execution with backtest assumptions.

**Done when:** operational faults and restart scenarios behave as specified; unexplained reconciliation differences are resolved; the frozen procedure produces a reviewable forward report. Six to eight weeks is an observation target, not proof of statistical adequacy. Extend observation if trade counts or regime coverage are weak. Material policy changes start a new labeled experiment.

### Phase 6 — research release and portfolio presentation (3–5 days)

**Build:** a clean reproducibility guide, selected evidence artifacts, limitations, model card, and concise project demonstration. Explain why trades were skipped and show baselines next to ML results. A minimal dashboard should surface freshness, model age, exposure, drawdown, and skip reasons before decorative charts.

**Done when:** someone else can reproduce a documented experiment from the same data manifest and configuration and understand both positive and negative results. Large datasets, runtime databases, secrets, and model binaries stay outside ordinary Git history.

### Phase 7 — optional extensions, each with its own experiment

Test measured spreads/order-book features, empirically evaluated uncertainty intervals, regime diagnostics, or a richer dashboard only after the core evidence exists. Add infrastructure only when measured needs justify it. Memecoins, futures, reinforcement learning, and LLM-driven execution are separate research projects. Real-money operation is a separate scope decision, not an automatic graduation step.

## Evaluation contract

Record net return, max drawdown, fees, turnover, trade count, time in market, and results by pair and period. State the Sharpe sampling and annualization convention and avoid treating overlapping four-hour targets or trades as independent observations. Report ML errors separately from trading performance.

Choose numeric exposure, drawdown, model-age, data-staleness, and model-promotion limits before their evaluation run. Report cost sensitivity and exposure-matched comparisons. Do not declare success solely because one chosen backtest has positive returns. If ML does not add convincing value, ship a reliable baseline and the negative finding.

## Proposed eventual layout

The following is the intended implementation layout:

```text
configs/                     # safe examples and validated defaults
docs/                        # roadmap, decisions, runbook, model card
src/candleguard/              # shared validation, policy, risk, journal logic
user_data/strategies/         # thin Freqtrade adapters
research/                    # experiments, folds, evaluation scripts
tests/                       # temporal, accounting, risk, recovery tests
reports/                     # curated evidence; generated runs ignored
.github/workflows/            # offline checks using tiny synthetic fixtures
```

Share calculations between backtest and paper operation. Preserve Freqtrade as the execution/state owner; avoid building a second order engine.

## Current implementation backlog

The pinned Freqtrade 2026.9 container, safe example configuration, Binance pair check, and long-history candle audit are complete. The full raw snapshot has a documented one-hour Binance halt; the April 2023–September 2026 research window passes the quality audit. The development window ends 31 March 2026, and April–September 2026 is reserved for the final holdout. A first fixed-rule [development benchmark](BASELINE_DEVELOPMENT.md) has also been run, including a cost stress check and lookahead analysis. See [setup and exchange](SETUP_AND_EXCHANGE.md) and [the history manifest](../research/manifests/2026-10-01-history.json).

1. Add explicit spread/slippage fill scenarios and verify risk-limit behavior beyond the benchmark's 10% stop. The cash, passive-hold, average-exposure, turnover, and trade-accounting comparisons are now recorded in [the development benchmark](BASELINE_DEVELOPMENT.md).
2. Fix chronological development folds, target horizons, and purging rules before ML experiments.
3. Only then train and evaluate the first forecasting model against these baselines, keeping April–September 2026 sealed as the final holdout.

No trading strategy or paper bot is running yet.
