import html

import altair as alt
import pandas as pd
from pandas.io.formats.style import Styler
import streamlit as st

from src.knowledge_base import (
    FLAG_OVER_BUDGET,
    STATUS_CAUTION,
    STATUS_RECOMMENDED,
    STATUS_REJECTED,
)
from src.model_management import WhatIfEvaluationResult

STATUS_STYLE_MAP: dict[str, str] = {
    STATUS_RECOMMENDED: "background-color: #dcfce7; color: #166534; font-weight: 600;",
    STATUS_CAUTION: "background-color: #fef3c7; color: #92400e; font-weight: 600;",
    STATUS_REJECTED: "background-color: #fee2e2; color: #991b1b; font-weight: 600;",
}

STATUS_BADGE_COLORS: dict[str, tuple[str, str]] = {
    STATUS_RECOMMENDED: ("#dcfce7", "#166534"),
    STATUS_CAUTION: ("#fef3c7", "#92400e"),
    STATUS_REJECTED: ("#fee2e2", "#991b1b"),
}

STATUS_COLOR_DOMAIN: list[str] = [
    STATUS_RECOMMENDED,
    STATUS_CAUTION,
    STATUS_REJECTED,
]
STATUS_COLOR_RANGE: list[str] = ["#16a34a", "#d97706", "#dc2626"]

CRITERION_CHART_COLUMNS: dict[str, str] = {
    "cost_weighted": "Cost",
    "lead_time_weighted": "Lead Time",
    "quality_weighted": "Quality",
    "reliability_weighted": "Reliability",
}
CRITERION_COLOR_DOMAIN: list[str] = [
    "Cost",
    "Lead Time",
    "Quality",
    "Reliability",
]
CRITERION_COLOR_RANGE: list[str] = ["#2563eb", "#0891b2", "#16a34a", "#7c3aed"]


def format_discount_cell(row: pd.Series) -> str:
    if bool(row["discount_applied"]):
        pct = float(row["effective_discount_pct"])
        savings = float(row["discount_savings"])
        return f"{pct:.1f}% (-${savings:,.2f})"
    bulk_pct = float(row["bulk_discount_pct"])
    if bulk_pct > 0.0:
        min_qty = int(row["discount_min_qty"])
        return f"None (min {min_qty})"
    return "None"


def _render_status_badge(label: str, status_key: str) -> None:
    bg_color, text_color = STATUS_BADGE_COLORS.get(status_key, ("#e2e8f0", "#1e293b"))
    safe_label = html.escape(label)
    st.markdown(
        f'<span style="display:inline-block;padding:0.2rem 0.65rem;border-radius:9999px;'
        f'background-color:{bg_color};color:{text_color};font-size:0.85rem;font-weight:600;">'
        f"{safe_label}</span>",
        unsafe_allow_html=True,
    )


def _is_same_candidate(
    first_row: dict[str, object],
    second_row: dict[str, object],
) -> bool:
    if (
        "supplier_id" in first_row
        and "supplier_id" in second_row
        and first_row["supplier_id"] is not None
        and second_row["supplier_id"] is not None
    ):
        return str(first_row["supplier_id"]) == str(second_row["supplier_id"])
    return (
        str(first_row["supplier_name"]) == str(second_row["supplier_name"])
        and int(first_row["rank"]) == int(second_row["rank"])
    )


def build_comparison_table(evaluated_candidates: pd.DataFrame) -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    for _, row in evaluated_candidates.iterrows():
        total_cost = float(row["total_cost"])
        if bool(row["discount_applied"]):
            discount_pct = float(row["effective_discount_pct"])
            cost_text = f"${total_cost:,.2f} (-{discount_pct:.0f}%)"
        else:
            cost_text = f"${total_cost:,.2f}"
        rows.append(
            {
                "Supplier": f"#{int(row['rank'])} {row['supplier_name']}",
                "Status": str(row["compliance_status"]),
                "Risk Flags": str(row["risk_flags_text"]),
                "Total Cost": cost_text,
                "Lead Time": f"{int(row['lead_time_days'])} days",
                "Defect Rate": float(row["defect_rate_pct"]),
                "WSM Score": float(row["weighted_score"]),
            }
        )
    return pd.DataFrame(rows)


