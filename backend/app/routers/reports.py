"""
Reports API Router - Daily reports, PDF export, inventory alerts.
"""
from datetime import date, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import select, func, and_, desc
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..models import Sale, Product, Forecast, InventoryChange
from ..schemas import DailyReportResponse
from ..auth import get_current_user, User
from ..logging_config import setup_logger

logger = setup_logger(__name__)
router = APIRouter(prefix="/reports", tags=["Reports"])


@router.get("/daily", response_model=DailyReportResponse)
async def daily_report(
    report_date: Optional[date] = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Generate a daily sales report with forecast comparison and inventory alerts."""
    target_date = report_date or date.today()

    # Total revenue and units
    summary_query = select(
        func.coalesce(func.sum(Sale.total_amount), 0).label("revenue"),
        func.coalesce(func.sum(Sale.quantity), 0).label("units"),
    ).where(Sale.sale_date == target_date)
    summary = (await db.execute(summary_query)).one()

    # Top products
    top_query = (
        select(
            Product.name,
            Product.category,
            func.sum(Sale.total_amount).label("revenue"),
            func.sum(Sale.quantity).label("units"),
        )
        .join(Product, Sale.product_id == Product.id)
        .where(Sale.sale_date == target_date)
        .group_by(Product.name, Product.category)
        .order_by(desc(func.sum(Sale.total_amount)))
        .limit(5)
    )
    top_result = await db.execute(top_query)
    top_products = [
        {"name": r.name, "category": r.category, "revenue": float(r.revenue), "units": int(r.units)}
        for r in top_result.all()
    ]

    # Category breakdown
    cat_query = (
        select(
            Product.category,
            func.sum(Sale.total_amount).label("revenue"),
            func.sum(Sale.quantity).label("units"),
        )
        .join(Product, Sale.product_id == Product.id)
        .where(Sale.sale_date == target_date)
        .group_by(Product.category)
        .order_by(desc(func.sum(Sale.total_amount)))
    )
    cat_result = await db.execute(cat_query)
    categories = [
        {"category": r.category, "revenue": float(r.revenue), "units": int(r.units)}
        for r in cat_result.all()
    ]

    # Forecast comparison
    forecast_query = (
        select(Forecast.model_name, Forecast.predicted_value)
        .where(Forecast.forecast_date == target_date)
    )
    forecast_result = await db.execute(forecast_query)
    forecast_comparison = []
    for f in forecast_result.all():
        deviation = None
        if float(f.predicted_value) != 0:
            deviation = round(
                ((float(summary.revenue) - float(f.predicted_value)) / float(f.predicted_value)) * 100, 2
            )
        forecast_comparison.append({
            "model": f.model_name,
            "predicted": float(f.predicted_value),
            "actual": float(summary.revenue),
            "deviation_pct": deviation,
        })

    # Inventory alerts (low stock < 20 units)
    inv_query = (
        select(
            Product.name,
            Product.sku,
            InventoryChange.current_stock,
        )
        .join(Product, InventoryChange.product_id == Product.id)
        .where(InventoryChange.current_stock < 20)
        .distinct(Product.id)
        .order_by(Product.id, InventoryChange.changed_at.desc())
    )
    inv_result = await db.execute(inv_query)
    alerts = [
        {"product": r.name, "sku": r.sku, "current_stock": int(r.current_stock), "status": "LOW STOCK"}
        for r in inv_result.all()
    ]

    logger.info(f"Daily report generated for {target_date}: revenue={summary.revenue}")
    return DailyReportResponse(
        report_date=target_date,
        total_revenue=float(summary.revenue),
        total_units_sold=int(summary.units),
        top_products=top_products,
        category_breakdown=categories,
        forecast_comparison=forecast_comparison,
        inventory_alerts=alerts,
    )


@router.get("/pdf")
async def export_pdf_report(
    report_date: Optional[date] = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Export daily report as PDF."""
    from io import BytesIO

    try:
        from reportlab.lib.pagesizes import letter
        from reportlab.lib import colors
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
        from reportlab.lib.styles import getSampleStyleSheet
    except ImportError:
        raise HTTPException(status_code=500, detail="reportlab is not installed for PDF generation")

    target_date = report_date or date.today()

    # Reuse daily report logic
    summary_query = select(
        func.coalesce(func.sum(Sale.total_amount), 0).label("revenue"),
        func.coalesce(func.sum(Sale.quantity), 0).label("units"),
    ).where(Sale.sale_date == target_date)
    summary = (await db.execute(summary_query)).one()

    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter)
    styles = getSampleStyleSheet()
    elements = []

    # Title
    elements.append(Paragraph(f"Daily Sales Report - {target_date}", styles["Title"]))
    elements.append(Spacer(1, 20))

    # Summary
    elements.append(Paragraph("Summary", styles["Heading2"]))
    summary_data = [
        ["Metric", "Value"],
        ["Total Revenue", f"${float(summary.revenue):,.2f}"],
        ["Total Units Sold", str(int(summary.units))],
    ]
    table = Table(summary_data, colWidths=[200, 200])
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1a1a2e")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("GRID", (0, 0), (-1, -1), 1, colors.grey),
        ("FONTSIZE", (0, 0), (-1, -1), 10),
    ]))
    elements.append(table)
    elements.append(Spacer(1, 20))

    doc.build(elements)
    buffer.seek(0)

    logger.info(f"PDF report generated for {target_date}")
    return StreamingResponse(
        buffer,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=report_{target_date}.pdf"},
    )


@router.get("/monthly-heatmap")
async def monthly_heatmap(
    year: int = Query(default=2025),
    month: int = Query(default=None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get monthly sales heatmap data."""
    from calendar import monthrange

    if not month:
        month = date.today().month

    _, days_in_month = monthrange(year, month)
    start_date = date(year, month, 1)
    end_date = date(year, month, days_in_month)

    query = (
        select(
            Sale.sale_date,
            func.sum(Sale.total_amount).label("revenue"),
            func.sum(Sale.quantity).label("units"),
        )
        .where(and_(Sale.sale_date >= start_date, Sale.sale_date <= end_date))
        .group_by(Sale.sale_date)
        .order_by(Sale.sale_date)
    )
    result = await db.execute(query)
    return [
        {
            "date": str(r.sale_date),
            "day": r.sale_date.day,
            "weekday": r.sale_date.weekday(),
            "revenue": float(r.revenue),
            "units": int(r.units),
        }
        for r in result.all()
    ]
