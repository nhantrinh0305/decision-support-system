import math

import pandas as pd


class DataValidationError(ValueError):
    pass


PRODUCT_REQUIRED_COLUMNS: list[str] = ["product_id", "name", "category", "unit"]

SUPPLIER_REQUIRED_COLUMNS: list[str] = [
    "supplier_id",
    "name",
    "region",
    "payment_terms_days",
    "reliability_rating",
]

SUPPLIER_PRODUCT_REQUIRED_COLUMNS: list[str] = [
    "supplier_product_id",
    "product_id",
    "supplier_id",
    "unit_price",
    "shipping_cost",
    "bulk_discount_pct",
    "discount_min_qty",
    "lead_time_days",
]

DELIVERY_HISTORY_REQUIRED_COLUMNS: list[str] = [
    "history_id",
    "supplier_id",
    "total_orders",
    "on_time_orders",
    "defect_rate_pct",
]


def _check_required_columns(
    frame: pd.DataFrame,
    required_columns: list[str],
    table_name: str,
) -> None:
    missing_columns = [column for column in required_columns if column not in frame.columns]
    if missing_columns:
        missing_list = ", ".join(missing_columns)
        raise DataValidationError(
            f"{table_name}: missing required columns: {missing_list}"
        )


def _clean_non_empty_text(
    series: pd.Series,
    column_name: str,
    table_name: str,
    errors: list[str],
) -> list[str]:
    cleaned_values: list[str] = []
    for row_index, value in enumerate(series.tolist(), start=1):
        if pd.isna(value):
            errors.append(f"{table_name} row {row_index}: {column_name} must not be empty")
            cleaned_values.append("")
            continue
        text_value = str(value).strip()
        if not text_value:
            errors.append(f"{table_name} row {row_index}: {column_name} must not be empty")
            cleaned_values.append("")
            continue
        cleaned_values.append(text_value)
    return cleaned_values


def _parse_integer_column(
    series: pd.Series,
    column_name: str,
    table_name: str,
    errors: list[str],
) -> list[int]:
    parsed_values: list[int] = []
    for row_index, value in enumerate(series.tolist(), start=1):
        if pd.isna(value) or isinstance(value, bool):
            errors.append(f"{table_name} row {row_index}: {column_name} must be an integer")
            parsed_values.append(0)
            continue
        if isinstance(value, int):
            parsed_values.append(value)
            continue
        try:
            numeric_value = float(value)
        except (TypeError, ValueError):
            errors.append(f"{table_name} row {row_index}: {column_name} must be an integer")
            parsed_values.append(0)
            continue
        if not math.isfinite(numeric_value) or not numeric_value.is_integer():
            errors.append(f"{table_name} row {row_index}: {column_name} must be an integer")
            parsed_values.append(0)
            continue
        parsed_values.append(int(numeric_value))
    return parsed_values


def _parse_float_column(
    series: pd.Series,
    column_name: str,
    table_name: str,
    errors: list[str],
) -> list[float]:
    parsed_values: list[float] = []
    for row_index, value in enumerate(series.tolist(), start=1):
        if pd.isna(value) or isinstance(value, bool):
            errors.append(f"{table_name} row {row_index}: {column_name} must be numeric")
            parsed_values.append(0.0)
            continue
        try:
            numeric_value = float(value)
        except (TypeError, ValueError):
            errors.append(f"{table_name} row {row_index}: {column_name} must be numeric")
            parsed_values.append(0.0)
            continue
        if not math.isfinite(numeric_value):
            errors.append(f"{table_name} row {row_index}: {column_name} must be finite")
            parsed_values.append(0.0)
            continue
        parsed_values.append(numeric_value)
    return parsed_values


def _check_unique_column(
    values: list[str],
    column_name: str,
    table_name: str,
    errors: list[str],
) -> None:
    seen: set[str] = set()
    duplicates: set[str] = set()
    for value in values:
        if not value:
            continue
        if value in seen:
            duplicates.add(value)
        else:
            seen.add(value)
    if duplicates:
        duplicate_list = ", ".join(sorted(duplicates))
        errors.append(f"{table_name}: duplicate {column_name} values: {duplicate_list}")


