import pandas as pd

from src.model_management.presets import DEFAULT_WEIGHTS, normalize_weights


def _validate_quantity(quantity: int) -> None:
    if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity <= 0:
        raise ValueError(f"quantity must be a positive integer, got {quantity}")


def compute_discount_rate(
    bulk_discount_pct: pd.Series,
    discount_min_qty: pd.Series,
    quantity: int,
) -> pd.Series:
    _validate_quantity(quantity)
    discount_pct = bulk_discount_pct.astype(float)
    qualifies = (quantity >= discount_min_qty) & (discount_pct > 0.0)
    return (discount_pct / 100.0).where(qualifies, 0.0)


def compute_total_cost(
    unit_price: pd.Series,
    shipping_cost: pd.Series,
    bulk_discount_pct: pd.Series,
    discount_min_qty: pd.Series,
    quantity: int,
) -> pd.Series:
    _validate_quantity(quantity)
    discount_rate = compute_discount_rate(
        bulk_discount_pct,
        discount_min_qty,
        quantity,
    )
    return (
        unit_price.astype(float) * quantity * (1.0 - discount_rate)
        + shipping_cost.astype(float)
    )


def compute_raw_reliability(
    reliability_rating: pd.Series,
    on_time_orders: pd.Series,
    total_orders: pd.Series,
) -> pd.Series:
    safe_total_orders = total_orders.where(total_orders > 0, pd.NA)
    on_time_rate = (on_time_orders / safe_total_orders).fillna(0.0)
    return 0.5 * (reliability_rating / 5.0) + 0.5 * on_time_rate


def normalize_min_max(values: pd.Series, higher_is_better: bool) -> pd.Series:
    numeric_values = values.astype(float)
    min_value = float(numeric_values.min())
    max_value = float(numeric_values.max())
    if max_value == min_value:
        return pd.Series(100.0, index=values.index, dtype=float)
    if higher_is_better:
        return 100.0 * (numeric_values - min_value) / (max_value - min_value)
    return 100.0 * (max_value - numeric_values) / (max_value - min_value)


def score_supplier_candidates(
    candidates: pd.DataFrame,
    quantity: int = 100,
    weights: dict[str, float] | None = None,
) -> pd.DataFrame:
    if candidates.empty:
        raise ValueError("candidates must not be empty")
    _validate_quantity(quantity)

    active_weights = normalize_weights(DEFAULT_WEIGHTS if weights is None else weights)
    scored = candidates.copy()

    discount_rate = compute_discount_rate(
        scored["bulk_discount_pct"],
        scored["discount_min_qty"],
        quantity,
    )
    scored["discount_applied"] = discount_rate > 0.0
    scored["effective_discount_pct"] = discount_rate * 100.0
    scored["subtotal_before_discount"] = scored["unit_price"].astype(float) * quantity
    scored["discount_savings"] = scored["subtotal_before_discount"] * discount_rate
    scored["total_cost"] = compute_total_cost(
        scored["unit_price"],
        scored["shipping_cost"],
        scored["bulk_discount_pct"],
        scored["discount_min_qty"],
        quantity,
    )
    scored["raw_reliability"] = compute_raw_reliability(
        scored["reliability_rating"],
        scored["on_time_orders"],
        scored["total_orders"],
    )
    scored["cost_score"] = normalize_min_max(
        scored["total_cost"],
        higher_is_better=False,
    )
    scored["lead_time_score"] = normalize_min_max(
        scored["lead_time_days"],
        higher_is_better=False,
    )
    scored["quality_score"] = normalize_min_max(
        scored["defect_rate_pct"],
        higher_is_better=False,
    )
    scored["reliability_score"] = normalize_min_max(
        scored["raw_reliability"],
        higher_is_better=True,
    )
    scored["cost_weighted"] = active_weights["cost"] * scored["cost_score"]
    scored["lead_time_weighted"] = active_weights["lead_time"] * scored["lead_time_score"]
    scored["quality_weighted"] = active_weights["quality"] * scored["quality_score"]
    scored["reliability_weighted"] = (
        active_weights["reliability"] * scored["reliability_score"]
    )
    scored["weighted_score"] = (
        scored["cost_weighted"]
        + scored["lead_time_weighted"]
        + scored["quality_weighted"]
        + scored["reliability_weighted"]
    )

    if "supplier_id" in scored.columns:
        sort_columns = ["weighted_score", "total_cost", "supplier_id"]
        ascending = [False, True, True]
    else:
        sort_columns = ["weighted_score", "total_cost"]
        ascending = [False, True]

    ranked = scored.sort_values(
        by=sort_columns,
        ascending=ascending,
    ).reset_index(drop=True)
    ranked.insert(0, "rank", range(1, len(ranked) + 1))
    return ranked