def _style_status_cell(value: object) -> str:
    return STATUS_STYLE_MAP.get(str(value), "")


def style_comparison_table(display_df: pd.DataFrame) -> Styler:
    return (
        display_df.style.map(_style_status_cell, subset=["Status"])
        .format(
            {
                "Defect Rate": "{:.1f}%",
                "WSM Score": "{:.2f}",
            }
        )
    )


def build_score_breakdown_table(evaluated_candidates: pd.DataFrame) -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    for _, row in evaluated_candidates.iterrows():
        rows.append(
            {
                "Rank": int(row["rank"]),
                "Supplier": str(row["supplier_name"]),
                "Cost Score": float(row["cost_score"]),
                "Lead Time Score": float(row["lead_time_score"]),
                "Quality Score": float(row["quality_score"]),
                "Reliability Score": float(row["reliability_score"]),
                "WSM Score": float(row["weighted_score"]),
                "Screening Details": str(row["rule_reasons_text"]),
            }
        )
    return pd.DataFrame(rows)


def build_supplier_profile_table(evaluated_candidates: pd.DataFrame) -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    for _, row in evaluated_candidates.iterrows():
        total_orders = int(row["total_orders"])
        on_time_orders = int(row["on_time_orders"])
        on_time_rate = (on_time_orders / total_orders) * 100.0 if total_orders > 0 else 0.0
        rows.append(
            {
                "Rank": int(row["rank"]),
                "Supplier": str(row["supplier_name"]),
                "Region": str(row["region"]),
                "Payment Terms": f"Net {int(row['payment_terms_days'])} days",
                "Unit Price ($)": float(row["unit_price"]),
                "Bulk Discount": format_discount_cell(row),
                "Reliability (%)": float(row["raw_reliability"]) * 100.0,
                "On-Time Rate (%)": on_time_rate,
            }
        )
    return pd.DataFrame(rows)


def build_weighted_score_chart(evaluated_candidates: pd.DataFrame) -> alt.Chart:
    chart_source = evaluated_candidates[
        [
            "rank",
            "supplier_name",
            "compliance_status",
            "weighted_score",
            *CRITERION_CHART_COLUMNS.keys(),
        ]
    ].copy()
    melted = chart_source.melt(
        id_vars=["rank", "supplier_name", "compliance_status", "weighted_score"],
        value_vars=list(CRITERION_CHART_COLUMNS.keys()),
        var_name="criterion_col",
        value_name="weighted_contribution",
    )
    melted["Criterion"] = melted["criterion_col"].map(CRITERION_CHART_COLUMNS)
    supplier_order = (
        evaluated_candidates.sort_values(by="rank", ascending=True)["supplier_name"]
        .astype(str)
        .tolist()
    )
    chart_height = max(360, len(evaluated_candidates) * 72)
    return (
        alt.Chart(melted)
        .mark_bar()
        .encode(
            x=alt.X(
                "weighted_contribution:Q",
                title="Weighted Score Contribution (0-100)",
                scale=alt.Scale(domain=[0, 100]),
            ),
            y=alt.Y(
                "supplier_name:N",
                title=None,
                sort=supplier_order,
                axis=alt.Axis(labelOverlap=False, labelLimit=240),
            ),
            color=alt.Color(
                "Criterion:N",
                scale=alt.Scale(
                    domain=CRITERION_COLOR_DOMAIN,
                    range=CRITERION_COLOR_RANGE,
                ),
                legend=alt.Legend(orient="bottom", title="Criterion"),
            ),
            tooltip=[
                alt.Tooltip("rank:Q", title="Rank", format="d"),
                alt.Tooltip("supplier_name:N", title="Supplier"),
                alt.Tooltip("Criterion:N", title="Criterion"),
                alt.Tooltip(
                    "weighted_contribution:Q",
                    title="Contribution",
                    format=".2f",
                ),
                alt.Tooltip("weighted_score:Q", title="Total WSM Score", format=".2f"),
                alt.Tooltip("compliance_status:N", title="Status"),
            ],
        )
        .properties(
            title="Weighted Score Breakdown by Criterion",
            height=chart_height,
        )
    )


