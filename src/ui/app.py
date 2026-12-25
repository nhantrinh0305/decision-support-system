from pathlib import Path
import sys

import pandas as pd
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.data_management import (
    DEFAULT_DB_PATH,
    get_supplier_candidates,
    list_products,
    seed_database,
)
from src.knowledge_base import (
    DEFAULT_MAX_ALLOWED_DAYS,
    DEFAULT_MAX_DEFECT_RATE_PCT,
    DEFAULT_MIN_RELIABILITY,
    DEFAULT_STRICT_DEADLINE,
)
from src.model_management import (
    CRITERION_KEYS,
    WEIGHT_PRESETS,
    WhatIfScenario,
    evaluate_what_if_scenario,
    get_preset_weights,
    normalize_weights,
)
from src.ui.components import (
    build_comparison_table,
    build_cost_vs_score_chart,
    build_score_breakdown_table,
    build_supplier_profile_table,
    build_weighted_score_chart,
    render_result_card,
    style_comparison_table,
)

SLIDER_STATE_KEYS: dict[str, str] = {
    "cost": "slider_cost",
    "lead_time": "slider_lead_time",
    "quality": "slider_quality",
    "reliability": "slider_reliability",
}

CRITERION_DISPLAY_NAMES: dict[str, str] = {
    "cost": "Cost",
    "lead_time": "Lead Time",
    "quality": "Quality",
    "reliability": "Reliability",
}

PRESET_STATE_KEY: str = "purchasing_priority"

PRESET_ORDER: tuple[str, ...] = (
    "Balanced",
    "Cost-Focused",
    "Urgent Restock",
    "Quality-First",
)

PRIORITY_OPTIONS: tuple[str, ...] = (*PRESET_ORDER, "Custom")


def initialize_weight_state() -> None:
    balanced_weights = WEIGHT_PRESETS["Balanced"]
    for key in CRITERION_KEYS:
        state_key = SLIDER_STATE_KEYS[key]
        if state_key not in st.session_state:
            st.session_state[state_key] = int(round(balanced_weights[key] * 100.0))
    if PRESET_STATE_KEY not in st.session_state:
        st.session_state[PRESET_STATE_KEY] = "Balanced"


def detect_active_preset(normalized_weights: dict[str, float]) -> str:
    for preset_name in PRESET_ORDER:
        preset_weights = WEIGHT_PRESETS[preset_name]
        if all(
            abs(normalized_weights[key] - preset_weights[key]) < 1e-6
            for key in CRITERION_KEYS
        ):
            return preset_name
    return "Custom"


def on_priority_change() -> None:
    selected_priority = str(st.session_state[PRESET_STATE_KEY])
    if selected_priority in WEIGHT_PRESETS:
        preset_weights = get_preset_weights(selected_priority)
        for key in CRITERION_KEYS:
            st.session_state[SLIDER_STATE_KEYS[key]] = int(
                round(preset_weights[key] * 100.0)
            )


def on_weight_slider_change() -> None:
    raw_weights = {
        key: float(st.session_state[SLIDER_STATE_KEYS[key]])
        for key in CRITERION_KEYS
    }
    normalized_weights = normalize_weights(raw_weights)
    st.session_state[PRESET_STATE_KEY] = detect_active_preset(normalized_weights)


def format_weight_percentage(weight: float) -> str:
    pct = weight * 100.0
    if abs(pct - round(pct)) < 0.05:
        return f"{pct:.0f}%"
    return f"{pct:.1f}%"


def render_sidebar(products: pd.DataFrame) -> tuple[dict[str, object], WhatIfScenario]:
    initialize_weight_state()

    st.sidebar.header("What-If Controls")

    product_ids = products["product_id"].astype(str).tolist()
    product_lookup = products.set_index("product_id").to_dict(orient="index")
    selected_product_id = st.sidebar.selectbox(
        "Product",
        options=product_ids,
        format_func=lambda pid: (
            f"{pid} — {product_lookup[pid]['name']} ({product_lookup[pid]['category']})"
        ),
        key="selected_product_id",
    )
    selected_product = {
        "product_id": str(selected_product_id),
        **product_lookup[selected_product_id],
    }

    quantity = int(
        st.sidebar.number_input(
            "Order Quantity",
            min_value=1,
            max_value=10000,
            value=100,
            step=10,
            key="order_quantity",
        )
    )

    st.sidebar.selectbox(
        "Purchasing Priority",
        options=PRIORITY_OPTIONS,
        key=PRESET_STATE_KEY,
        on_change=on_priority_change,
    )

    current_raw_weights = {
        key: float(st.session_state[SLIDER_STATE_KEYS[key]])
        for key in CRITERION_KEYS
    }
    normalized_weights = normalize_weights(current_raw_weights)
    effective_summary = " · ".join(
        f"{CRITERION_DISPLAY_NAMES[key]} {format_weight_percentage(normalized_weights[key])}"
        for key in CRITERION_KEYS
    )
    st.sidebar.caption(f"Weights: {effective_summary}")
    if sum(current_raw_weights.values()) == 0.0:
        st.sidebar.info(
            "All criterion sliders are at 0; equal 25.0% weights are applied automatically."
        )

    st.sidebar.divider()

    enable_budget_cap = bool(
        st.sidebar.toggle(
            "Enable Budget Cap",
            value=False,
            key="enable_budget_cap",
        )
    )
    budget_limit: float | None = None
    if enable_budget_cap:
        budget_limit = float(
            st.sidebar.number_input(
                "Budget Cap ($)",
                min_value=100.0,
                max_value=1000000.0,
                value=6500.0,
                step=250.0,
                format="%.2f",
                key="budget_cap",
            )
        )

    enable_lead_time_limit = st.sidebar.toggle(
        "Enable Lead Time Limit",
        value=True,
        key="enable_lead_time_limit",
    )
    max_allowed_days = None
    strict_deadline = False
    if enable_lead_time_limit:
        max_allowed_days = st.sidebar.slider(
            "Max Allowed Lead Time (days)",
            min_value=1,
            max_value=30,
            value=DEFAULT_MAX_ALLOWED_DAYS,
            step=1,
            key="max_allowed_days",
        )
        strict_deadline = st.sidebar.toggle(
            "Strict Deadline (Reject Late Deliveries)",
            value=DEFAULT_STRICT_DEADLINE,
            key="strict_deadline",
        )

    raw_weights: dict[str, float] = {}
    with st.sidebar.expander("Advanced Settings", expanded=False):
        st.caption("Criterion Weights (Auto-Normalized)")
        for key in CRITERION_KEYS:
            slider_value = st.slider(
                CRITERION_DISPLAY_NAMES[key],
                min_value=0,
                max_value=100,
                step=1,
                key=SLIDER_STATE_KEYS[key],
                on_change=on_weight_slider_change,
            )
            raw_weights[key] = float(slider_value)

        st.divider()
        st.caption("Screening Thresholds")
        max_defect_rate_pct = float(
            st.slider(
                "Max Defect Rate (%)",
                min_value=0.0,
                max_value=20.0,
                value=float(DEFAULT_MAX_DEFECT_RATE_PCT),
                step=0.5,
                key="max_defect_rate_pct",
            )
        )
        min_reliability_pct = float(
            st.slider(
                "Min Reliability (%)",
                min_value=0.0,
                max_value=100.0,
                value=float(DEFAULT_MIN_RELIABILITY * 100.0),
                step=1.0,
                key="min_reliability_pct",
            )
        )

    scenario = WhatIfScenario(
        quantity=quantity,
        weights=raw_weights,
        max_allowed_days=max_allowed_days,
        budget_limit=budget_limit,
        strict_deadline=strict_deadline,
        max_defect_rate_pct=max_defect_rate_pct,
        min_reliability=min_reliability_pct / 100.0,
    )
    return selected_product, scenario


