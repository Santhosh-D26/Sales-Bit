"""
Sales CRUD API Router.
"""
from datetime import date, timedelta
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..models import Sale, Product
from ..schemas import SaleCreate, SaleResponse, SalesSummary
from ..auth import get_current_user, User
from ..logging_config import setup_logger

logger = setup_logger(__name__)
router = APIRouter(prefix="/sales", tags=["Sales"])


@router.post("/", response_model=SaleResponse, status_code=status.HTTP_201_CREATED)
async def create_sale(
    sale: SaleCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Create a new sale record."""
    # Verify product exists
    product = await db.get(Product, sale.product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    total_amount = sale.quantity * sale.unit_price * (1 - sale.discount / 100)
    db_sale = Sale(
        product_id=sale.product_id,
        quantity=sale.quantity,
        unit_price=sale.unit_price,
        total_amount=round(total_amount, 2),
        discount=sale.discount,
        sale_date=sale.sale_date,
        channel=sale.channel,
        region=sale.region,
    )
    db.add(db_sale)
    await db.flush()
    await db.refresh(db_sale)
    logger.info(f"Sale created: id={db_sale.id}, product={sale.product_id}, amount={total_amount:.2f}")
    return db_sale


@router.get("/", response_model=List[SaleResponse])
async def list_sales(
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None),
    product_id: Optional[int] = Query(None),
    channel: Optional[str] = Query(None),
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List sales with optional filters."""
    query = select(Sale)

    if start_date:
        query = query.where(Sale.sale_date >= start_date)
    if end_date:
        query = query.where(Sale.sale_date <= end_date)
    if product_id:
        query = query.where(Sale.product_id == product_id)
    if channel:
        query = query.where(Sale.channel == channel)

    query = query.order_by(Sale.sale_date.desc()).offset(offset).limit(limit)
    result = await db.execute(query)
    return result.scalars().all()


@router.get("/summary", response_model=SalesSummary)
async def sales_summary(
    start_date: date = Query(default=None),
    end_date: date = Query(default=None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get aggregated sales summary for a period."""
    if not start_date:
        start_date = date.today() - timedelta(days=30)
    if not end_date:
        end_date = date.today()

    query = select(
        func.coalesce(func.sum(Sale.total_amount), 0).label("total_sales"),
        func.coalesce(func.sum(Sale.quantity), 0).label("total_quantity"),
        func.coalesce(func.avg(Sale.total_amount), 0).label("avg_order_value"),
        func.count(Sale.id).label("total_transactions"),
    ).where(and_(Sale.sale_date >= start_date, Sale.sale_date <= end_date))

    result = await db.execute(query)
    row = result.one()

    return SalesSummary(
        total_sales=float(row.total_sales),
        total_quantity=int(row.total_quantity),
        avg_order_value=round(float(row.avg_order_value), 2),
        total_transactions=int(row.total_transactions),
        period_start=start_date,
        period_end=end_date,
    )


@router.get("/daily")
async def daily_sales(
    days: int = Query(30, ge=1, le=365),
    product_id: Optional[int] = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get daily sales aggregated time series."""
    start = date.today() - timedelta(days=days)
    query = (
        select(
            Sale.sale_date,
            func.sum(Sale.total_amount).label("revenue"),
            func.sum(Sale.quantity).label("units"),
            func.count(Sale.id).label("transactions"),
        )
        .where(Sale.sale_date >= start)
        .group_by(Sale.sale_date)
        .order_by(Sale.sale_date)
    )
    if product_id:
        query = query.where(Sale.product_id == product_id)

    result = await db.execute(query)
    return [
        {
            "date": str(row.sale_date),
            "revenue": float(row.revenue),
            "units": int(row.units),
            "transactions": int(row.transactions),
        }
        for row in result.all()
    ]


@router.get("/by-category")
async def sales_by_category(
    days: int = Query(30, ge=1, le=365),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get sales grouped by product category."""
    start = date.today() - timedelta(days=days)
    query = (
        select(
            Product.category,
            func.sum(Sale.total_amount).label("revenue"),
            func.sum(Sale.quantity).label("units"),
        )
        .join(Product, Sale.product_id == Product.id)
        .where(Sale.sale_date >= start)
        .group_by(Product.category)
        .order_by(func.sum(Sale.total_amount).desc())
    )
    result = await db.execute(query)
    return [
        {"category": row.category, "revenue": float(row.revenue), "units": int(row.units)}
        for row in result.all()
    ]


@router.get("/{sale_id}", response_model=SaleResponse)
async def get_sale(
    sale_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get a specific sale by ID."""
    sale = await db.get(Sale, sale_id)
    if not sale:
        raise HTTPException(status_code=404, detail="Sale not found")
    return sale


@router.delete("/{sale_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_sale(
    sale_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Delete a sale record."""
    sale = await db.get(Sale, sale_id)
    if not sale:
        raise HTTPException(status_code=404, detail="Sale not found")
    await db.delete(sale)
    logger.info(f"Sale deleted: id={sale_id}")
