import argparse

import pandas as pd

from src.data_management import get_supplier_candidates, list_products
from src.model_management import DEFAULT_WEIGHTS, score_supplier_candidates


def format_weights_summary(weights: dict[str, float]) -> str:
    return (
        f"Cost {weights['cost'] * 100:.0f}% | "
        f"Lead Time {weights['lead_time'] * 100:.0f}% | "
        f"Quality {weights['quality'] * 100:.0f}% | "
        f"Reliability {weights['reliability'] * 100:.0f}%"
    )


def format_comparison_table(ranked_candidates: pd.DataFrame) -> str:
    headers = [
        "Rank",
        "Supplier",
        "Total Cost ($)",
        "Lead Time (d)",
        "Defect (%)",
        "Reliability",
        "Cost Score",
        "Lead Score",
        "Quality Score",
        "Rel. Score",
        "WSM Score",
    ]
    rows: list[list[str]] = []
    for row in ranked_candidates.itertuples(index=False):
        rows.append(
            [
                str(row.rank),
                str(row.supplier_name),
                f"${row.total_cost:,.2f}",
                str(int(row.lead_time_days)),
                f"{row.defect_rate_pct:.1f}%",
                f"{row.raw_reliability * 100:.1f}%",
                f"{row.cost_score:.2f}",
                f"{row.lead_time_score:.2f}",
                f"{row.quality_score:.2f}",
                f"{row.reliability_score:.2f}",
                f"{row.weighted_score:.2f}",
            ]
        )

    widths = [
        max(len(header), *(len(record[index]) for record in rows))
        for index, header in enumerate(headers)
    ]
    right_aligned = {0, 2, 3, 4, 5, 6, 7, 8, 9, 10}

    def format_line(values: list[str]) -> str:
        cells = [
            value.rjust(widths[index]) if index in right_aligned else value.ljust(widths[index])
            for index, value in enumerate(values)
        ]
        return " | ".join(cells)

    separator = "-+-".join("-" * width for width in widths)
    lines = [format_line(headers), separator]
    lines.extend(format_line(record) for record in rows)
    return "\n".join(lines)


def build_argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Supplier Selection DSS"
    )
    parser.add_argument(
        "--product-id",
        type=str,
        default=None,
        help="Optional product ID to evaluate (defaults to all available products).",
    )
    parser.add_argument(
        "--quantity",
        type=int,
        default=100,
        help="Order quantity in units (default: 100).",
    )
    return parser


def run_cli(product_id: str | None, quantity: int) -> None:
    products = list_products()
    if product_id is not None:
        selected_products = products[products["product_id"] == product_id]
        if selected_products.empty:
            raise ValueError(f"Unknown product_id: {product_id}")
    else:
        selected_products = products

    print("Supplier Selection DSS")
    print(f"Order Quantity: {quantity} units")
    print(f"Active Weights: {format_weights_summary(DEFAULT_WEIGHTS)}")

    for product in selected_products.itertuples(index=False):
        candidates = get_supplier_candidates(str(product.product_id))
        ranked = score_supplier_candidates(
            candidates,
            quantity=quantity,
            weights=DEFAULT_WEIGHTS,
        )
        top_supplier = ranked.iloc[0]
        print()
        print(f"Product: {product.product_id} — {product.name} ({product.category})")
        print(format_comparison_table(ranked))
        print(
            f"Top Recommendation: {top_supplier['supplier_name']} "
            f"(WSM Score: {top_supplier['weighted_score']:.2f} / 100 | "
            f"Total Cost: ${top_supplier['total_cost']:,.2f} | "
            f"Lead Time: {int(top_supplier['lead_time_days'])} days | "
            f"Defect Rate: {top_supplier['defect_rate_pct']:.1f}%)"
        )


def main() -> None:
    parser = build_argument_parser()
    arguments = parser.parse_args()
    run_cli(product_id=arguments.product_id, quantity=arguments.quantity)


if __name__ == "__main__":
    main()
