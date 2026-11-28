from contextlib import closing
from pathlib import Path

import pandas as pd

from src.data_management.database import DEFAULT_DB_PATH, get_connection

PRODUCT_COLUMNS: list[str] = ["product_id", "name", "category", "unit"]

CANDIDATE_COLUMNS: list[str] = [
    "supplier_product_id",
    "product_id",
    "product_name",
    "category",
    "unit",
    "supplier_id",
    "supplier_name",
    "region",
    "payment_terms_days",
    "reliability_rating",
    "unit_price",
    "shipping_cost",
    "bulk_discount_pct",
    "discount_min_qty",
    "lead_time_days",
    "total_orders",
    "on_time_orders",
    "defect_rate_pct",
]


def _ensure_database_exists(db_path: Path) -> None:
    if not db_path.exists():
        raise FileNotFoundError(
            f"SQLite database not found: {db_path}. Run 'python -m src.data_management.seed_database' first."
        )


def list_products(db_path: Path = DEFAULT_DB_PATH) -> pd.DataFrame:
    _ensure_database_exists(db_path)
    query = (
        "SELECT product_id, name, category, unit "
        "FROM products "
        "ORDER BY product_id"
    )
    with closing(get_connection(db_path)) as connection:
        rows = connection.execute(query).fetchall()
    return pd.DataFrame([dict(row) for row in rows], columns=PRODUCT_COLUMNS)


def get_supplier_candidates(
    product_id: str,
    db_path: Path = DEFAULT_DB_PATH,
) -> pd.DataFrame:
    _ensure_database_exists(db_path)
    query = (
        "SELECT "
        "sp.supplier_product_id, "
        "p.product_id, "
        "p.name AS product_name, "
        "p.category, "
        "p.unit, "
        "s.supplier_id, "
        "s.name AS supplier_name, "
        "s.region, "
        "s.payment_terms_days, "
        "s.reliability_rating, "
        "sp.unit_price, "
        "sp.shipping_cost, "
        "sp.bulk_discount_pct, "
        "sp.discount_min_qty, "
        "sp.lead_time_days, "
        "dh.total_orders, "
        "dh.on_time_orders, "
        "dh.defect_rate_pct "
        "FROM supplier_products AS sp "
        "INNER JOIN products AS p ON p.product_id = sp.product_id "
        "INNER JOIN suppliers AS s ON s.supplier_id = sp.supplier_id "
        "INNER JOIN delivery_history AS dh ON dh.supplier_id = s.supplier_id "
        "WHERE sp.product_id = ? "
        "ORDER BY s.supplier_id"
    )
    with closing(get_connection(db_path)) as connection:
        rows = connection.execute(query, (product_id,)).fetchall()
    if not rows:
        raise ValueError(f"Unknown product_id: {product_id}")
    return pd.DataFrame([dict(row) for row in rows], columns=CANDIDATE_COLUMNS).copy()
