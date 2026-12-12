# DriftGuard validation results

Calibration only uses data before the cut-off (2025-01-01; 2024-07-01 for shock_aug2024). Synthetic scenarios: mean over 5 seeds (0-4). Real scenarios: one run on actual strategy PnL. Allocation decided at close t applies to the trade opened at t.

Columns: max drawdown, net return, Sharpe, Sortino (annualised, 365 d), average allocation, detection delay (days after the injected problem starts until the system first cuts), false alarms (cuts started while the strategy was healthy), missed recovery (PnL forgone after the problem ended, + = forgone gain), days back to 100%, shock-window return (real scenarios), DriftGuard cut hit rate (share of cuts that saved money vs the twin over the next 30 days).

## short_straddle

| scenario | system | maxDD | net ret | Sharpe | Sortino | avg alloc | detect delay | false alarms | missed recov. | days to 100% | shock window | cut hit rate |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| healthy | none | 15.2% | 289.9% | 3.47 | 3.49 | 100.0% | — | 0.00 | — | — | — | — |
| healthy | trailing15 | 16.3% | 271.7% | 3.37 | 3.35 | 96.6% | — | 0.80 | — | — | — | — |
| healthy | ma50 | 13.6% | 93.8% | 2.40 | 1.70 | 48.3% | — | 24.00 | — | — | — | — |
| healthy | **driftguard** | 12.5% | 211.2% | 3.19 | 3.13 | 85.9% | — | 5.00 | — | — | — | 12.5% |
| temp_drawdown | none | 16.1% | 235.5% | 3.08 | 3.12 | 100.0% | — | 0.00 | 0.0% | 0.00 | — | — |
| temp_drawdown | trailing15 | 17.2% | 216.3% | 2.95 | 2.94 | 95.8% | 205.25 | 0.00 | 6.8% | 6.00 | — | — |
| temp_drawdown | ma50 | 14.5% | 66.8% | 1.85 | 1.33 | 48.3% | 50.00 | 6.00 | 51.9% | 0.00 | — | — |
| temp_drawdown | **driftguard** | 13.3% | 156.5% | 2.69 | 2.61 | 81.1% | 15.60 | 0.20 | 29.0% | 54.60 | — | 15.3% |
| decay | none | 37.3% | 51.7% | 1.08 | 1.09 | 100.0% | — | 0.00 | — | — | — | — |
| decay | trailing15 | 31.9% | 57.6% | 1.23 | 1.20 | 89.0% | 93.40 | 0.40 | — | — | — | — |
| decay | ma50 | 27.3% | 23.3% | 0.77 | 0.55 | 48.3% | 0.00 | 14.00 | — | — | — | — |
| decay | **driftguard** | 14.1% | 81.8% | 2.13 | 1.83 | 56.0% | 34.00 | 1.60 | — | — | — | 38.9% |
| recovery | none | 15.3% | 207.0% | 2.86 | 2.89 | 100.0% | — | 0.00 | 0.0% | 0.00 | — | — |
| recovery | trailing15 | 16.8% | 191.7% | 2.76 | 2.74 | 95.8% | 182.67 | 0.00 | 5.5% | 0.00 | — | — |
| recovery | ma50 | 13.6% | 81.4% | 2.16 | 1.54 | 48.3% | 0.00 | 0.00 | 57.7% | 12.00 | — | — |
| recovery | **driftguard** | 12.5% | 132.4% | 2.42 | 2.33 | 79.8% | 24.20 | 0.00 | 31.2% | 46.80 | — | 16.2% |
| shock_2025_26 | none | 14.8% | 34.9% | 1.05 | 0.95 | 100.0% | — | — | — | — | -7.5% | — |
| shock_2025_26 | trailing15 | 14.8% | 34.9% | 1.05 | 0.95 | 100.0% | — | — | — | — | -7.5% | — |
| shock_2025_26 | ma50 | 8.4% | 56.5% | 2.65 | 1.72 | 48.3% | — | — | — | — | 0.0% | — |
| shock_2025_26 | **driftguard** | 17.7% | 9.8% | 0.46 | 0.36 | 63.6% | — | — | — | — | -4.1% | 30.0% |
| shock_aug2024 | none | 9.8% | 24.1% | 2.49 | 2.52 | 100.0% | — | — | — | — | -7.1% | — |
| shock_aug2024 | trailing15 | 9.8% | 24.1% | 2.49 | 2.52 | 100.0% | — | — | — | — | -7.1% | — |
| shock_aug2024 | ma50 | 7.1% | 31.6% | 4.02 | 3.29 | 67.4% | — | — | — | — | -1.8% | — |
| shock_aug2024 | **driftguard** | 8.4% | 13.9% | 1.82 | 1.68 | 73.6% | — | — | — | — | -7.1% | 0.0% |