def validate_products(products_frame: pd.DataFrame) -> pd.DataFrame:
    _check_required_columns(products_frame, PRODUCT_REQUIRED_COLUMNS, "products")
    if products_frame.empty:
        raise DataValidationError("products: dataset must not be empty")

    validated = products_frame[PRODUCT_REQUIRED_COLUMNS].copy().reset_index(drop=True)
    errors: list[str] = []

    product_ids = _clean_non_empty_text(
        validated["product_id"],
        "product_id",
        "products",
        errors,
    )
    names = _clean_non_empty_text(
        validated["name"],
        "name",
        "products",
        errors,
    )
    categories = _clean_non_empty_text(
        validated["category"],
        "category",
        "products",
        errors,
    )
    units = _clean_non_empty_text(
        validated["unit"],
        "unit",
        "products",
        errors,
    )

    validated["product_id"] = pd.Series(product_ids, index=validated.index, dtype="object")
    validated["name"] = pd.Series(names, index=validated.index, dtype="object")
    validated["category"] = pd.Series(categories, index=validated.index, dtype="object")
    validated["unit"] = pd.Series(units, index=validated.index, dtype="object")

    _check_unique_column(product_ids, "product_id", "products", errors)

    if errors:
        raise DataValidationError("; ".join(errors))
    return validated


def validate_suppliers(suppliers_frame: pd.DataFrame) -> pd.DataFrame:
    _check_required_columns(suppliers_frame, SUPPLIER_REQUIRED_COLUMNS, "suppliers")
    if suppliers_frame.empty:
        raise DataValidationError("suppliers: dataset must not be empty")

    validated = suppliers_frame[SUPPLIER_REQUIRED_COLUMNS].copy().reset_index(drop=True)
    errors: list[str] = []

    supplier_ids = _clean_non_empty_text(
        validated["supplier_id"],
        "supplier_id",
        "suppliers",
        errors,
    )
    names = _clean_non_empty_text(
        validated["name"],
        "name",
        "suppliers",
        errors,
    )
    regions = _clean_non_empty_text(
        validated["region"],
        "region",
        "suppliers",
        errors,
    )
    payment_terms_days = _parse_integer_column(
        validated["payment_terms_days"],
        "payment_terms_days",
        "suppliers",
        errors,
    )
    reliability_ratings = _parse_float_column(
        validated["reliability_rating"],
        "reliability_rating",
        "suppliers",
        errors,
    )

    validated["supplier_id"] = pd.Series(supplier_ids, index=validated.index, dtype="object")
    validated["name"] = pd.Series(names, index=validated.index, dtype="object")
    validated["region"] = pd.Series(regions, index=validated.index, dtype="object")
    validated["payment_terms_days"] = pd.Series(payment_terms_days, index=validated.index, dtype="int64")
    validated["reliability_rating"] = pd.Series(reliability_ratings, index=validated.index, dtype="float64")

    _check_unique_column(supplier_ids, "supplier_id", "suppliers", errors)

    for row_index, (payment_days, rating) in enumerate(
        zip(payment_terms_days, reliability_ratings),
        start=1,
    ):
        if payment_days < 0:
            errors.append(
                f"suppliers row {row_index}: payment_terms_days must be >= 0"
            )
        if rating < 1.0 or rating > 5.0:
            errors.append(
                f"suppliers row {row_index}: reliability_rating must be between 1.0 and 5.0"
            )

    if errors:
        raise DataValidationError("; ".join(errors))
    return validated


