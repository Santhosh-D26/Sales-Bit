"""
Forecast Trigger API Router.
"""
from datetime import datetime
from typing import Optional

import httpx
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..models import Forecast, Sale
from ..schemas import ForecastRequest, ForecastResponse, ForecastPoint
from ..auth import get_current_user, User
from ..config import get_settings
from ..logging_config import setup_logger

logger = setup_logger(__name__)
settings = get_settings()
router = APIRouter(prefix="/forecasts", tags=["Forecasts"])


@router.post("/trigger", response_model=ForecastResponse)
async def trigger_forecast(
    request: ForecastRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Trigger a forecast using the specified ML model."""
    logger.info(f"Forecast triggered: model={request.model_name}, horizon={request.horizon_days}")

    try:
        # Call ML Engine microservice
        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(
                f"{settings.ML_ENGINE_URL}/predict",
                json={
                    "model_name": request.model_name,
                    "product_id": request.product_id,
                    "horizon_days": request.horizon_days,
                },
            )
            response.raise_for_status()
            ml_result = response.json()

        # Store forecast results in database
        forecast_points = []
        for point in ml_result.get("forecast", []):
            db_forecast = Forecast(
                product_id=request.product_id,
                model_name=request.model_name,
                forecast_date=datetime.strptime(point["date"], "%Y-%m-%d").date(),
                predicted_value=point["predicted_value"],
                lower_bound=point.get("lower_bound"),
                upper_bound=point.get("upper_bound"),
                confidence=point.get("confidence"),
            )
            db.add(db_forecast)
            forecast_points.append(ForecastPoint(**point))

        await db.flush()
        logger.info(f"Stored {len(forecast_points)} forecast points for model={request.model_name}")

        return ForecastResponse(
            model_name=request.model_name,
            product_id=request.product_id,
            forecast=forecast_points,
            metrics=ml_result.get("metrics"),
            generated_at=datetime.utcnow(),
        )

    except httpx.ConnectError:
        logger.error("ML Engine is unreachable")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="ML Engine service is unavailable. Please ensure it is running.",
        )
    except httpx.HTTPStatusError as e:
        logger.error(f"ML Engine error: {e.response.status_code}")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"ML Engine returned error: {e.response.text}",
        )
    except Exception as e:
        logger.error(f"Forecast failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Forecast generation failed: {str(e)}")


@router.get("/latest")
async def get_latest_forecasts(
    model_name: Optional[str] = None,
    product_id: Optional[int] = None,
    limit: int = 30,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get the latest forecast data."""
    query = select(Forecast).order_by(Forecast.created_at.desc(), Forecast.forecast_date)

    if model_name:
        query = query.where(Forecast.model_name == model_name)
    if product_id:
        query = query.where(Forecast.product_id == product_id)

    query = query.limit(limit)
    result = await db.execute(query)
    forecasts = result.scalars().all()

    return [
        {
            "id": f.id,
            "model_name": f.model_name,
            "date": str(f.forecast_date),
            "predicted_value": float(f.predicted_value),
            "lower_bound": float(f.lower_bound) if f.lower_bound else None,
            "upper_bound": float(f.upper_bound) if f.upper_bound else None,
            "created_at": str(f.created_at),
        }
        for f in forecasts
    ]


@router.get("/compare")
async def compare_forecast_actual(
    model_name: str,
    days: int = 30,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Compare forecasted vs actual sales values."""
    from datetime import date, timedelta
    from sqlalchemy import func

    start = date.today() - timedelta(days=days)

    # Get forecasts
    forecast_query = (
        select(Forecast.forecast_date, Forecast.predicted_value)
        .where(Forecast.model_name == model_name, Forecast.forecast_date >= start)
        .order_by(Forecast.forecast_date)
    )
    forecast_result = await db.execute(forecast_query)
    forecasts = {str(r.forecast_date): float(r.predicted_value) for r in forecast_result.all()}

    # Get actuals
    actual_query = (
        select(Sale.sale_date, func.sum(Sale.total_amount).label("actual"))
        .where(Sale.sale_date >= start)
        .group_by(Sale.sale_date)
        .order_by(Sale.sale_date)
    )
    actual_result = await db.execute(actual_query)
    actuals = {str(r.sale_date): float(r.actual) for r in actual_result.all()}

    # Merge
    all_dates = sorted(set(list(forecasts.keys()) + list(actuals.keys())))
    comparison = []
    for d in all_dates:
        predicted = forecasts.get(d)
        actual = actuals.get(d)
        deviation = None
        if predicted and actual and predicted != 0:
            deviation = round(((actual - predicted) / predicted) * 100, 2)
        comparison.append({
            "date": d,
            "predicted": predicted,
            "actual": actual,
            "deviation_pct": deviation,
        })

    return comparison
