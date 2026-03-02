"""
Continuous Learning - Monthly Retraining Pipeline.
- Rolling window validation
- Store model version
- Compare new vs old performance
- Save metrics to database
- Log retraining summary
"""
import os
import logging
from datetime import datetime, date
from typing import Dict, Optional

import pandas as pd
import numpy as np

from .models.arima import ARIMAForecaster
from .models.prophet_model import ProphetForecaster
from .models.lstm import LSTMForecaster

logger = logging.getLogger(__name__)


class RetrainingPipeline:
    """Manages monthly model retraining with performance tracking."""

    def __init__(self, model_storage: str = "/app/models/saved"):
        self.model_storage = model_storage
        self.results: Dict = {}
        os.makedirs(model_storage, exist_ok=True)

    def retrain_arima(self, df: pd.DataFrame, horizon: int = 30) -> Dict:
        """Retrain ARIMA model and evaluate."""
        logger.info("Retraining ARIMA model...")
        forecaster = ARIMAForecaster()
        result = forecaster.run_pipeline(df, horizon=horizon)
        return {
            "model_name": "arima",
            "version": datetime.now().strftime("v%Y%m%d"),
            "metrics": result["metrics"],
            "order": result.get("order"),
            "trained_at": datetime.utcnow().isoformat(),
        }

    def retrain_prophet(self, df: pd.DataFrame, horizon: int = 30,
                        holidays: list = None) -> Dict:
        """Retrain Prophet model and evaluate."""
        logger.info("Retraining Prophet model...")
        forecaster = ProphetForecaster()
        result = forecaster.run_pipeline(df, horizon=horizon, holidays=holidays)
        return {
            "model_name": "prophet",
            "version": datetime.now().strftime("v%Y%m%d"),
            "metrics": result["metrics"],
            "trained_at": datetime.utcnow().isoformat(),
        }

    def retrain_lstm(self, df: pd.DataFrame, horizon: int = 30) -> Dict:
        """Retrain LSTM model and evaluate."""
        logger.info("Retraining LSTM model...")
        forecaster = LSTMForecaster(lookback=60, forecast_horizon=horizon)
        result = forecaster.run_pipeline(df, horizon=horizon)
        forecaster.save_model(f"lstm_{datetime.now().strftime('%Y%m%d')}.h5")
        return {
            "model_name": "lstm",
            "version": datetime.now().strftime("v%Y%m%d"),
            "metrics": result["metrics"],
            "trained_at": datetime.utcnow().isoformat(),
        }

    def compare_performance(self, old_metrics: Dict, new_metrics: Dict) -> Dict:
        """Compare new model performance against the previous version."""
        comparison = {}
        for key in ["mae", "rmse", "mape"]:
            old_val = old_metrics.get(key, 0)
            new_val = new_metrics.get(key, 0)
            if old_val > 0:
                improvement_pct = ((old_val - new_val) / old_val) * 100
            else:
                improvement_pct = 0
            comparison[key] = {
                "old": old_val,
                "new": new_val,
                "improvement_pct": round(improvement_pct, 2),
                "improved": new_val < old_val,
            }
        return comparison

    def run_full_retrain(self, df: pd.DataFrame, horizon: int = 30,
                         previous_metrics: Optional[Dict] = None) -> Dict:
        """Run complete retraining for all models."""
        logger.info("=" * 60)
        logger.info("Starting monthly retraining pipeline")
        logger.info("=" * 60)

        results = {}

        # Retrain each model
        for name, retrain_fn in [
            ("arima", self.retrain_arima),
            ("prophet", self.retrain_prophet),
            ("lstm", self.retrain_lstm),
        ]:
            try:
                result = retrain_fn(df, horizon=horizon)
                results[name] = result
                logger.info(f"[{name.upper()}] Metrics: {result['metrics']}")
            except Exception as e:
                logger.error(f"[{name.upper()}] Retraining failed: {str(e)}")
                results[name] = {"error": str(e)}

        # Compare if previous metrics available
        if previous_metrics:
            for model_name, new_result in results.items():
                if "metrics" in new_result and model_name in previous_metrics:
                    comparison = self.compare_performance(
                        previous_metrics[model_name], new_result["metrics"]
                    )
                    results[model_name]["comparison"] = comparison
                    logger.info(f"[{model_name.upper()}] Performance comparison: {comparison}")

        # Summary
        logger.info("=" * 60)
        logger.info("Retraining pipeline complete")
        logger.info(f"Models retrained: {list(results.keys())}")
        logger.info("=" * 60)

        self.results = results
        return results
