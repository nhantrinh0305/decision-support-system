import pandas as pd

DEFAULT_WEIGHTS: dict[str, float] = {
    "cost": 0.35,
    "lead_time": 0.25,
    "quality": 0.25,
    "reliability": 0.15,
}


def compute_basic_total_cost(
    unit_price: pd.Series,
    shipping_cost: pd.Series,
    quantity: int,
) -> pd.Series:
    if quantity <= 0:
        raise ValueError(f"quantity must be positive, got {quantity}")
    return unit_price * quantity + shipping_cost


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
    if quantity <= 0:
        raise ValueError(f"quantity must be positive, got {quantity}")

    active_weights = DEFAULT_WEIGHTS if weights is None else weights
    scored = candidates.copy()
    scored["total_cost"] = compute_basic_total_cost(
        scored["unit_price"],
        scored["shipping_cost"],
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
    scored["weighted_score"] = (
        active_weights["cost"] * scored["cost_score"]
        + active_weights["lead_time"] * scored["lead_time_score"]
        + active_weights["quality"] * scored["quality_score"]
        + active_weights["reliability"] * scored["reliability_score"]
    )
    ranked = scored.sort_values(
        by=["weighted_score", "total_cost"],
        ascending=[False, True],
    ).reset_index(drop=True)
    ranked.insert(0, "rank", range(1, len(ranked) + 1))
    return ranked
