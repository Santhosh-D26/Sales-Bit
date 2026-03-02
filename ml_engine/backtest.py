"""
Backtesting Framework.
- Rolling forecast validation (train on past 2 years, test on next 30 days)
- Output MAE, RMSE, MAPE per window
- Generate summary statistics
"""
import logging
from typing import Dict, List

import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_squared_error

from .models.arima import ARIMAForecaster
from .models.prophet_model import ProphetForecaster

logger = logging.getLogger(__name__)


class BacktestEngine:
    """Rolling window backtesting framework for forecast validation."""

    def __init__(self, train_window_days: int = 730, test_window_days: int = 30,
                 step_days: int = 30):
        self.train_window = train_window_days
        self.test_window = test_window_days
        self.step = step_days

    @staticmethod
    def calculate_metrics(actual: np.ndarray, predicted: np.ndarray) -> Dict:
        """Calculate MAE, RMSE, MAPE for a single window."""
        mae = mean_absolute_error(actual, predicted)
        rmse = np.sqrt(mean_squared_error(actual, predicted))
        non_zero = actual != 0
        if non_zero.any():
            mape = np.mean(np.abs((actual[non_zero] - predicted[non_zero]) / actual[non_zero])) * 100
        else:
            mape = 0.0

        return {
            "mae": round(float(mae), 4),
            "rmse": round(float(rmse), 4),
            "mape": round(float(mape), 4),
        }

    def run_backtest(self, df: pd.DataFrame, model_name: str = "arima",
                     date_col: str = "date", value_col: str = "value") -> Dict:
        """Run rolling window backtesting."""
        df = df.copy()
        df[date_col] = pd.to_datetime(df[date_col])
        df = df.sort_values(date_col).reset_index(drop=True)
        df = df.set_index(date_col)

        series = df[value_col].asfreq("D").fillna(method="ffill")
        total_len = len(series)

        results: List[Dict] = []
        window_id = 0
        start_idx = 0

        logger.info(f"Starting backtest: model={model_name}, total_points={total_len}")
        logger.info(f"Train window={self.train_window}, Test window={self.test_window}, Step={self.step}")

        while start_idx + self.train_window + self.test_window <= total_len:
            train_end = start_idx + self.train_window
            test_end = train_end + self.test_window

            train_data = series.iloc[start_idx:train_end]
            test_data = series.iloc[train_end:test_end]

            try:
                if model_name == "arima":
                    forecaster = ARIMAForecaster()
                    forecaster.fit(train_data)
                    forecast_df = forecaster.forecast(steps=self.test_window)
                    predicted = forecast_df["predicted_value"].values
                elif model_name == "prophet":
                    forecaster = ProphetForecaster()
                    prophet_df = pd.DataFrame({
                        "ds": train_data.index,
                        "y": train_data.values,
                    })
                    forecaster.build_model()
                    forecaster.fit(prophet_df)
                    forecast_df = forecaster.forecast(periods=self.test_window)
                    predicted = forecast_df["predicted_value"].values
                else:
                    raise ValueError(f"Unsupported model for backtesting: {model_name}")

                actual = test_data.values[:len(predicted)]
                predicted = predicted[:len(actual)]

                metrics = self.calculate_metrics(actual, predicted)
                metrics["window_id"] = window_id
                metrics["train_start"] = str(train_data.index[0].date())
                metrics["train_end"] = str(train_data.index[-1].date())
                metrics["test_start"] = str(test_data.index[0].date())
                metrics["test_end"] = str(test_data.index[-1].date())
                results.append(metrics)

                logger.info(f"Window {window_id}: MAE={metrics['mae']}, RMSE={metrics['rmse']}, MAPE={metrics['mape']}")

            except Exception as e:
                logger.error(f"Window {window_id} failed: {str(e)}")
                results.append({
                    "window_id": window_id,
                    "error": str(e),
                })

            window_id += 1
            start_idx += self.step

        # Aggregate summary
        valid_results = [r for r in results if "error" not in r]
        summary = {}
        if valid_results:
            summary = {
                "avg_mae": round(np.mean([r["mae"] for r in valid_results]), 4),
                "avg_rmse": round(np.mean([r["rmse"] for r in valid_results]), 4),
                "avg_mape": round(np.mean([r["mape"] for r in valid_results]), 4),
                "std_mae": round(np.std([r["mae"] for r in valid_results]), 4),
                "total_windows": len(valid_results),
                "failed_windows": len(results) - len(valid_results),
            }

        logger.info(f"Backtest complete: {summary}")

        return {
            "model_name": model_name,
            "windows": results,
            "summary": summary,
        }