## trend

| scenario | system | maxDD | net ret | Sharpe | Sortino | avg alloc | detect delay | false alarms | missed recov. | days to 100% | shock window | cut hit rate |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| healthy | none | 66.3% | -16.9% | -0.01 | -0.02 | 100.0% | — | 0.00 | — | — | — | — |
| healthy | trailing15 | 52.4% | -1.9% | 0.08 | 0.10 | 61.5% | — | 9.20 | — | — | — | — |
| healthy | ma50 | 46.1% | 10.8% | 0.26 | 0.29 | 48.3% | — | 24.00 | — | — | — | — |
| healthy | **driftguard** | 55.1% | -4.6% | -0.25 | -0.15 | 60.3% | — | 3.80 | — | — | — | 58.1% |
| temp_drawdown | none | 71.0% | -28.5% | -0.14 | -0.21 | 100.0% | — | 0.00 | 0.0% | 0.00 | — | — |
| temp_drawdown | trailing15 | 55.3% | -12.2% | -0.06 | -0.06 | 59.9% | 13.40 | 2.20 | 3.4% | 16.80 | — | — |
| temp_drawdown | ma50 | 52.4% | -4.7% | 0.07 | 0.10 | 48.3% | 50.00 | 6.00 | 10.1% | 0.00 | — | — |
| temp_drawdown | **driftguard** | 53.4% | -6.8% | -0.18 | -0.09 | 55.6% | 8.40 | 1.00 | 3.0% | 131.60 | — | 62.3% |
| decay | none | 71.4% | -57.3% | -0.59 | -0.87 | 100.0% | — | 0.00 | — | — | — | — |
| decay | trailing15 | 61.0% | -47.7% | -0.55 | -0.59 | 55.9% | 36.80 | 5.20 | — | — | — | — |
| decay | ma50 | 50.8% | -19.5% | -0.14 | -0.12 | 48.3% | 0.00 | 14.00 | — | — | — | — |
| decay | **driftguard** | 58.1% | -37.6% | -0.74 | -0.75 | 54.1% | 62.00 | 2.00 | — | — | — | 67.6% |
| recovery | none | 71.0% | -29.9% | -0.16 | -0.24 | 100.0% | — | 0.00 | 0.0% | 0.00 | — | — |
| recovery | trailing15 | 53.2% | -5.0% | 0.01 | 0.04 | 60.7% | 14.00 | 0.00 | 0.7% | 10.60 | — | — |
| recovery | ma50 | 46.5% | 5.7% | 0.20 | 0.23 | 48.3% | 0.00 | 0.00 | 4.8% | 12.00 | — | — |
| recovery | **driftguard** | 53.0% | -3.3% | -0.16 | -0.07 | 57.1% | 21.00 | 0.00 | 1.5% | 120.00 | — | 65.1% |
| shock_2025_26 | none | 58.1% | -3.9% | 0.18 | 0.26 | 100.0% | — | — | — | — | 21.9% | — |
| shock_2025_26 | trailing15 | 55.3% | -34.1% | -0.38 | -0.44 | 70.6% | — | — | — | — | 0.0% | — |
| shock_2025_26 | ma50 | 34.5% | -24.8% | -0.46 | -0.42 | 48.3% | — | — | — | — | 0.0% | — |
| shock_2025_26 | **driftguard** | 43.4% | 19.8% | 0.43 | 0.57 | 82.0% | — | — | — | — | 18.0% | 100.0% |
| shock_aug2024 | none | 49.1% | -11.8% | -0.22 | -0.31 | 100.0% | — | — | — | — | -22.0% | — |
| shock_aug2024 | trailing15 | 27.4% | 13.8% | 0.81 | 1.17 | 67.4% | — | — | — | — | -1.0% | — |
| shock_aug2024 | ma50 | 17.6% | 25.4% | 1.34 | 1.89 | 67.4% | — | — | — | — | -4.8% | — |
| shock_aug2024 | **driftguard** | 33.6% | -14.3% | -0.77 | -0.75 | 46.2% | — | — | — | — | -18.0% | 50.0% |

## Calibration

