# DriftGuard validation results

Calibration only uses data before the cut-off (2025-01-01; 2024-07-01 for shock_aug2024). Synthetic scenarios: mean over 5 seeds (0-4). Real scenarios: one run on actual strategy PnL. Allocation decided at close t applies to the trade opened at t.

Columns: max drawdown, net return, Sharpe, Sortino (annualised, 365 d), average allocation, detection delay (days after the injected problem starts until the system first cuts), false alarms (cuts started while the strategy was healthy), missed recovery (PnL forgone after the problem ended, + = forgone gain), days back to 100%, shock-window return (real scenarios), DriftGuard cut hit rate (share of cuts that saved money vs the twin over the next 30 days).

## short_straddle

| scenario | system | maxDD | net ret | Sharpe | Sortino | avg alloc | detect delay | false alarms | missed recov. | days to 100% | shock window | cut hit rate |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| healthy | none | 15.2% | 289.9% | 3.47 | 3.49 | 100.0% | — | 0.00 | — | — | — | — |
| healthy | trailing15 | 16.3% | 271.7% | 3.37 | 3.35 | 96.6% | — | 0.80 | — | — | — | — |
| healthy | ma50 | 13.6% | 93.8% | 2.40 | 1.70 | 48.3% | — | 24.00 | — | — | — | — |
| healthy | **driftguard** | 12.3% | 219.9% | 3.23 | 3.19 | 87.6% | — | 5.20 | — | — | — | 12.7% |
| temp_drawdown | none | 16.1% | 235.5% | 3.08 | 3.12 | 100.0% | — | 0.00 | 0.0% | 0.00 | — | — |
| temp_drawdown | trailing15 | 17.2% | 216.3% | 2.95 | 2.94 | 95.8% | 205.25 | 0.00 | 6.8% | 6.00 | — | — |
| temp_drawdown | ma50 | 14.5% | 66.8% | 1.85 | 1.33 | 48.3% | 50.00 | 6.00 | 51.9% | 0.00 | — | — |
| temp_drawdown | **driftguard** | 13.0% | 163.1% | 2.73 | 2.67 | 82.8% | 16.00 | 0.40 | 26.3% | 53.00 | — | 15.4% |
| decay | none | 37.3% | 51.7% | 1.08 | 1.09 | 100.0% | — | 0.00 | — | — | — | — |
| decay | trailing15 | 31.9% | 57.6% | 1.23 | 1.20 | 89.0% | 93.40 | 0.40 | — | — | — | — |
| decay | ma50 | 27.3% | 23.3% | 0.77 | 0.55 | 48.3% | 0.00 | 14.00 | — | — | — | — |
| decay | **driftguard** | 14.6% | 82.2% | 2.11 | 1.82 | 57.9% | 34.80 | 2.00 | — | — | — | 46.7% |
| recovery | none | 15.3% | 207.0% | 2.86 | 2.89 | 100.0% | — | 0.00 | 0.0% | 0.00 | — | — |
| recovery | trailing15 | 16.8% | 191.7% | 2.76 | 2.74 | 95.8% | 182.67 | 0.00 | 5.5% | 0.00 | — | — |
| recovery | ma50 | 13.6% | 81.4% | 2.16 | 1.54 | 48.3% | 0.00 | 0.00 | 57.7% | 12.00 | — | — |
| recovery | **driftguard** | 12.3% | 139.9% | 2.51 | 2.42 | 81.1% | 24.40 | 0.00 | 27.4% | 42.60 | — | 14.9% |
| shock_2025_26 | none | 14.8% | 34.9% | 1.05 | 0.95 | 100.0% | — | — | — | — | -7.5% | — |
| shock_2025_26 | trailing15 | 14.8% | 34.9% | 1.05 | 0.95 | 100.0% | — | — | — | — | -7.5% | — |
| shock_2025_26 | ma50 | 8.4% | 56.5% | 2.65 | 1.72 | 48.3% | — | — | — | — | 0.0% | — |
| shock_2025_26 | **driftguard** | 14.5% | 15.7% | 0.66 | 0.54 | 72.6% | — | — | — | — | -4.1% | 38.5% |
| shock_aug2024 | none | 9.8% | 24.1% | 2.49 | 2.52 | 100.0% | — | — | — | — | -7.1% | — |
| shock_aug2024 | trailing15 | 9.8% | 24.1% | 2.49 | 2.52 | 100.0% | — | — | — | — | -7.1% | — |
| shock_aug2024 | ma50 | 7.1% | 31.6% | 4.02 | 3.29 | 67.4% | — | — | — | — | -1.8% | — |
| shock_aug2024 | **driftguard** | 8.4% | 13.9% | 1.81 | 1.68 | 74.2% | — | — | — | — | -7.1% | 0.0% |

## trend

