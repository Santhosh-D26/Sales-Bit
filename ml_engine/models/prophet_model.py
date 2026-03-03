"""
Prophet Forecasting Module.
- Yearly and weekly seasonality
- Holiday dataframe integration
- Promotion regressor support
- 30-day forecast with confidence intervals
- MAPE calculation
"""
import logging
from typing import Dict, Optional, List

import numpy as np
import os
import pandas as pd
from prophet import Prophet

os.environ["CMDSTAN"] = "/root/.cmdstan/cmdstan-2.38.0"

logger = logging.getLogger(__name__)


class ProphetForecaster:
    """Facebook Prophet-based time series forecaster."""

    def __init__(self):
        self.model: Optional[Prophet] = None
        self.forecast_df: Optional[pd.DataFrame] = None

    def build_model(
        self,
        yearly_seasonality: bool = True,
        weekly_seasonality: bool = True,
        daily_seasonality: bool = False,
        holidays_df: Optional[pd.DataFrame] = None,
        add_promotion_regressor: bool = False,
    ) -> Prophet:
        """Initialize and configure the Prophet model."""
        self.model = Prophet(
            yearly_seasonality=yearly_seasonality,
            weekly_seasonality=weekly_seasonality,
            daily_seasonality=daily_seasonality,
            changepoint_prior_scale=0.05,
            seasonality_prior_scale=10.0,
            interval_width=0.95,
        )

        if holidays_df is not None and not holidays_df.empty:
            self.model = Prophet(
                yearly_seasonality=yearly_seasonality,
                weekly_seasonality=weekly_seasonality,
                daily_seasonality=daily_seasonality,
                holidays=holidays_df,
                changepoint_prior_scale=0.05,
                seasonality_prior_scale=10.0,
                interval_width=0.95,
            )

        if add_promotion_regressor:
            self.model.add_regressor("promotion")

        logger.info("Prophet model configured")
        return self.model

    def fit(self, df: pd.DataFrame):
        """Fit the Prophet model. DataFrame must have 'ds' and 'y' columns."""
        if self.model is None:
            self.build_model()

        self.model.fit(df)
        logger.info(f"Prophet fitted on {len(df)} data points")
        return self.model

    def forecast(self, periods: int = 30, include_history: bool = False,
                 future_promotions: Optional[pd.DataFrame] = None) -> pd.DataFrame:
        """Generate forecast for the specified number of periods."""
        if self.model is None:
            raise ValueError("Model not fitted. Call fit() first.")

        future = self.model.make_future_dataframe(periods=periods)

        if future_promotions is not None and "promotion" in future.columns:
            future = future.merge(future_promotions, on="ds", how="left")
            future["promotion"] = future["promotion"].fillna(0)

        self.forecast_df = self.model.predict(future)

        result = self.forecast_df[["ds", "yhat", "yhat_lower", "yhat_upper"]].copy()
        result.columns = ["date", "predicted_value", "lower_bound", "upper_bound"]

        if not include_history:
            result = result.tail(periods)

        return result.reset_index(drop=True)

    @staticmethod
    def calculate_mape(actual: pd.Series, predicted: pd.Series) -> float:
        """Calculate Mean Absolute Percentage Error."""
        actual_clean = actual[actual != 0]
        predicted_aligned = predicted[:len(actual_clean)]
        mape = np.mean(np.abs((actual_clean.values - predicted_aligned.values) / actual_clean.values)) * 100
        return round(mape, 4)

    @staticmethod
    def prepare_holidays(events: List[Dict]) -> pd.DataFrame:
        """Convert calendar events to Prophet holidays format."""
        if not events:
            return pd.DataFrame()

        holidays = []
        for event in events:
            start = pd.Timestamp(event["start_date"])
            end = pd.Timestamp(event["end_date"])
            days = (end - start).days + 1
            for i in range(days):
                holidays.append({
                    "holiday": event["name"],
                    "ds": start + pd.Timedelta(days=i),
                    "lower_window": 0,
                    "upper_window": 1,
                })

        return pd.DataFrame(holidays)

    def run_pipeline(self, df: pd.DataFrame, date_col: str = "date",
                     value_col: str = "value", horizon: int = 30,
                     holidays: Optional[List[Dict]] = None) -> Dict:
        """Complete Prophet pipeline: configure, fit, forecast, evaluate."""
        # Prepare data
        prophet_df = df.rename(columns={date_col: "ds", value_col: "y"})
        prophet_df["ds"] = pd.to_datetime(prophet_df["ds"])

        # Split train/test
        train_size = len(prophet_df) - horizon
        train = prophet_df[:train_size]
        test = prophet_df[train_size:]

        # Build model with holidays
        holidays_df = self.prepare_holidays(holidays) if holidays else None
        self.build_model(holidays_df=holidays_df)

        # Fit and forecast
        self.fit(train)
        forecast_df = self.forecast(periods=horizon)

        # Evaluate
        mape = self.calculate_mape(test["y"].reset_index(drop=True),
                                   forecast_df["predicted_value"].reset_index(drop=True))

        metrics = {"mape": mape}
        logger.info(f"Prophet metrics: MAPE={mape}%")

        return {
            "forecast": forecast_df,
            "metrics": metrics,
        }
