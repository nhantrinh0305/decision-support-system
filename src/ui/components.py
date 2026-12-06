import altair as alt
import pandas as pd
from pandas.io.formats.style import Styler
import streamlit as st

from src.knowledge_base import (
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


def build_comparison_table(evaluated_candidates: pd.DataFrame) -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    for _, row in evaluated_candidates.iterrows():
        rows.append(
            {
                "Rank": int(row["rank"]),
                "Supplier": str(row["supplier_name"]),
                "Status": str(row["compliance_status"]),
                "WSM Score": float(row["weighted_score"]),
                "Total Cost ($)": float(row["total_cost"]),
                "Unit Price ($)": float(row["unit_price"]),
                "Bulk Discount": format_discount_cell(row),
                "Lead Time (days)": int(row["lead_time_days"]),
                "Defect Rate (%)": float(row["defect_rate_pct"]),
                "Reliability (%)": float(row["raw_reliability"]) * 100.0,
                "Region": str(row["region"]),
                "Payment Terms": f"Net {int(row['payment_terms_days'])} days",
                "Risk Flags": str(row["risk_flags_text"]),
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
                "WSM Score": "{:.2f}",
                "Total Cost ($)": "${:,.2f}",
                "Unit Price ($)": "${:,.2f}",
                "Defect Rate (%)": "{:.1f}%",
                "Reliability (%)": "{:.1f}%",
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
    breakdown_df = pd.DataFrame(rows)
    return breakdown_df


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


def render_recommendation_banner(result: WhatIfEvaluationResult) -> None:
    explanation = result.explanation
    notes_markdown = "\n".join(f"- {note}" for note in explanation.tradeoff_notes)
    message_lines = [f"**{explanation.headline}**", "", explanation.primary_reason]
    if notes_markdown:
        message_lines.extend(["", notes_markdown])
    message = "\n".join(message_lines)

    if explanation.recommended_status == STATUS_RECOMMENDED:
        st.success(message)
    elif explanation.recommended_status == STATUS_CAUTION:
        st.warning(message)
    else:
        st.error(message)

    if result.in_budget_alternative is not None:
        alt_name = str(result.in_budget_alternative["supplier_name"])
        alt_cost = float(result.in_budget_alternative["total_cost"])
        alt_score = float(result.in_budget_alternative["weighted_score"])
        alt_status = str(result.in_budget_alternative["compliance_status"])
        budget_limit = result.rules_config.budget_limit
        budget_label = f"${budget_limit:,.2f}" if budget_limit is not None else "budget"
        st.info(
            f"**Best In-Budget Alternative (within {budget_label}):** {alt_name} — "
            f"Total Cost **${alt_cost:,.2f}**, WSM Score **{alt_score:.2f}/100**, "
            f"Status **{alt_status}**."
        )


def render_kpi_cards(result: WhatIfEvaluationResult) -> None:
    col1, col2, col3, col4 = st.columns(4)
    recommended = result.recommended_supplier
    if recommended is not None:
        rec_name = str(recommended["supplier_name"])
        rec_status = str(recommended["compliance_status"])
        rec_cost = f"${float(recommended['total_cost']):,.2f}"
        rec_score = f"{float(recommended['weighted_score']):.2f} / 100"
        rank_delta = f"Rank #{int(recommended['rank'])}"
    else:
        rec_name = "None Compliant"
        rec_status = "All Rejected"
        rec_cost = "N/A"
        rec_score = "N/A"
        rank_delta = "Review constraints"

    counts = result.status_counts
    rec_count = counts.get(STATUS_RECOMMENDED, 0)
    caution_count = counts.get(STATUS_CAUTION, 0)
    rejected_count = counts.get(STATUS_REJECTED, 0)

    col1.metric("Recommended Supplier", rec_name, delta=rec_status)
    col2.metric("Estimated Total Cost", rec_cost, delta=rank_delta)
    col3.metric("WSM Score", rec_score)
    col4.metric(
        "Compliance Overview",
        f"{rec_count} Rec / {caution_count} Caution / {rejected_count} Rej",
    )
