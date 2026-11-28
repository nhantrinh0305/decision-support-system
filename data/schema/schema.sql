PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS products (
    product_id TEXT PRIMARY KEY CHECK (length(trim(product_id)) > 0),
    name TEXT NOT NULL CHECK (length(trim(name)) > 0),
    category TEXT NOT NULL CHECK (length(trim(category)) > 0),
    unit TEXT NOT NULL CHECK (length(trim(unit)) > 0)
);

CREATE TABLE IF NOT EXISTS suppliers (
    supplier_id TEXT PRIMARY KEY CHECK (length(trim(supplier_id)) > 0),
    name TEXT NOT NULL CHECK (length(trim(name)) > 0),
    region TEXT NOT NULL CHECK (length(trim(region)) > 0),
    payment_terms_days INTEGER NOT NULL CHECK (payment_terms_days >= 0),
    reliability_rating REAL NOT NULL CHECK (reliability_rating >= 1.0 AND reliability_rating <= 5.0)
);

CREATE TABLE IF NOT EXISTS supplier_products (
    supplier_product_id TEXT PRIMARY KEY CHECK (length(trim(supplier_product_id)) > 0),
    product_id TEXT NOT NULL,
    supplier_id TEXT NOT NULL,
    unit_price REAL NOT NULL CHECK (unit_price > 0),
    shipping_cost REAL NOT NULL CHECK (shipping_cost >= 0),
    bulk_discount_pct REAL NOT NULL CHECK (bulk_discount_pct >= 0 AND bulk_discount_pct < 100),
    discount_min_qty INTEGER NOT NULL CHECK (discount_min_qty > 0),
    lead_time_days INTEGER NOT NULL CHECK (lead_time_days > 0),
    UNIQUE (product_id, supplier_id),
    FOREIGN KEY (product_id) REFERENCES products (product_id) ON DELETE CASCADE,
    FOREIGN KEY (supplier_id) REFERENCES suppliers (supplier_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS delivery_history (
    history_id TEXT PRIMARY KEY CHECK (length(trim(history_id)) > 0),
    supplier_id TEXT NOT NULL UNIQUE,
    total_orders INTEGER NOT NULL CHECK (total_orders > 0),
    on_time_orders INTEGER NOT NULL CHECK (on_time_orders >= 0 AND on_time_orders <= total_orders),
    defect_rate_pct REAL NOT NULL CHECK (defect_rate_pct >= 0 AND defect_rate_pct <= 100),
    FOREIGN KEY (supplier_id) REFERENCES suppliers (supplier_id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_supplier_products_product_id ON supplier_products (product_id);
CREATE INDEX IF NOT EXISTS idx_supplier_products_supplier_id ON supplier_products (supplier_id);
