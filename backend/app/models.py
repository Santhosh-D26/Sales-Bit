"""
SQLAlchemy ORM Models.
"""
from datetime import date, datetime
from sqlalchemy import (
    Boolean, Column, Date, DateTime, ForeignKey, Integer,
    Numeric, String, Text, Index, CheckConstraint
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship

from .database import Base


class Product(Base):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True)
    sku = Column(String(50), unique=True, nullable=False)
    name = Column(String(255), nullable=False)
    category = Column(String(100), nullable=False, index=True)
    subcategory = Column(String(100))
    brand = Column(String(100), index=True)
    unit_price = Column(Numeric(10, 2), nullable=False)
    cost_price = Column(Numeric(10, 2))
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    sales = relationship("Sale", back_populates="product", cascade="all, delete-orphan")
    seasonal_tags = relationship("SeasonalTag", back_populates="product", cascade="all, delete-orphan")
    inventory_changes = relationship("InventoryChange", back_populates="product", cascade="all, delete-orphan")
    forecasts = relationship("Forecast", back_populates="product")


class Sale(Base):
    __tablename__ = "sales"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True)
    quantity = Column(Integer, nullable=False)
    unit_price = Column(Numeric(10, 2), nullable=False)
    total_amount = Column(Numeric(12, 2), nullable=False)
    discount = Column(Numeric(5, 2), default=0.00)
    sale_date = Column(Date, nullable=False, index=True)
    channel = Column(String(50), default="in-store")
    region = Column(String(100))
    created_at = Column(DateTime, default=datetime.utcnow)

    product = relationship("Product", back_populates="sales")

    __table_args__ = (
        Index("idx_sales_date_product", "sale_date", "product_id"),
    )


class SeasonalTag(Base):
    __tablename__ = "seasonal_tags"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True)
    season = Column(String(50), nullable=False, index=True)
    weight = Column(Numeric(3, 2), default=1.00)
    year = Column(Integer)
    created_at = Column(DateTime, default=datetime.utcnow)

    product = relationship("Product", back_populates="seasonal_tags")


class CalendarEvent(Base):
    __tablename__ = "calendar_events"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    event_type = Column(String(50), nullable=False, index=True)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    impact_factor = Column(Numeric(4, 2), default=1.00)
    description = Column(Text)
    is_recurring = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    __table_args__ = (
        Index("idx_calendar_events_dates", "start_date", "end_date"),
    )


class InventoryChange(Base):
    __tablename__ = "inventory_changes"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True)
    change_type = Column(String(20), nullable=False)
    quantity_change = Column(Integer, nullable=False)
    current_stock = Column(Integer, nullable=False, default=0)
    reference_id = Column(Integer)
    notes = Column(Text)
    changed_at = Column(DateTime, default=datetime.utcnow)

    product = relationship("Product", back_populates="inventory_changes")


class Forecast(Base):
    __tablename__ = "forecasts"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id", ondelete="SET NULL"), index=True)
    model_name = Column(String(50), nullable=False, index=True)
    forecast_date = Column(Date, nullable=False, index=True)
    predicted_value = Column(Numeric(12, 2), nullable=False)
    lower_bound = Column(Numeric(12, 2))
    upper_bound = Column(Numeric(12, 2))
    confidence = Column(Numeric(5, 4))
    created_at = Column(DateTime, default=datetime.utcnow)

    product = relationship("Product", back_populates="forecasts")

    __table_args__ = (
        Index("idx_forecasts_model_date", "model_name", "forecast_date"),
    )


class ModelPerformance(Base):
    __tablename__ = "model_performance"

    id = Column(Integer, primary_key=True, index=True)
    model_name = Column(String(50), nullable=False, index=True)
    version = Column(String(20), nullable=False)
    mae = Column(Numeric(12, 4))
    rmse = Column(Numeric(12, 4))
    mape = Column(Numeric(8, 4))
    r_squared = Column(Numeric(8, 6))
    training_rows = Column(Integer)
    test_rows = Column(Integer)
    train_start = Column(Date)
    train_end = Column(Date)
    test_start = Column(Date)
    test_end = Column(Date)
    parameters = Column(JSONB)
    is_active = Column(Boolean, default=False)
    trained_at = Column(DateTime, default=datetime.utcnow)