def build_cost_vs_score_chart(
    evaluated_candidates: pd.DataFrame,
    budget_limit: float | None,
) -> alt.Chart:
    chart_source = evaluated_candidates[
        [
            "rank",
            "supplier_name",
            "total_cost",
            "weighted_score",
            "lead_time_days",
            "defect_rate_pct",
            "compliance_status",
            "risk_flags_text",
        ]
    ].copy()
    chart_height = max(360, len(evaluated_candidates) * 72)
    points = (
        alt.Chart(chart_source)
        .mark_circle(size=160, opacity=0.9)
        .encode(
            x=alt.X(
                "total_cost:Q",
                title="Estimated Total Order Cost ($)",
                axis=alt.Axis(format="$,.0f"),
                scale=alt.Scale(zero=False, padding=20),
            ),
            y=alt.Y(
                "weighted_score:Q",
                title="WSM Score (0-100)",
                scale=alt.Scale(domain=[0, 105]),
            ),
            color=alt.Color(
                "compliance_status:N",
                scale=alt.Scale(
                    domain=STATUS_COLOR_DOMAIN,
                    range=STATUS_COLOR_RANGE,
                ),
                legend=alt.Legend(orient="bottom", title="Compliance Status"),
            ),
            tooltip=[
                alt.Tooltip("rank:Q", title="Rank", format="d"),
                alt.Tooltip("supplier_name:N", title="Supplier"),
                alt.Tooltip("compliance_status:N", title="Status"),
                alt.Tooltip("total_cost:Q", title="Total Cost", format="$,.2f"),
                alt.Tooltip("weighted_score:Q", title="WSM Score", format=".2f"),
                alt.Tooltip("lead_time_days:Q", title="Lead Time (days)", format="d"),
                alt.Tooltip("defect_rate_pct:Q", title="Defect Rate (%)", format=".1f"),
                alt.Tooltip("risk_flags_text:N", title="Risk Flags"),
            ],
        )
    )
    labels = (
        alt.Chart(chart_source)
        .mark_text(align="left", dx=8, dy=-6, fontSize=11)
        .encode(
            x=alt.X("total_cost:Q"),
            y=alt.Y("weighted_score:Q"),
            text=alt.Text("supplier_name:N"),
            color=alt.Color(
                "compliance_status:N",
                scale=alt.Scale(
                    domain=STATUS_COLOR_DOMAIN,
                    range=STATUS_COLOR_RANGE,
                ),
                legend=None,
            ),
        )
    )
    layers: list[alt.Chart] = [points, labels]
    if budget_limit is not None:
        budget_frame = pd.DataFrame([{"budget_limit": float(budget_limit)}])
        budget_rule = (
            alt.Chart(budget_frame)
            .mark_rule(color="#dc2626", strokeDash=[6, 4], strokeWidth=2)
            .encode(
                x=alt.X("budget_limit:Q"),
                tooltip=[
                    alt.Tooltip("budget_limit:Q", title="Budget Cap", format="$,.2f")
                ],
            )
        )
        layers.append(budget_rule)
    return alt.layer(*layers).properties(
        title="Total Order Cost vs. WSM Score",
        height=chart_height,
    )


