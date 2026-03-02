"""
Model Performance API Router.
"""
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..models import ModelPerformance
from ..schemas import ModelPerformanceResponse
from ..auth import get_current_user, User
from ..logging_config import setup_logger

logger = setup_logger(__name__)
router = APIRouter(prefix="/models", tags=["Model Performance"])


@router.get("/", response_model=List[ModelPerformanceResponse])
async def list_model_performance(
    model_name: Optional[str] = Query(None),
    active_only: bool = Query(False),
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List model performance records."""
    query = select(ModelPerformance).order_by(desc(ModelPerformance.trained_at))

    if model_name:
        query = query.where(ModelPerformance.model_name == model_name)
    if active_only:
        query = query.where(ModelPerformance.is_active == True)

    query = query.limit(limit)
    result = await db.execute(query)
    return result.scalars().all()


@router.get("/comparison")
async def compare_models(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Compare the latest active version of each model."""
    query = (
        select(ModelPerformance)
        .where(ModelPerformance.is_active == True)
        .order_by(ModelPerformance.model_name)
    )
    result = await db.execute(query)
    models = result.scalars().all()

    return [
        {
            "model_name": m.model_name,
            "version": m.version,
            "mae": float(m.mae) if m.mae else None,
            "rmse": float(m.rmse) if m.rmse else None,
            "mape": float(m.mape) if m.mape else None,
            "r_squared": float(m.r_squared) if m.r_squared else None,
            "trained_at": str(m.trained_at),
        }
        for m in models
    ]


@router.get("/best")
async def best_model(
    metric: str = Query("mae", pattern="^(mae|rmse|mape)$"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get the best performing model by a specific metric."""
    metric_col = getattr(ModelPerformance, metric)
    query = (
        select(ModelPerformance)
        .where(ModelPerformance.is_active == True, metric_col.isnot(None))
        .order_by(metric_col.asc())
        .limit(1)
    )
    result = await db.execute(query)
    best = result.scalar_one_or_none()

    if not best:
        raise HTTPException(status_code=404, detail="No active models found")

    return {
        "model_name": best.model_name,
        "version": best.version,
        metric: float(getattr(best, metric)),
        "trained_at": str(best.trained_at),
    }


@router.get("/{model_id}", response_model=ModelPerformanceResponse)
async def get_model_performance(
    model_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get specific model performance record."""
    record = await db.get(ModelPerformance, model_id)
    if not record:
        raise HTTPException(status_code=404, detail="Model performance record not found")
    return record