def validate_supplier_products(
    supplier_products_frame: pd.DataFrame,
    valid_product_ids: set[str],
    valid_supplier_ids: set[str],
) -> pd.DataFrame:
    _check_required_columns(
        supplier_products_frame,
        SUPPLIER_PRODUCT_REQUIRED_COLUMNS,
        "supplier_products",
    )
    if supplier_products_frame.empty:
        raise DataValidationError("supplier_products: dataset must not be empty")

    validated = (
        supplier_products_frame[SUPPLIER_PRODUCT_REQUIRED_COLUMNS]
        .copy()
        .reset_index(drop=True)
    )
    errors: list[str] = []

    supplier_product_ids = _clean_non_empty_text(
        validated["supplier_product_id"],
        "supplier_product_id",
        "supplier_products",
        errors,
    )
    product_ids = _clean_non_empty_text(
        validated["product_id"],
        "product_id",
        "supplier_products",
        errors,
    )
    supplier_ids = _clean_non_empty_text(
        validated["supplier_id"],
        "supplier_id",
        "supplier_products",
        errors,
    )
    unit_prices = _parse_float_column(
        validated["unit_price"],
        "unit_price",
        "supplier_products",
        errors,
    )
    shipping_costs = _parse_float_column(
        validated["shipping_cost"],
        "shipping_cost",
        "supplier_products",
        errors,
    )
    bulk_discount_pcts = _parse_float_column(
        validated["bulk_discount_pct"],
        "bulk_discount_pct",
        "supplier_products",
        errors,
    )
    discount_min_qtys = _parse_integer_column(
        validated["discount_min_qty"],
        "discount_min_qty",
        "supplier_products",
        errors,
    )
    lead_time_days_list = _parse_integer_column(
        validated["lead_time_days"],
        "lead_time_days",
        "supplier_products",
        errors,
    )

    validated["supplier_product_id"] = pd.Series(supplier_product_ids, index=validated.index, dtype="object")
    validated["product_id"] = pd.Series(product_ids, index=validated.index, dtype="object")
    validated["supplier_id"] = pd.Series(supplier_ids, index=validated.index, dtype="object")
    validated["unit_price"] = pd.Series(unit_prices, index=validated.index, dtype="float64")
    validated["shipping_cost"] = pd.Series(shipping_costs, index=validated.index, dtype="float64")
    validated["bulk_discount_pct"] = pd.Series(bulk_discount_pcts, index=validated.index, dtype="float64")
    validated["discount_min_qty"] = pd.Series(discount_min_qtys, index=validated.index, dtype="int64")
    validated["lead_time_days"] = pd.Series(lead_time_days_list, index=validated.index, dtype="int64")

    _check_unique_column(
        supplier_product_ids,
        "supplier_product_id",
        "supplier_products",
        errors,
    )

    seen_pairs: set[tuple[str, str]] = set()
    for row_index, (
        product_id,
        supplier_id,
        unit_price,
        shipping_cost,
        bulk_discount_pct,
        discount_min_qty,
        lead_time_days,
    ) in enumerate(
        zip(
            product_ids,
            supplier_ids,
            unit_prices,
            shipping_costs,
            bulk_discount_pcts,
            discount_min_qtys,
            lead_time_days_list,
        ),
        start=1,
    ):
        if product_id and product_id not in valid_product_ids:
            errors.append(
                f"supplier_products row {row_index}: unknown product_id '{product_id}'"
            )
        if supplier_id and supplier_id not in valid_supplier_ids:
            errors.append(
                f"supplier_products row {row_index}: unknown supplier_id '{supplier_id}'"
            )
        pair = (product_id, supplier_id)
        if product_id and supplier_id:
            if pair in seen_pairs:
                errors.append(
                    f"supplier_products row {row_index}: duplicate (product_id, supplier_id) pair {pair}"
                )
            else:
                seen_pairs.add(pair)
        if unit_price <= 0:
            errors.append(
                f"supplier_products row {row_index}: unit_price must be > 0"
            )
        if shipping_cost < 0:
            errors.append(
                f"supplier_products row {row_index}: shipping_cost must be >= 0"
            )
        if bulk_discount_pct < 0 or bulk_discount_pct >= 100:
            errors.append(
                f"supplier_products row {row_index}: bulk_discount_pct must be >= 0 and < 100"
            )
        if discount_min_qty <= 0:
            errors.append(
                f"supplier_products row {row_index}: discount_min_qty must be > 0"
            )
        if lead_time_days <= 0:
            errors.append(
                f"supplier_products row {row_index}: lead_time_days must be > 0"
            )

    if errors:
        raise DataValidationError("; ".join(errors))
    return validated


