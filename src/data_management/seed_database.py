import argparse
from contextlib import closing
from pathlib import Path

import pandas as pd

from src.data_management.database import (
    DEFAULT_DB_PATH,
    DEFAULT_RAW_DATA_DIR,
    DEFAULT_SCHEMA_PATH,
    get_connection,
    initialize_database,
)
from src.data_management.validator import validate_dataset

RAW_TABLE_FILES: dict[str, str] = {
    "products": "products.csv",
    "suppliers": "suppliers.csv",
    "supplier_products": "supplier_products.csv",
    "delivery_history": "delivery_history.csv",
}


def load_raw_csv_tables(
    raw_data_dir: Path = DEFAULT_RAW_DATA_DIR,
) -> dict[str, pd.DataFrame]:
    loaded_tables: dict[str, pd.DataFrame] = {}
    for table_name, filename in RAW_TABLE_FILES.items():
        file_path = raw_data_dir / filename
        if not file_path.exists():
            raise FileNotFoundError(f"Raw CSV file not found: {file_path}")
        loaded_tables[table_name] = pd.read_csv(file_path)
    return loaded_tables


def seed_database(
    db_path: Path = DEFAULT_DB_PATH,
    raw_data_dir: Path = DEFAULT_RAW_DATA_DIR,
    schema_path: Path = DEFAULT_SCHEMA_PATH,
    reset: bool = True,
) -> dict[str, int]:
    raw_tables = load_raw_csv_tables(raw_data_dir)
    validated = validate_dataset(
        products_frame=raw_tables["products"],
        suppliers_frame=raw_tables["suppliers"],
        supplier_products_frame=raw_tables["supplier_products"],
        delivery_history_frame=raw_tables["delivery_history"],
    )

    initialize_database(db_path=db_path, schema_path=schema_path, reset=reset)

    with closing(get_connection(db_path)) as connection:
        connection.executemany(
            "INSERT INTO products (product_id, name, category, unit) VALUES (?, ?, ?, ?)",
            list(validated["products"].itertuples(index=False, name=None)),
        )
        connection.executemany(
            "INSERT INTO suppliers (supplier_id, name, region, payment_terms_days, reliability_rating) VALUES (?, ?, ?, ?, ?)",
            list(validated["suppliers"].itertuples(index=False, name=None)),
        )
        connection.executemany(
            "INSERT INTO supplier_products (supplier_product_id, product_id, supplier_id, unit_price, shipping_cost, bulk_discount_pct, discount_min_qty, lead_time_days) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            list(validated["supplier_products"].itertuples(index=False, name=None)),
        )
        connection.executemany(
            "INSERT INTO delivery_history (history_id, supplier_id, total_orders, on_time_orders, defect_rate_pct) VALUES (?, ?, ?, ?, ?)",
            list(validated["delivery_history"].itertuples(index=False, name=None)),
        )
        connection.commit()

    return {
        "products": len(validated["products"]),
        "suppliers": len(validated["suppliers"]),
        "supplier_products": len(validated["supplier_products"]),
        "delivery_history": len(validated["delivery_history"]),
    }


def build_argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Initialize and seed the Supplier Selection DSS SQLite database."
    )
    parser.add_argument(
        "--db-path",
        type=Path,
        default=DEFAULT_DB_PATH,
        help="Target SQLite database file path.",
    )
    parser.add_argument(
        "--raw-dir",
        type=Path,
        default=DEFAULT_RAW_DATA_DIR,
        help="Directory containing products.csv, suppliers.csv, supplier_products.csv, and delivery_history.csv.",
    )
    parser.add_argument(
        "--schema-path",
        type=Path,
        default=DEFAULT_SCHEMA_PATH,
        help="Path to SQLite schema.sql definition.",
    )
    parser.add_argument(
        "--no-reset",
        action="store_true",
        help="Do not delete an existing database file before creating tables and seeding.",
    )
    return parser


def main() -> None:
    parser = build_argument_parser()
    arguments = parser.parse_args()
    counts = seed_database(
        db_path=arguments.db_path,
        raw_data_dir=arguments.raw_dir,
        schema_path=arguments.schema_path,
        reset=not arguments.no_reset,
    )
    print(f"Database initialized and seeded: {arguments.db_path}")
    for table_name, row_count in counts.items():
        print(f"  - {table_name}: {row_count} rows")


if __name__ == "__main__":
    main()