@st.cache_resource
def ensure_database_ready() -> Path:
    if not DEFAULT_DB_PATH.exists():
        seed_database(db_path=DEFAULT_DB_PATH)
    return DEFAULT_DB_PATH


def main() -> None:
    st.set_page_config(page_title="Supplier Selection DSS", layout="wide")
    st.title("Supplier Selection Decision Support System")

    try:
        ensure_database_ready()
        products = list_products()
    except FileNotFoundError as error:
        st.error(
            f"{error}\n\nRun `python -m src.data_management.seed_database` from the project root and reload this page."
        )
        return

    if products.empty:
        st.error("No products found in SQLite database. Seed the database first.")
        return

    selected_product, scenario = render_sidebar(products)
    candidates = get_supplier_candidates(str(selected_product["product_id"]))
    result = evaluate_what_if_scenario(candidates, scenario)

    budget_text = (
        f"${result.rules_config.budget_limit:,.2f}"
        if result.rules_config.budget_limit is not None
        else "No Cap"
    )
    lead_time_text = "No Limit"
    if scenario.max_allowed_days is not None:
        deadline_mode = "Strict (Reject)" if scenario.strict_deadline else "Soft (Caution)"
        unit = "day" if scenario.max_allowed_days == 1 else "days"
        lead_time_text = f"{scenario.max_allowed_days} {unit} ({deadline_mode})"
    st.caption(
        f"Product: {selected_product['product_id']} — {selected_product['name']} "
        f"({selected_product['category']}) | "
        f"Quantity: {scenario.quantity} {selected_product['unit']}s | "
        f"Budget Cap: {budget_text} | "
        f"Max Lead Time: {lead_time_text}"
    )

    overview_tab, analysis_tab = st.tabs(["Decision Overview", "Detailed Analysis"])

    with overview_tab:
        render_result_card(result)
        st.subheader("Supplier Comparison")
        display_df = build_comparison_table(result.evaluated_candidates)
        styled_df = style_comparison_table(display_df)
        st.dataframe(styled_df, width="stretch", hide_index=True)

    with analysis_tab:
        st.subheader("Visual Trade-Off Analysis")
        chart_left, chart_right = st.columns(2)
        with chart_left:
            st.altair_chart(
                build_weighted_score_chart(result.evaluated_candidates),
                width="stretch",
            )
        with chart_right:
            st.altair_chart(
                build_cost_vs_score_chart(
                    result.evaluated_candidates,
                    result.rules_config.budget_limit,
                ),
                width="stretch",
            )

        st.subheader("Normalized Criterion Scores & Screening Details")
        breakdown_df = build_score_breakdown_table(result.evaluated_candidates)
        st.dataframe(
            breakdown_df.style.format(
                {
                    "Cost Score": "{:.1f}",
                    "Lead Time Score": "{:.1f}",
                    "Quality Score": "{:.1f}",
                    "Reliability Score": "{:.1f}",
                    "WSM Score": "{:.2f}",
                }
            ),
            width="stretch",
            hide_index=True,
        )

        st.subheader("Supplier Profile & Contract Context")
        profile_df = build_supplier_profile_table(result.evaluated_candidates)
        st.dataframe(
            profile_df.style.format(
                {
                    "Unit Price ($)": "${:,.2f}",
                    "Reliability (%)": "{:.1f}%",
                    "On-Time Rate (%)": "{:.1f}%",
                }
            ),
            width="stretch",
            hide_index=True,
        )
        st.caption(
            "Human-in-the-Loop Context: Use Region and Payment Terms alongside quantitative WSM scores and IF-THEN risk flags when finalizing procurement contracts."
        )


if __name__ == "__main__":
    main()
