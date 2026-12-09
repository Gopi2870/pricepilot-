# Phase 16 – AI Price Prediction Engine (10-PR Plan)

## Objective
Build a modular, production-grade AI price prediction engine in `ai-engine/pricepilot_ai/forecasting/` and integrate it with backend retraining/prediction APIs and frontend forecast visualizations.

## Planned Pull Requests (#31 – #40)

| Order | Branch | Title | Key Deliverables | Acceptance Criteria |
|---|---|---|---|---|
| 1 (#31) | `feature/phase16-historical-data-prep` | Historical data preparation | `ai-engine/pricepilot_ai/forecasting/data_prep.py`, unit tests | Resamples irregular price points, handles missing days, clips outliers, splits train/val, reports quality diagnostics. |
| 2 (#32) | `feature/phase16-feature-engineering` | Time-series feature engineering | `ai-engine/pricepilot_ai/forecasting/features.py`, unit tests | Generates lag features, rolling stats, EMA, momentum, and cyclical calendar encodings. |
| 3 (#33) | `feature/phase16-baseline-forecasting` | Baseline forecasting models | `ai-engine/pricepilot_ai/forecasting/baselines.py`, unit tests | Naive, moving average, seasonal naive, and Holt-style exponential smoothing forecasters. |
| 4 (#34) | `feature/phase16-random-forest-forecasting` | Random Forest price forecaster | `ai-engine/pricepilot_ai/forecasting/rf_model.py`, unit tests | Configurable Random Forest multi-step forecaster with feature importances and tree-spread bounds. |
| 5 (#35) | `feature/phase16-xgboost-forecasting` | Gradient boosted / XGBoost forecaster | `ai-engine/pricepilot_ai/forecasting/xgb_model.py`, unit tests | XGBoost/HistGradientBoosting forecaster with feature importances and multi-horizon rollout. |
| 6 (#36) | `feature/phase16-timeseries-forecasting` | Seasonal decomposition & ensemble | `ai-engine/pricepilot_ai/forecasting/timeseries_model.py`, unit tests | Trend/seasonal decomposition + autoregressive ridge + weighted ensemble combiner. |
| 7 (#37) | `feature/phase16-model-evaluation` | Walk-forward evaluation & backtesting | `ai-engine/pricepilot_ai/forecasting/evaluation.py`, unit tests | Expanding-window backtesting with MAE, RMSE, MAPE, sMAPE, directional accuracy, and leaderboard. |
| 8 (#38) | `feature/phase16-prediction-confidence` | Prediction confidence & buy-timing advice | `ai-engine/pricepilot_ai/forecasting/confidence.py`, unit tests | Residual-calibrated intervals, ensemble agreement scoring, and humanized buy/wait recommendations. |
| 9 (#39) | `feature/phase16-retraining-pipeline` | Model versioning & retraining pipeline | `ai-engine/pricepilot_ai/forecasting/retraining.py`, `backend/app/services/forecast_retrainer.py`, tests | Automated retraining pipeline, champion/challenger selection, and DB persistence to `AIModelVersion` & `PricePrediction`. |
| 10 (#40) | `feature/phase16-prediction-api-ui` | Production prediction APIs & UI | `backend/app/api/v1/forecasting.py`, schemas, frontend forecast & model metrics UI, tests | End-to-end API endpoints, UI integration, full regression, Phase 16 verification. |
