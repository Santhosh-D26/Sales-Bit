"""
ARIMA Forecasting Module.
- Stationarity check via ADF test
- Auto parameter tuning (grid search on p, d, q)
- 30-day forecast with confidence intervals
- MAE, RMSE evaluation metrics
"""
import warnings
import itertools
import logging
from typing import Tuple, Dict, Optional

import numpy as np
import pandas as pd
from statsmodels.tsa.stattools import adfuller
from statsmodels.tsa.arima.model import ARIMA
from sklearn.metrics import mean_absolute_error, mean_squared_error

warnings.filterwarnings("ignore")
logger = logging.getLogger(__name__)


class ARIMAForecaster:
    """ARIMA-based time series forecaster."""

    def __init__(self):
        self.model = None
        self.best_order: Optional[Tuple[int, int, int]] = None
        self.fitted_model = None

    @staticmethod
    def check_stationarity(series: pd.Series) -> Dict:
        """Perform Augmented Dickey-Fuller stationarity test."""
        result = adfuller(series.dropna(), autolag="AIC")
        return {
            "test_statistic": round(result[0], 4),
            "p_value": round(result[1], 6),
            "lags_used": result[2],
            "observations": result[3],
            "critical_values": {k: round(v, 4) for k, v in result[4].items()},
            "is_stationary": result[1] < 0.05,
        }

    @staticmethod
    def make_stationary(series: pd.Series, max_diff: int = 2) -> Tuple[pd.Series, int]:
        """Difference the series until stationary (up to max_diff times)."""
        d = 0
        temp = series.copy()
        for i in range(max_diff):
            adf_result = adfuller(temp.dropna(), autolag="AIC")
            if adf_result[1] < 0.05:
                break
            temp = temp.diff().dropna()
            d += 1
        return temp, d

    def auto_tune(self, series: pd.Series, max_p: int = 3, max_q: int = 3) -> Tuple[int, int, int]:
        """Grid search for optimal (p, d, q) parameters based on AIC."""
        _, d = self.make_stationary(series)
        best_aic = float("inf")
        best_order = (0, d, 0)

        p_range = range(0, max_p + 1)
        q_range = range(0, max_q + 1)

        for p, q in itertools.product(p_range, q_range):
            try:
                model = ARIMA(series, order=(p, d, q))
                fitted = model.fit()
                if fitted.aic < best_aic:
                    best_aic = fitted.aic
                    best_order = (p, d, q)
            except Exception:
                continue

        self.best_order = best_order
        logger.info(f"ARIMA best order: {best_order}, AIC: {best_aic:.2f}")
        return best_order

    def fit(self, series: pd.Series, order: Optional[Tuple[int, int, int]] = None):
        """Fit the ARIMA model."""
        if order is None:
            order = self.auto_tune(series)
        self.model = ARIMA(series, order=order)
        self.fitted_model = self.model.fit()
        logger.info(f"ARIMA fitted with order={order}")
        return self.fitted_model

    def forecast(self, steps: int = 30) -> pd.DataFrame:
        """Generate forecast for the specified number of steps."""
        if self.fitted_model is None:
            raise ValueError("Model not fitted. Call fit() first.")

        forecast_result = self.fitted_model.get_forecast(steps=steps)
        mean_forecast = forecast_result.predicted_mean
        conf_int = forecast_result.conf_int(alpha=0.05)

        forecast_df = pd.DataFrame({
            "date": pd.date_range(start=pd.Timestamp.today().normalize(), periods=steps, freq="D"),
            "predicted_value": mean_forecast.values,
            "lower_bound": conf_int.iloc[:, 0].values,
            "upper_bound": conf_int.iloc[:, 1].values,
        })
        return forecast_df

    @staticmethod
    def evaluate(actual: pd.Series, predicted: pd.Series) -> Dict:
        """Calculate evaluation metrics."""
        actual_clean = actual.dropna()
        predicted_clean = predicted[:len(actual_clean)]

        mae = mean_absolute_error(actual_clean, predicted_clean)
        rmse = np.sqrt(mean_squared_error(actual_clean, predicted_clean))

        return {
            "mae": round(mae, 4),
            "rmse": round(rmse, 4),
        }

    def run_pipeline(self, df: pd.DataFrame, date_col: str = "date",
                     value_col: str = "value", horizon: int = 30) -> Dict:
        """Complete ARIMA pipeline: fit, forecast, evaluate."""
        series = df.set_index(date_col)[value_col].asfreq("D").fillna(method="ffill")

        # Stationarity check
        stationarity = self.check_stationarity(series)
        logger.info(f"Stationarity: {stationarity['is_stationary']}")

        # Split train/test
        train_size = len(series) - horizon
        train, test = series[:train_size], series[train_size:]

        # Fit and forecast
        self.fit(train)
        forecast_df = self.forecast(steps=horizon)

        # Evaluate
        metrics = self.evaluate(test, pd.Series(forecast_df["predicted_value"].values))

        logger.info(f"ARIMA metrics: MAE={metrics['mae']}, RMSE={metrics['rmse']}")

        return {
            "forecast": forecast_df,
            "metrics": metrics,
            "stationarity": stationarity,
            "order": self.best_order,
        }
