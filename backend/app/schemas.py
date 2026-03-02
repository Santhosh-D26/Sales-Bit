"""
Pydantic schemas for request/response validation.
"""
from datetime import date, datetime
from typing import Optional, List
from pydantic import BaseModel, Field, validator


# ==========================================
# Product Schemas
# ==========================================
class ProductBase(BaseModel):
    sku: str = Field(..., max_length=50)
    name: str = Field(..., max_length=255)
    category: str = Field(..., max_length=100)
    subcategory: Optional[str] = Field(None, max_length=100)
    brand: Optional[str] = Field(None, max_length=100)
    unit_price: float = Field(..., ge=0)
    cost_price: Optional[float] = Field(None, ge=0)


class ProductCreate(ProductBase):
    pass


class ProductUpdate(BaseModel):
    name: Optional[str] = None
    category: Optional[str] = None
    subcategory: Optional[str] = None
    brand: Optional[str] = None
    unit_price: Optional[float] = None
    cost_price: Optional[float] = None
    is_active: Optional[bool] = None


class ProductResponse(ProductBase):
    id: int
    is_active: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# ==========================================
# Sale Schemas
# ==========================================
class SaleBase(BaseModel):
    product_id: int
    quantity: int = Field(..., gt=0)
    unit_price: float = Field(..., ge=0)
    discount: Optional[float] = Field(0.0, ge=0, le=100)
    sale_date: date
    channel: Optional[str] = "in-store"
    region: Optional[str] = None


class SaleCreate(SaleBase):
    @validator("sale_date")
    def validate_sale_date(cls, v):
        if v > date.today():
            raise ValueError("Sale date cannot be in the future")
        return v


class SaleResponse(SaleBase):
    id: int
    total_amount: float
    created_at: datetime

    class Config:
        from_attributes = True


class SalesSummary(BaseModel):
    total_sales: float
    total_quantity: int
    avg_order_value: float
    total_transactions: int
    period_start: date
    period_end: date


# ==========================================
# Calendar Event Schemas
# ==========================================
class EventBase(BaseModel):
    name: str = Field(..., max_length=255)
    event_type: str = Field(..., max_length=50)
    start_date: date
    end_date: date
    impact_factor: Optional[float] = 1.00
    description: Optional[str] = None
    is_recurring: Optional[bool] = False

    @validator("end_date")
    def end_after_start(cls, v, values):
        if "start_date" in values and v < values["start_date"]:
            raise ValueError("end_date must be after start_date")
        return v


class EventCreate(EventBase):
    pass


class EventResponse(EventBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True


# ==========================================
# Forecast Schemas
# ==========================================
class ForecastRequest(BaseModel):
    model_name: str = Field(..., pattern="^(arima|prophet|lstm)$")
    product_id: Optional[int] = None
    horizon_days: int = Field(default=30, ge=1, le=365)


class ForecastPoint(BaseModel):
    date: date
    predicted_value: float
    lower_bound: Optional[float] = None
    upper_bound: Optional[float] = None


class ForecastResponse(BaseModel):
    model_name: str
    product_id: Optional[int]
    forecast: List[ForecastPoint]
    metrics: Optional[dict] = None
    generated_at: datetime


# ==========================================
# Model Performance Schemas
# ==========================================
class ModelPerformanceResponse(BaseModel):
    id: int
    model_name: str
    version: str
    mae: Optional[float]
    rmse: Optional[float]
    mape: Optional[float]
    r_squared: Optional[float]
    training_rows: Optional[int]
    is_active: bool
    trained_at: datetime

    class Config:
        from_attributes = True


# ==========================================
# Report Schemas
# ==========================================
class DailyReportResponse(BaseModel):
    report_date: date
    total_revenue: float
    total_units_sold: int
    top_products: List[dict]
    category_breakdown: List[dict]
    forecast_comparison: Optional[List[dict]] = None
    inventory_alerts: Optional[List[dict]] = None


# ==========================================
# Inventory Schemas
# ==========================================
class InventoryChangeCreate(BaseModel):
    product_id: int
    change_type: str = Field(..., pattern="^(restock|sale|return|adjustment|damage)$")
    quantity_change: int
    notes: Optional[str] = None


class InventoryChangeResponse(BaseModel):
    id: int
    product_id: int
    change_type: str
    quantity_change: int
    current_stock: int
    notes: Optional[str]
    changed_at: datetime

    class Config:
        from_attributes = True


# ==========================================
# Auth Schemas
# ==========================================
class LoginRequest(BaseModel):
    username: str
    password: str
