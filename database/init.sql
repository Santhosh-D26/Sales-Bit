-- ==========================================
-- Smart Sales Forecasting System
-- PostgreSQL Schema
-- ==========================================

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- ==========================================
-- 1. PRODUCTS TABLE
-- ==========================================
CREATE TABLE products (
    id              SERIAL PRIMARY KEY,
    sku             VARCHAR(50) UNIQUE NOT NULL,
    name            VARCHAR(255) NOT NULL,
    category        VARCHAR(100) NOT NULL,
    subcategory     VARCHAR(100),
    brand           VARCHAR(100),
    unit_price      NUMERIC(10, 2) NOT NULL CHECK (unit_price >= 0),
    cost_price      NUMERIC(10, 2) CHECK (cost_price >= 0),
    is_active       BOOLEAN DEFAULT TRUE,
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_products_category ON products(category);
CREATE INDEX idx_products_sku ON products(sku);
CREATE INDEX idx_products_brand ON products(brand);

-- ==========================================
-- 2. SALES TABLE
-- ==========================================
CREATE TABLE sales (
    id              SERIAL PRIMARY KEY,
    product_id      INTEGER NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    quantity        INTEGER NOT NULL CHECK (quantity > 0),
    unit_price      NUMERIC(10, 2) NOT NULL,
    total_amount    NUMERIC(12, 2) NOT NULL,
    discount        NUMERIC(5, 2) DEFAULT 0.00,
    sale_date       DATE NOT NULL,
    channel         VARCHAR(50) DEFAULT 'in-store',
    region          VARCHAR(100),
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_sales_product_id ON sales(product_id);
CREATE INDEX idx_sales_sale_date ON sales(sale_date);
CREATE INDEX idx_sales_channel ON sales(channel);
CREATE INDEX idx_sales_region ON sales(region);
CREATE INDEX idx_sales_date_product ON sales(sale_date, product_id);

-- ==========================================
-- 3. SEASONAL TAGS TABLE
-- ==========================================
CREATE TABLE seasonal_tags (
    id              SERIAL PRIMARY KEY,
    product_id      INTEGER NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    season          VARCHAR(50) NOT NULL,
    weight          NUMERIC(3, 2) DEFAULT 1.00 CHECK (weight >= 0 AND weight <= 1),
    year            INTEGER,
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_seasonal_tags_product ON seasonal_tags(product_id);
CREATE INDEX idx_seasonal_tags_season ON seasonal_tags(season);

-- ==========================================
-- 4. CALENDAR EVENTS TABLE
-- ==========================================
CREATE TABLE calendar_events (
    id              SERIAL PRIMARY KEY,
    name            VARCHAR(255) NOT NULL,
    event_type      VARCHAR(50) NOT NULL,
    start_date      DATE NOT NULL,
    end_date        DATE NOT NULL,
    impact_factor   NUMERIC(4, 2) DEFAULT 1.00,
    description     TEXT,
    is_recurring    BOOLEAN DEFAULT FALSE,
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_calendar_events_dates ON calendar_events(start_date, end_date);
CREATE INDEX idx_calendar_events_type ON calendar_events(event_type);

-- ==========================================
-- 5. INVENTORY CHANGES TABLE
-- ==========================================
CREATE TABLE inventory_changes (
    id              SERIAL PRIMARY KEY,
    product_id      INTEGER NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    change_type     VARCHAR(20) NOT NULL CHECK (change_type IN ('restock', 'sale', 'return', 'adjustment', 'damage')),
    quantity_change  INTEGER NOT NULL,
    current_stock   INTEGER NOT NULL DEFAULT 0,
    reference_id    INTEGER,
    notes           TEXT,
    changed_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_inventory_product ON inventory_changes(product_id);
CREATE INDEX idx_inventory_type ON inventory_changes(change_type);
CREATE INDEX idx_inventory_changed_at ON inventory_changes(changed_at);

-- ==========================================
-- 6. FORECASTS TABLE
-- ==========================================
CREATE TABLE forecasts (
    id              SERIAL PRIMARY KEY,
    product_id      INTEGER REFERENCES products(id) ON DELETE SET NULL,
    model_name      VARCHAR(50) NOT NULL,
    forecast_date   DATE NOT NULL,
    predicted_value NUMERIC(12, 2) NOT NULL,
    lower_bound     NUMERIC(12, 2),
    upper_bound     NUMERIC(12, 2),
    confidence      NUMERIC(5, 4),
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_forecasts_product ON forecasts(product_id);
CREATE INDEX idx_forecasts_model ON forecasts(model_name);
CREATE INDEX idx_forecasts_date ON forecasts(forecast_date);
CREATE INDEX idx_forecasts_model_date ON forecasts(model_name, forecast_date);

-- ==========================================
-- 7. MODEL PERFORMANCE TABLE
-- ==========================================
CREATE TABLE model_performance (
    id              SERIAL PRIMARY KEY,
    model_name      VARCHAR(50) NOT NULL,
    version         VARCHAR(20) NOT NULL,
    mae             NUMERIC(12, 4),
    rmse            NUMERIC(12, 4),
    mape            NUMERIC(8, 4),
    r_squared       NUMERIC(8, 6),
    training_rows   INTEGER,
    test_rows       INTEGER,
    train_start     DATE,
    train_end       DATE,
    test_start      DATE,
    test_end        DATE,
    parameters      JSONB,
    is_active       BOOLEAN DEFAULT FALSE,
    trained_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_model_perf_name ON model_performance(model_name);
CREATE INDEX idx_model_perf_active ON model_performance(is_active);
CREATE INDEX idx_model_perf_trained ON model_performance(trained_at);

-- ==========================================
-- SAMPLE DATA INSERTS
-- ==========================================

-- Products
INSERT INTO products (sku, name, category, subcategory, brand, unit_price, cost_price) VALUES
('CLT-TS-001', 'Classic Cotton T-Shirt', 'Tops', 'T-Shirts', 'UrbanWear', 29.99, 12.00),
('CLT-JN-001', 'Slim Fit Denim Jeans', 'Bottoms', 'Jeans', 'DenimCo', 59.99, 25.00),
('CLT-JK-001', 'Leather Bomber Jacket', 'Outerwear', 'Jackets', 'StyleCraft', 149.99, 65.00),
('CLT-DR-001', 'Floral Summer Dress', 'Dresses', 'Casual', 'BloomFashion', 44.99, 18.00),
('CLT-SH-001', 'Running Sneakers', 'Footwear', 'Sneakers', 'StepUp', 89.99, 38.00),
('CLT-AC-001', 'Wool Scarf', 'Accessories', 'Scarves', 'CozyKnits', 24.99, 8.00),
('CLT-TS-002', 'Graphic Print Hoodie', 'Tops', 'Hoodies', 'UrbanWear', 49.99, 20.00),
('CLT-BT-001', 'Chino Shorts', 'Bottoms', 'Shorts', 'CasualFit', 34.99, 14.00);

-- Calendar Events
INSERT INTO calendar_events (name, event_type, start_date, end_date, impact_factor, description, is_recurring) VALUES
('Christmas Sale', 'holiday', '2025-12-20', '2025-12-31', 2.50, 'End-of-year holiday shopping season', TRUE),
('Summer Clearance', 'promotion', '2025-06-15', '2025-07-15', 1.80, 'Mid-year summer clearance sale', TRUE),
('Black Friday', 'holiday', '2025-11-28', '2025-11-30', 3.00, 'Black Friday weekend deals', TRUE),
('Valentines Day', 'holiday', '2025-02-12', '2025-02-14', 1.40, 'Valentine gift shopping period', TRUE),
('Back to School', 'seasonal', '2025-08-15', '2025-09-15', 1.60, 'Back to school shopping', TRUE),
('Diwali Festival', 'holiday', '2025-10-20', '2025-10-25', 2.00, 'Diwali festival shopping season', TRUE);

-- Seasonal Tags
INSERT INTO seasonal_tags (product_id, season, weight, year) VALUES
(1, 'summer', 0.90, 2025),
(1, 'spring', 0.70, 2025),
(2, 'all-season', 0.80, 2025),
(3, 'winter', 0.95, 2025),
(3, 'fall', 0.60, 2025),
(4, 'summer', 0.95, 2025),
(4, 'spring', 0.80, 2025),
(5, 'all-season', 0.75, 2025),
(6, 'winter', 0.90, 2025),
(7, 'fall', 0.80, 2025),
(7, 'winter', 0.85, 2025);

-- Generate sample sales data (last 90 days)
INSERT INTO sales (product_id, quantity, unit_price, total_amount, discount, sale_date, channel, region)
SELECT
    (floor(random() * 8) + 1)::int,
    (floor(random() * 10) + 1)::int AS qty,
    p.unit_price,
    ((floor(random() * 10) + 1) * p.unit_price)::numeric(12,2),
    (floor(random() * 20))::numeric(5,2),
    CURRENT_DATE - (floor(random() * 90))::int,
    (ARRAY['in-store', 'online', 'wholesale'])[floor(random() * 3 + 1)],
    (ARRAY['North', 'South', 'East', 'West'])[floor(random() * 4 + 1)]
FROM generate_series(1, 500) AS s(i)
CROSS JOIN LATERAL (SELECT unit_price FROM products WHERE id = (floor(random() * 8) + 1)::int LIMIT 1) p;

-- Sample Inventory
INSERT INTO inventory_changes (product_id, change_type, quantity_change, current_stock, notes) VALUES
(1, 'restock', 200, 200, 'Initial stock'),
(2, 'restock', 150, 150, 'Initial stock'),
(3, 'restock', 50, 50, 'Initial stock'),
(4, 'restock', 120, 120, 'Initial stock'),
(5, 'restock', 80, 80, 'Initial stock'),
(6, 'restock', 300, 300, 'Initial stock'),
(7, 'restock', 100, 100, 'Initial stock'),
(8, 'restock', 160, 160, 'Initial stock');