def validate_delivery_history(
    delivery_history_frame: pd.DataFrame,
    valid_supplier_ids: set[str],
) -> pd.DataFrame:
    _check_required_columns(
        delivery_history_frame,
        DELIVERY_HISTORY_REQUIRED_COLUMNS,
        "delivery_history",
    )
    if delivery_history_frame.empty:
        raise DataValidationError("delivery_history: dataset must not be empty")

    validated = (
        delivery_history_frame[DELIVERY_HISTORY_REQUIRED_COLUMNS]
        .copy()
        .reset_index(drop=True)
    )
    errors: list[str] = []

    history_ids = _clean_non_empty_text(
        validated["history_id"],
        "history_id",
        "delivery_history",
        errors,
    )
    supplier_ids = _clean_non_empty_text(
        validated["supplier_id"],
        "supplier_id",
        "delivery_history",
        errors,
    )
    total_orders_list = _parse_integer_column(
        validated["total_orders"],
        "total_orders",
        "delivery_history",
        errors,
    )
    on_time_orders_list = _parse_integer_column(
        validated["on_time_orders"],
        "on_time_orders",
        "delivery_history",
        errors,
    )
    defect_rate_pcts = _parse_float_column(
        validated["defect_rate_pct"],
        "defect_rate_pct",
        "delivery_history",
        errors,
    )

    validated["history_id"] = pd.Series(history_ids, index=validated.index, dtype="object")
    validated["supplier_id"] = pd.Series(supplier_ids, index=validated.index, dtype="object")
    validated["total_orders"] = pd.Series(total_orders_list, index=validated.index, dtype="int64")
    validated["on_time_orders"] = pd.Series(on_time_orders_list, index=validated.index, dtype="int64")
    validated["defect_rate_pct"] = pd.Series(defect_rate_pcts, index=validated.index, dtype="float64")

    _check_unique_column(history_ids, "history_id", "delivery_history", errors)
    _check_unique_column(supplier_ids, "supplier_id", "delivery_history", errors)

    for row_index, (supplier_id, total_orders, on_time_orders, defect_rate_pct) in enumerate(
        zip(supplier_ids, total_orders_list, on_time_orders_list, defect_rate_pcts),
        start=1,
    ):
        if supplier_id and supplier_id not in valid_supplier_ids:
            errors.append(
                f"delivery_history row {row_index}: unknown supplier_id '{supplier_id}'"
            )
        if total_orders <= 0:
            errors.append(
                f"delivery_history row {row_index}: total_orders must be > 0"
            )
        if on_time_orders < 0 or on_time_orders > total_orders:
            errors.append(
                f"delivery_history row {row_index}: on_time_orders must be between 0 and total_orders"
            )
        if defect_rate_pct < 0 or defect_rate_pct > 100:
            errors.append(
                f"delivery_history row {row_index}: defect_rate_pct must be between 0 and 100"
            )

    if errors:
        raise DataValidationError("; ".join(errors))
    return validated


def validate_dataset(
    products_frame: pd.DataFrame,
    suppliers_frame: pd.DataFrame,
    supplier_products_frame: pd.DataFrame,
    delivery_history_frame: pd.DataFrame,
) -> dict[str, pd.DataFrame]:
    validated_products = validate_products(products_frame)
    validated_suppliers = validate_suppliers(suppliers_frame)

    valid_product_ids = set(validated_products["product_id"].tolist())
    valid_supplier_ids = set(validated_suppliers["supplier_id"].tolist())

    validated_supplier_products = validate_supplier_products(
        supplier_products_frame,
        valid_product_ids=valid_product_ids,
        valid_supplier_ids=valid_supplier_ids,
    )
    validated_delivery_history = validate_delivery_history(
        delivery_history_frame,
        valid_supplier_ids=valid_supplier_ids,
    )

    return {
        "products": validated_products,
        "suppliers": validated_suppliers,
        "supplier_products": validated_supplier_products,
        "delivery_history": validated_delivery_history,
    }