| scenario | system | maxDD | net ret | Sharpe | Sortino | avg alloc | detect delay | false alarms | missed recov. | days to 100% | shock window | cut hit rate |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| healthy | none | 66.3% | -16.9% | -0.01 | -0.02 | 100.0% | — | 0.00 | — | — | — | — |
| healthy | trailing15 | 52.4% | -1.9% | 0.08 | 0.10 | 61.5% | — | 9.20 | — | — | — | — |
| healthy | ma50 | 46.1% | 10.8% | 0.26 | 0.29 | 48.3% | — | 24.00 | — | — | — | — |
| healthy | **driftguard** | 46.7% | -13.1% | -0.37 | -0.27 | 45.9% | — | 2.00 | — | — | — | 51.3% |
| temp_drawdown | none | 71.0% | -28.5% | -0.14 | -0.21 | 100.0% | — | 0.00 | 0.0% | 0.00 | — | — |
| temp_drawdown | trailing15 | 55.3% | -12.2% | -0.06 | -0.06 | 59.9% | 13.40 | 2.20 | 3.4% | 16.80 | — | — |
| temp_drawdown | ma50 | 52.4% | -4.7% | 0.07 | 0.10 | 48.3% | 50.00 | 6.00 | 10.1% | 0.00 | — | — |
| temp_drawdown | **driftguard** | 45.2% | -17.3% | -0.50 | -0.33 | 39.7% | 0.00 | 1.00 | 19.9% | 260.75 | — | 48.0% |
| decay | none | 71.4% | -57.3% | -0.59 | -0.87 | 100.0% | — | 0.00 | — | — | — | — |
| decay | trailing15 | 61.0% | -47.7% | -0.55 | -0.59 | 55.9% | 36.80 | 5.20 | — | — | — | — |
| decay | ma50 | 50.8% | -19.5% | -0.14 | -0.12 | 48.3% | 0.00 | 14.00 | — | — | — | — |
| decay | **driftguard** | 47.1% | -31.0% | -0.69 | -0.55 | 38.2% | 32.80 | 1.20 | — | — | — | 60.0% |
| recovery | none | 71.0% | -29.9% | -0.16 | -0.24 | 100.0% | — | 0.00 | 0.0% | 0.00 | — | — |
| recovery | trailing15 | 53.2% | -5.0% | 0.01 | 0.04 | 60.7% | 14.00 | 0.00 | 0.7% | 10.60 | — | — |
| recovery | ma50 | 46.5% | 5.7% | 0.20 | 0.23 | 48.3% | 0.00 | 0.00 | 4.8% | 12.00 | — | — |
| recovery | **driftguard** | 46.5% | -18.1% | -0.44 | -0.33 | 41.7% | 29.40 | 0.00 | 15.3% | 224.50 | — | 49.3% |
| shock_2025_26 | none | 58.1% | -3.9% | 0.18 | 0.26 | 100.0% | — | — | — | — | 21.9% | — |
| shock_2025_26 | trailing15 | 55.3% | -34.1% | -0.38 | -0.44 | 70.6% | — | — | — | — | 0.0% | — |
| shock_2025_26 | ma50 | 34.5% | -24.8% | -0.46 | -0.42 | 48.3% | — | — | — | — | 0.0% | — |
| shock_2025_26 | **driftguard** | 36.8% | 3.7% | 0.24 | 0.29 | 73.4% | — | — | — | — | -1.5% | 100.0% |
| shock_aug2024 | none | 49.1% | -11.8% | -0.22 | -0.31 | 100.0% | — | — | — | — | -22.0% | — |
| shock_aug2024 | trailing15 | 27.4% | 13.8% | 0.81 | 1.17 | 67.4% | — | — | — | — | -1.0% | — |
| shock_aug2024 | ma50 | 17.6% | 25.4% | 1.34 | 1.89 | 67.4% | — | — | — | — | -4.8% | — |
| shock_aug2024 | **driftguard** | 32.8% | -24.3% | -1.70 | -1.45 | 36.8% | — | — | — | — | -18.0% | 50.0% |

## Calibration

- short_straddle, before 2025-01-01: baseline 1370 days, mean 0.213%/day, sd 1.06%; CUSUM h=14.79; risk thresholds WATCH/HIGH/CRIT = 0.235, 0.549, 0.752; regime edge p = CALM: 1.00, STRESS: 0.47, TRENDING: 1.00
- short_straddle, before 2024-07-01: baseline 1186 days, mean 0.227%/day, sd 1.08%; CUSUM h=15.45; risk thresholds WATCH/HIGH/CRIT = 0.219, 0.563, 0.756; regime edge p = CALM: 1.00, STRESS: 0.67, TRENDING: 1.00
- trend, before 2025-01-01: baseline 1371 days, mean 0.033%/day, sd 3.10%; CUSUM h=10.70; risk thresholds WATCH/HIGH/CRIT = 0.461, 0.595, 0.705; regime edge p = CALM: 0.36, STRESS: 0.82, TRENDING: 0.63
- trend, before 2024-07-01: baseline 1187 days, mean 0.043%/day, sd 3.16%; CUSUM h=10.55; risk thresholds WATCH/HIGH/CRIT = 0.410, 0.500, 0.606; regime edge p = CALM: 0.46, STRESS: 0.82, TRENDING: 0.54