def render_result_card(result: WhatIfEvaluationResult) -> None:
    counts = result.status_counts
    rec_count = counts.get(STATUS_RECOMMENDED, 0)
    caution_count = counts.get(STATUS_CAUTION, 0)
    rejected_count = counts.get(STATUS_REJECTED, 0)
    overview_text = (
        f"{rec_count} Recommended · {caution_count} Caution · {rejected_count} Rejected"
    )

    with st.container(border=True):
        recommended = result.recommended_supplier
        if recommended is not None:
            rec_name = str(recommended["supplier_name"])
            rec_status = str(recommended["compliance_status"])
            rec_rank = int(recommended["rank"])
            rec_score = float(recommended["weighted_score"])
            rec_cost = float(recommended["total_cost"])
            rec_days = int(recommended["lead_time_days"])
            rec_defect = float(recommended["defect_rate_pct"])
            region = str(recommended["region"])
            payment_days = int(recommended["payment_terms_days"])
            discount_applied = bool(recommended.get("discount_applied", False))
            discount_pct = float(recommended.get("effective_discount_pct", 0.0))
            discount_savings = float(recommended.get("discount_savings", 0.0))

            header_left, header_right = st.columns([3, 1])
            with header_left:
                _render_status_badge(rec_status, rec_status)
                st.markdown(f"### {rec_name}")
                st.caption(f"{region} · Net {payment_days} days")
            with header_right:
                st.caption(overview_text)

            col1, col2, col3, col4 = st.columns(4)
            cost_delta = (
                f"{discount_pct:.1f}% bulk discount (-${discount_savings:,.2f})"
                if discount_applied
                else None
            )
            col1.metric("Total Cost", f"${rec_cost:,.2f}", delta=cost_delta)
            col2.metric("Lead Time", f"{rec_days} days")
            col3.metric("Defect Rate", f"{rec_defect:.1f}%")
            col4.metric(
                "WSM Score",
                f"{rec_score:.2f} / 100",
                delta=f"Rank #{rec_rank}",
                delta_color="off",
            )

            st.write(result.explanation.primary_reason)

            top_scored = result.top_scored_supplier
            if not _is_same_candidate(top_scored, recommended):
                top_name = str(top_scored["supplier_name"])
                top_score = float(top_scored["weighted_score"])
                top_cost = float(top_scored["total_cost"])
                top_status = str(top_scored["compliance_status"])
                top_flags = str(top_scored["risk_flags_text"])
                top_reasons = str(top_scored["rule_reasons_text"])
                st.warning(
                    f"Top WSM candidate **{top_name}** (Rank #1, {top_score:.2f}/100, "
                    f"${top_cost:,.2f}) was bypassed with status **{top_status}** due to "
                    f"**{top_flags}** ({top_reasons})."
                )
            else:
                disqualified_cheaper = [
                    dict(record)
                    for record in result.evaluated_candidates.to_dict(orient="records")
                    if not _is_same_candidate(dict(record), recommended)
                    and float(record["total_cost"]) < rec_cost
                    and str(record["compliance_status"]) != STATUS_RECOMMENDED
                ]
                if disqualified_cheaper:
                    cheapest = min(
                        disqualified_cheaper,
                        key=lambda record: float(record["total_cost"]),
                    )
                    st.info(
                        f"Cheaper candidate **{cheapest['supplier_name']}** "
                        f"(${float(cheapest['total_cost']):,.2f}) received status "
                        f"**{cheapest['compliance_status']}** due to "
                        f"**{cheapest['risk_flags_text']}**."
                    )

            if result.in_budget_alternative is not None:
                over_budget_names = [
                    f"{row['supplier_name']} (${float(row['total_cost']):,.2f})"
                    for row in result.evaluated_candidates.to_dict(orient="records")
                    if FLAG_OVER_BUDGET in tuple(row["risk_flags"])
                ]
                if over_budget_names:
                    alt_name = str(result.in_budget_alternative["supplier_name"])
                    alt_cost = float(result.in_budget_alternative["total_cost"])
                    alt_score = float(result.in_budget_alternative["weighted_score"])
                    alt_status = str(result.in_budget_alternative["compliance_status"])
                    budget_limit = result.rules_config.budget_limit
                    budget_label = (
                        f"${budget_limit:,.2f}" if budget_limit is not None else "budget"
                    )
                    st.info(
                        f"**Best In-Budget Alternative (within {budget_label}):** {alt_name} "
                        f"(${alt_cost:,.2f}, WSM Score: {alt_score:.2f}/100, Status: {alt_status}). "
                        f"Excluded over budget: {', '.join(over_budget_names)}."
                    )

            if rec_status == STATUS_CAUTION:
                caution_reasons = str(recommended["rule_reasons_text"])
                st.warning(
                    f"Caution notice: {rec_name} triggered {caution_reasons}. "
                    "Enable Strict Deadline to reject late deliveries."
                )
        else:
            header_left, header_right = st.columns([3, 1])
            with header_left:
                _render_status_badge("No Compliant Supplier Available", STATUS_REJECTED)
                st.markdown("### No Compliant Supplier Available")
            with header_right:
                st.caption(overview_text)

            st.error(result.explanation.primary_reason)
            st.caption(
                "Consider increasing the budget cap, extending the maximum allowed lead time, "
                "relaxing the reliability threshold, or disabling Strict Deadline to identify a viable supplier."
            )
