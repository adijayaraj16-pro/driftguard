# DriftGuard: train the Regime Matcher (Windows)

The script downloads BTC daily data (Delta Exchange first, Binance for long history, Deribit DVOL for implied volatility), trains a 3-state HMM on data before 2025, tests it on 2025-2026, and saves the model.

## 1. One-time setup (Anaconda Prompt or PowerShell)

```
mkdir %USERPROFILE%\Desktop\driftguard
cd %USERPROFILE%\Desktop\driftguard
```
Put `train_regime.py` in that folder, then:
```
pip install pandas numpy scipy scikit-learn hmmlearn matplotlib joblib requests
```

## 2. Train

```
python train_regime.py
```
It takes 1-3 minutes. After the first run the data is cached in `data\`, so you can re-run without internet:
```
python train_regime.py --offline
```
Other options: `--split 2024-07-01` (change the train/test date), `--no-dvol` (price features only).

## 3. Check the results (in `out\`)

- `report.txt`: read the "Sanity check" lines. COVID (2020-03-12) and FTX (2022-11-09) should say STRESS, and quiet summer 2023 should say CALM. If they don't, try `--no-dvol` or a different `--split`, and send me the report.
- `regimes.png`: the BTC price coloured green/blue/red. Red should sit on the crashes.
- `regime_model.joblib`: the trained model the app will load.

## What it does, in short

- Features per day: 7-day return (trend), 7-day realised vol, vol ratio 7d/30d (is vol expanding?), daily high-low range, and if available DVOL and the implied-minus-realised vol gap.
- The scaler and HMM are fitted on the training period only. Test-period labels are computed day by day using only past data ("forward filter"), which is the same as how it would run live. No look-ahead.
- States are named by volatility: lowest = CALM, middle = TRENDING, highest = STRESS.
