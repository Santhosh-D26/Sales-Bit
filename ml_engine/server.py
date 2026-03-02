"""
ML Engine FastAPI Server.
Serves as a prediction microservice for the main backend.
"""
import os
import logging
from datetime import date, timedelta
from typing import Optional

import pandas as pd
import numpy as np
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from .models.arima import ARIMAForecaster
from .models.prophet_model import ProphetForecaster
from .models.lstm import LSTMForecaster

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="ML Engine - Sales Forecasting",
    version="1.0.0",
    description="Machine Learning microservice for time series forecasting",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class PredictionRequest(BaseModel):
    model_name: str = Field(..., pattern="^(arima|prophet|lstm)$")
    product_id: Optional[int] = None
    horizon_days: int = Field(default=30, ge=1, le=365)


class PredictionResponse(BaseModel):
    model_name: str
    forecast: list
    metrics: Optional[dict] = None


def generate_sample_data(days: int = 365) -> pd.DataFrame:
    """Generate synthetic sales data for demonstration."""
    np.random.seed(42)
    dates = pd.date_range(end=date.today(), periods=days, freq="D")
    # Base trend + seasonality + noise
    trend = np.linspace(100, 200, days)
    weekly_seasonal = 20 * np.sin(2 * np.pi * np.arange(days) / 7)
    yearly_seasonal = 50 * np.sin(2 * np.pi * np.arange(days) / 365)
    noise = np.random.normal(0, 15, days)
    values = trend + weekly_seasonal + yearly_seasonal + noise
    values = np.maximum(values, 10)  # No negative sales

    return pd.DataFrame({"date": dates, "value": values})


@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "ML Engine", "version": "1.0.0"}


@app.post("/predict", response_model=PredictionResponse)
async def predict(request: PredictionRequest):
    """Run a forecast using the specified ML model."""
    logger.info(f"Prediction request: model={request.model_name}, horizon={request.horizon_days}")

    try:
        # Generate sample data (in production, pull from database)
        df = generate_sample_data(days=730)

        if request.model_name == "arima":
            forecaster = ARIMAForecaster()
            result = forecaster.run_pipeline(df, horizon=request.horizon_days)
        elif request.model_name == "prophet":
            forecaster = ProphetForecaster()
            result = forecaster.run_pipeline(df, horizon=request.horizon_days)
        elif request.model_name == "lstm":
            forecaster = LSTMForecaster(lookback=60, forecast_horizon=request.horizon_days)
            result = forecaster.run_pipeline(df, horizon=request.horizon_days)
        else:
            raise HTTPException(status_code=400, detail=f"Unknown model: {request.model_name}")

        # Convert forecast DataFrame to list of dicts
        forecast_list = []
        for _, row in result["forecast"].iterrows():
            point = {
                "date": str(row["date"].date()) if hasattr(row["date"], "date") else str(row["date"]),
                "predicted_value": round(float(row["predicted_value"]), 2),
            }
            if "lower_bound" in row and pd.notna(row.get("lower_bound")):
                point["lower_bound"] = round(float(row["lower_bound"]), 2)
            if "upper_bound" in row and pd.notna(row.get("upper_bound")):
                point["upper_bound"] = round(float(row["upper_bound"]), 2)
            forecast_list.append(point)

        response = PredictionResponse(
            model_name=request.model_name,
            forecast=forecast_list,
            metrics=result.get("metrics"),
        )

        logger.info(f"Prediction complete: {len(forecast_list)} forecast points generated")
        return response

    except Exception as e:
        logger.error(f"Prediction failed: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Prediction failed: {str(e)}")


@app.get("/models")
async def list_available_models():
    """List available forecasting models."""
    return {
        "models": [
            {
                "name": "arima",
                "description": "Auto-ARIMA with stationarity check and grid search",
                "parameters": ["p", "d", "q (auto-tuned)"],
            },
            {
                "name": "prophet",
                "description": "Facebook Prophet with seasonality and holiday effects",
                "parameters": ["yearly_seasonality", "weekly_seasonality", "holidays"],
            },
            {
                "name": "lstm",
                "description": "LSTM Neural Network with 2 layers and dropout",
                "parameters": ["lookback=60", "2x LSTM layers", "dropout=0.2"],
            },
        ]
    }
