# Entity-Relationship Diagram & Data Dictionary

Relational schema for the **Supplier Selection DSS** (`IT094IU`) implemented in SQLite (`data/schema/schema.sql`).

## 1. Entity-Relationship Diagram

```mermaid
erDiagram
    products ||--o{ supplier_products : "quoted_in"
    suppliers ||--o{ supplier_products : "offers"
    suppliers ||--|| delivery_history : "has_history"

    products {
        TEXT product_id PK
        TEXT name
        TEXT category
        TEXT unit
    }

    suppliers {
        TEXT supplier_id PK
        TEXT name
        TEXT region
        INTEGER payment_terms_days
        REAL reliability_rating
    }

    supplier_products {
        TEXT supplier_product_id PK
        TEXT product_id FK
        TEXT supplier_id FK
        REAL unit_price
        REAL shipping_cost
        REAL bulk_discount_pct
        INTEGER discount_min_qty
        INTEGER lead_time_days
    }

    delivery_history {
        TEXT history_id PK
        TEXT supplier_id FK
        INTEGER total_orders
        INTEGER on_time_orders
        REAL defect_rate_pct
    }
```

## 2. Table & Column Dictionary

### `products`

| Column | SQLite Type | Constraints | Description | Real-World ISM Data Source |
| :--- | :--- | :--- | :--- | :--- |
| `product_id` | `TEXT` | `PRIMARY KEY`, non-empty trimmed text | Unique SKU/product identifier | Merchandising / Inventory catalog (ERP/POS) |
| `name` | `TEXT` | `NOT NULL`, non-empty trimmed text | Product display name | Merchandising / Inventory catalog |
| `category` | `TEXT` | `NOT NULL`, non-empty trimmed text | Retail merchandising category | Merchandising / Inventory catalog |
| `unit` | `TEXT` | `NOT NULL`, non-empty trimmed text | Ordering unit (e.g., `unit`, `box`, `pack`) | Inventory / Purchasing master |

### `suppliers`

| Column | SQLite Type | Constraints | Description | Real-World ISM Data Source |
| :--- | :--- | :--- | :--- | :--- |
| `supplier_id` | `TEXT` | `PRIMARY KEY`, non-empty trimmed text | Unique supplier identifier | Procurement vendor master |
| `name` | `TEXT` | `NOT NULL`, non-empty trimmed text | Legal or trading supplier name | Procurement onboarding |
| `region` | `TEXT` | `NOT NULL`, non-empty trimmed text | Dispatch hub or geographic region (qualitative context) | Vendor profile |
| `payment_terms_days` | `INTEGER` | `NOT NULL`, `>= 0` | Net payment window in days (qualitative context) | Procurement contract terms |
| `reliability_rating` | `REAL` | `NOT NULL`, `1.0 <= rating <= 5.0` | Periodic vendor evaluation rating (1–5 scale) | Periodic supplier review |

### `supplier_products`

Resolves the many-to-many relationship between `products` and `suppliers` with per-product RFQ quotation terms.

| Column | SQLite Type | Constraints | Description | Real-World ISM Data Source |
| :--- | :--- | :--- | :--- | :--- |
| `supplier_product_id` | `TEXT` | `PRIMARY KEY`, non-empty trimmed text | Unique product-supplier quotation ID | Supplier RFQ / quotation |
| `product_id` | `TEXT` | `NOT NULL`, `FOREIGN KEY -> products(product_id) ON DELETE CASCADE`, `UNIQUE(product_id, supplier_id)` | Quoted product identifier | RFQ line item |
| `supplier_id` | `TEXT` | `NOT NULL`, `FOREIGN KEY -> suppliers(supplier_id) ON DELETE CASCADE`, `UNIQUE(product_id, supplier_id)` | Quoting supplier identifier | RFQ vendor reference |
| `unit_price` | `REAL` | `NOT NULL`, `> 0` | Base price per unit before bulk discount | Supplier quotation |
| `shipping_cost` | `REAL` | `NOT NULL`, `>= 0` | Flat order shipping fee | Supplier quotation |
| `bulk_discount_pct` | `REAL` | `NOT NULL`, `0 <= pct < 100` | Percentage discount applied at or above threshold | Volume pricing agreement |
| `discount_min_qty` | `INTEGER` | `NOT NULL`, `> 0` | Minimum order quantity required for bulk discount | Volume pricing agreement |
| `lead_time_days` | `INTEGER` | `NOT NULL`, `> 0` | Expected delivery lead time in calendar days | Supplier SLA / quotation |

### `delivery_history`

| Column | SQLite Type | Constraints | Description | Real-World ISM Data Source |
| :--- | :--- | :--- | :--- | :--- |
| `history_id` | `TEXT` | `PRIMARY KEY`, non-empty trimmed text | Unique delivery performance summary ID | Warehouse / QC receiving TPS |
| `supplier_id` | `TEXT` | `NOT NULL`, `UNIQUE`, `FOREIGN KEY -> suppliers(supplier_id) ON DELETE CASCADE` | Associated supplier (one summary record per supplier) | Warehouse / QC receiving TPS |
| `total_orders` | `INTEGER` | `NOT NULL`, `> 0` | Total fulfilled historical orders | Warehouse receiving log |
| `on_time_orders` | `INTEGER` | `NOT NULL`, `0 <= on_time_orders <= total_orders` | Count of historical orders delivered on or before SLA | Warehouse receiving log |
| `defect_rate_pct` | `REAL` | `NOT NULL`, `0 <= defect_rate_pct <= 100` | Historical defective unit percentage | Quality control inspection log |

## 3. 4-Table `JOIN` Output Contract

`src/data_management/repository.py` exposes `list_products()` and `get_supplier_candidates(product_id)` to `src/model_management/` and `src/ui/`. `get_supplier_candidates(product_id)` executes a parameterized 4-table `INNER JOIN` across `supplier_products`, `products`, `suppliers`, and `delivery_history` filtered by `sp.product_id = ?`, returning a `pandas.DataFrame` with exact columns:

`supplier_product_id`, `product_id`, `product_name`, `category`, `unit`, `supplier_id`, `supplier_name`, `region`, `payment_terms_days`, `reliability_rating`, `unit_price`, `shipping_cost`, `bulk_discount_pct`, `discount_min_qty`, `lead_time_days`, `total_orders`, `on_time_orders`, `defect_rate_pct`.