- short_straddle, before 2025-01-01: baseline 1370 days, mean 0.213%/day, sd 1.06%; CUSUM h=14.79; edge ref p=0.97, re-entry bar=0.87; risk thresholds WATCH/HIGH/CRIT = 0.270, 0.579, 0.755; regime edge p = CALM: 1.00, STRESS: 0.47, TRENDING: 1.00
- short_straddle, before 2024-07-01: baseline 1186 days, mean 0.227%/day, sd 1.08%; CUSUM h=15.45; edge ref p=0.98, re-entry bar=0.88; risk thresholds WATCH/HIGH/CRIT = 0.253, 0.601, 0.762; regime edge p = CALM: 1.00, STRESS: 0.67, TRENDING: 1.00
- trend, before 2025-01-01: baseline 1371 days, mean 0.033%/day, sd 3.10%; CUSUM h=10.70; edge ref p=0.54, re-entry bar=0.50; risk thresholds WATCH/HIGH/CRIT = 0.400, 0.558, 0.685; regime edge p = CALM: 0.36, STRESS: 0.82, TRENDING: 0.63
- trend, before 2024-07-01: baseline 1187 days, mean 0.043%/day, sd 3.16%; CUSUM h=10.55; edge ref p=0.55, re-entry bar=0.50; risk thresholds WATCH/HIGH/CRIT = 0.305, 0.460, 0.592; regime edge p = CALM: 0.46, STRESS: 0.82, TRENDING: 0.54

## Where DriftGuard loses (read this before pitching)

1. **Real data, short straddle, 2025-26: DriftGuard is the worst system on return.** Net return +9.8% against +34.9% with no control, and max drawdown 17.7% against 14.8%. 7 of its 10 cuts missed gains (cut hit rate 30%). It did soften the Dec 2026 crash window (-4.1% vs -7.5%), but it cut too early in March–April 2025 and stayed out while the strategy recovered.
2. **Real data, Aug 2024 shock: no help.** On the straddle the shock window was -7.1%, the same as no control, because the first cut came on 5 Aug itself and the loss had already happened. On trend it cut on 8 Aug, at the bottom, and missed the rebound (-14.3% vs -11.8%).
3. **A plain MA(50) filter beats DriftGuard on both real-data straddle windows.** On synthetic scenarios, though, MA(50) is just noise: it fires 24 false alarms on the healthy path and gives up most of the return. That is because the synthetic PnL is not tied to BTC price.
4. **False alarms on a healthy straddle: about 5 cuts in 2 years.** These cost 27% of the no-control return (+211% vs +290%). The WATCH threshold (90th percentile of healthy risk) is sensitive by design.
5. **Recovery is slow.** After a 30-day temporary drawdown it takes 47–55 days to return to 100% on the straddle and 120–130 days on trend. The missed gains after the problem ends are +29% to +31% on the straddle. This is the price of the asymmetric "fast cut, slow restore" design.
6. **Trend strategy: the edge is too weak to measure.** The baseline is about 0.03%/day on a 2.7%/day standard deviation. On the decay scenario DriftGuard took 62 days to react and lost more than MA(50). For a strategy like this, the detectors cannot separate decay from noise.
7. **The first design was wrong and I changed it once.** v1 used an absolute 0.80 edge bar, which made a low-Sharpe strategy (trend) look broken all the time. v2 measures the edge relative to each strategy's own baseline. v1 results are kept in v1_absolute_edge_bar/. The change was made after seeing test results, so treat the trend numbers as partly in-sample for the design.

## Where it helps

- **Persistent decay on the straddle** (the case it is built for). Max drawdown falls from 37.3% to 14.1%, Sharpe rises from 1.08 to 2.13 and net return from +52% to +82%. It reacts in about 34 days and raises about 1.6 false alarms before the decay starts.
- **Lower drawdown on every synthetic straddle scenario**: about 12–14% against 15–17% with no control or the trailing stop.
- **Detection delay on the 30-day temporary drawdown**: about 16 days (straddle) and about 8 days (trend). The 15% trailing stop takes over 200 days or never fires.
- **Real 2025-26 trend**: +19.8% against -3.9% with no control, and max drawdown 43% against 58%. Its single cut (June 2026) saved 10.8%.

## Model limits

- Option prices are Black-Scholes on DVOL, a 30-day index, used for 1-day options. Real 1-day implied volatility and skew differ.
- Funding is ignored for trend.
- The daily HMM regimes before 2025 are in-sample for the HMM itself.
- Synthetic scenarios bootstrap the baseline PnL, so they break the link between strategy PnL and market regime.
