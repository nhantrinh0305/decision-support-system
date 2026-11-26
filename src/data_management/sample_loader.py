import json
from pathlib import Path

import pandas as pd

DEFAULT_SAMPLE_DATA_PATH: Path = (
    Path(__file__).resolve().parents[2]
    / "data"
    / "raw"
    / "sample_suppliers.local.json"
)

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


def load_sample_payload(
    data_path: Path = DEFAULT_SAMPLE_DATA_PATH,
) -> dict[str, list[dict[str, str | int | float]]]:
    if not data_path.exists():
        raise FileNotFoundError(f"Local sample dataset not found: {data_path}")
    return json.loads(data_path.read_text(encoding="utf-8"))


def list_products(data_path: Path = DEFAULT_SAMPLE_DATA_PATH) -> pd.DataFrame:
    payload = load_sample_payload(data_path)
    return pd.DataFrame(payload.get("products", []), columns=PRODUCT_COLUMNS)


def get_supplier_candidates(
    product_id: str,
    data_path: Path = DEFAULT_SAMPLE_DATA_PATH,
) -> pd.DataFrame:
    payload = load_sample_payload(data_path)
    matching_rows = [
        record
        for record in payload.get("candidates", [])
        if record["product_id"] == product_id
    ]
    if not matching_rows:
        raise ValueError(f"Unknown product_id: {product_id}")
    return pd.DataFrame(matching_rows, columns=CANDIDATE_COLUMNS).copy()
