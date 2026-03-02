"""
LSTM Forecasting Module.
- MinMax data normalization
- Sliding window dataset creation
- 2 LSTM layers with Dropout
- Early stopping
- Model saving/loading (.h5)
- MAE, RMSE, MAPE evaluation
"""
import os
import logging
from typing import Dict, Tuple, Optional

import numpy as np
import pandas as pd
from sklearn.preprocessing import MinMaxScaler
from sklearn.metrics import mean_absolute_error, mean_squared_error

logger = logging.getLogger(__name__)

# Suppress TensorFlow warnings
os.environ["TF_CPP_MIN_LOG_LEVEL"] = "2"

import tensorflow as tf
from tensorflow.keras.models import Sequential, load_model
from tensorflow.keras.layers import LSTM, Dense, Dropout
from tensorflow.keras.callbacks import EarlyStopping, ModelCheckpoint


class LSTMForecaster:
    """LSTM Neural Network-based time series forecaster."""

    def __init__(self, lookback: int = 60, forecast_horizon: int = 30):
        self.lookback = lookback
        self.forecast_horizon = forecast_horizon
        self.model: Optional[Sequential] = None
        self.scaler = MinMaxScaler(feature_range=(0, 1))
        self.model_path = os.getenv("MODEL_STORAGE_PATH", "/app/models/saved")

    def create_sliding_window(self, data: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """Create sliding window sequences for LSTM training."""
        X, y = [], []
        for i in range(self.lookback, len(data)):
            X.append(data[i - self.lookback : i, 0])
            y.append(data[i, 0])
        return np.array(X), np.array(y)

    def build_model(self, input_shape: Tuple[int, int]) -> Sequential:
        """Build a 2-layer LSTM model with Dropout."""
        self.model = Sequential([
            LSTM(128, return_sequences=True, input_shape=input_shape),
            Dropout(0.2),
            LSTM(64, return_sequences=False),
            Dropout(0.2),
            Dense(32, activation="relu"),
            Dense(1),
        ])
        self.model.compile(optimizer="adam", loss="mean_squared_error", metrics=["mae"])
        logger.info(f"LSTM model built: input_shape={input_shape}")
        return self.model

    def fit(self, series: pd.Series, epochs: int = 100, batch_size: int = 32,
            validation_split: float = 0.1) -> dict:
        """Train the LSTM model with early stopping."""
        # Normalize
        values = series.values.reshape(-1, 1)
        scaled_data = self.scaler.fit_transform(values)

        # Create sequences
        X, y = self.create_sliding_window(scaled_data)
        X = X.reshape(X.shape[0], X.shape[1], 1)

        # Build model
        self.build_model(input_shape=(X.shape[1], 1))

        # Callbacks
        os.makedirs(self.model_path, exist_ok=True)
        save_path = os.path.join(self.model_path, "lstm_best.h5")

        callbacks = [
            EarlyStopping(
                monitor="val_loss",
                patience=10,
                restore_best_weights=True,
                verbose=1,
            ),
            ModelCheckpoint(
                filepath=save_path,
                monitor="val_loss",
                save_best_only=True,
                verbose=0,
            ),
        ]

        # Train
        history = self.model.fit(
            X, y,
            epochs=epochs,
            batch_size=batch_size,
            validation_split=validation_split,
            callbacks=callbacks,
            verbose=1,
        )

        logger.info(f"LSTM training complete. Final loss: {history.history['loss'][-1]:.6f}")
        return history.history

    def forecast(self, series: pd.Series, steps: int = 30) -> pd.DataFrame:
        """Generate forecast using the trained LSTM model."""
        if self.model is None:
            raise ValueError("Model not trained. Call fit() first.")

        values = series.values.reshape(-1, 1)
        scaled = self.scaler.transform(values)

        # Use last lookback values as input
        input_seq = scaled[-self.lookback:].reshape(1, self.lookback, 1)

        predictions = []
        current_input = input_seq.copy()

        for _ in range(steps):
            pred = self.model.predict(current_input, verbose=0)[0, 0]
            predictions.append(pred)
            # Slide window
            new_input = np.append(current_input[0, 1:, :], [[[pred]]], axis=0)
            current_input = new_input.reshape(1, self.lookback, 1)

        # Inverse transform
        predictions = self.scaler.inverse_transform(np.array(predictions).reshape(-1, 1)).flatten()

        forecast_df = pd.DataFrame({
            "date": pd.date_range(start=pd.Timestamp.today().normalize(), periods=steps, freq="D"),
            "predicted_value": predictions,
        })

        return forecast_df

    def save_model(self, filename: str = "lstm_model.h5"):
        """Save model to disk."""
        if self.model is None:
            raise ValueError("No model to save.")
        path = os.path.join(self.model_path, filename)
        os.makedirs(self.model_path, exist_ok=True)
        self.model.save(path)
        logger.info(f"LSTM model saved to {path}")

    def load_saved_model(self, filename: str = "lstm_model.h5"):
        """Load model from disk."""
        path = os.path.join(self.model_path, filename)
        self.model = load_model(path)
        logger.info(f"LSTM model loaded from {path}")

    @staticmethod
    def evaluate(actual: np.ndarray, predicted: np.ndarray) -> Dict:
        """Calculate evaluation metrics."""
        mae = mean_absolute_error(actual, predicted)
        rmse = np.sqrt(mean_squared_error(actual, predicted))
        # MAPE (avoid division by zero)
        non_zero = actual != 0
        mape = np.mean(np.abs((actual[non_zero] - predicted[non_zero]) / actual[non_zero])) * 100

        return {
            "mae": round(float(mae), 4),
            "rmse": round(float(rmse), 4),
            "mape": round(float(mape), 4),
        }

    def run_pipeline(self, df: pd.DataFrame, date_col: str = "date",
                     value_col: str = "value", horizon: int = 30) -> Dict:
        """Complete LSTM pipeline: prepare, train, forecast, evaluate."""
        series = df.set_index(date_col)[value_col].asfreq("D").fillna(method="ffill")

        # Split
        train_size = len(series) - horizon
        train, test = series[:train_size], series[train_size:]

        # Fit
        self.fit(train)

        # Forecast
        forecast_df = self.forecast(train, steps=horizon)

        # Evaluate
        metrics = self.evaluate(test.values, forecast_df["predicted_value"].values[:len(test)])

        logger.info(f"LSTM metrics: MAE={metrics['mae']}, RMSE={metrics['rmse']}, MAPE={metrics['mape']}")

        return {
            "forecast": forecast_df,
            "metrics": metrics,
        }
