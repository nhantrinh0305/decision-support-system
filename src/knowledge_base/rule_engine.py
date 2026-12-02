from dataclasses import dataclass
import math

import pandas as pd

STATUS_RECOMMENDED: str = "Recommended"
STATUS_CAUTION: str = "Caution"
STATUS_REJECTED: str = "Rejected"

STATUS_PRECEDENCE: dict[str, int] = {
    STATUS_RECOMMENDED: 0,
    STATUS_CAUTION: 1,
    STATUS_REJECTED: 2,
}

FLAG_POOR_QUALITY_RISK: str = "Poor Quality Risk"
FLAG_LATE_DELIVERY_RISK: str = "Late Delivery Risk"
FLAG_OVER_BUDGET: str = "Over Budget"
FLAG_LOW_RELIABILITY_RISK: str = "Low Reliability Risk"

RULE_ID_QUALITY: str = "R1_QUALITY"
RULE_ID_LEAD_TIME: str = "R2_LEAD_TIME"
RULE_ID_BUDGET: str = "R3_BUDGET"
RULE_ID_RELIABILITY: str = "R4_RELIABILITY"

DEFAULT_MAX_DEFECT_RATE_PCT: float = 5.0
DEFAULT_MAX_ALLOWED_DAYS: int = 7
DEFAULT_MIN_RELIABILITY: float = 0.75
DEFAULT_STRICT_DEADLINE: bool = False

REQUIRED_SCREENING_COLUMNS: tuple[str, ...] = (
    "supplier_name",
    "total_cost",
    "lead_time_days",
    "defect_rate_pct",
    "raw_reliability",
    "weighted_score",
    "rank",
)


def _validate_non_bool_float(value: object, field_name: str) -> float:
    if isinstance(value, bool):
        raise ValueError(f"{field_name} must be numeric, got bool")
    try:
        numeric_value = float(value)
    except (TypeError, ValueError) as error:
        raise ValueError(f"{field_name} must be numeric") from error
    if not math.isfinite(numeric_value):
        raise ValueError(f"{field_name} must be finite")
    return numeric_value


def _validate_positive_int(value: object, field_name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValueError(f"{field_name} must be a positive integer, got {value}")
    return value


def _validate_required_columns(
    frame: pd.DataFrame,
    required_columns: tuple[str, ...],
) -> None:
    if frame.empty:
        raise ValueError("screened_candidates must not be empty")
    missing_columns = [column for column in required_columns if column not in frame.columns]
    if missing_columns:
        missing_list = ", ".join(missing_columns)
        raise ValueError(f"Missing required columns: {missing_list}")


@dataclass(frozen=True)
class ScreeningRulesConfig:
    max_defect_rate_pct: float = DEFAULT_MAX_DEFECT_RATE_PCT
    max_allowed_days: int | None = DEFAULT_MAX_ALLOWED_DAYS
    budget_limit: float | None = None
    min_reliability: float | None = DEFAULT_MIN_RELIABILITY
    strict_deadline: bool = DEFAULT_STRICT_DEADLINE

    def __post_init__(self) -> None:
        normalized_defect = _validate_non_bool_float(
            self.max_defect_rate_pct,
            "max_defect_rate_pct",
        )
        if normalized_defect < 0.0 or normalized_defect > 100.0:
            raise ValueError("max_defect_rate_pct must be between 0.0 and 100.0")
        object.__setattr__(self, "max_defect_rate_pct", normalized_defect)

        if self.max_allowed_days is not None:
            normalized_days = _validate_positive_int(
                self.max_allowed_days,
                "max_allowed_days",
            )
            object.__setattr__(self, "max_allowed_days", normalized_days)

        if self.budget_limit is not None:
            normalized_budget = _validate_non_bool_float(
                self.budget_limit,
                "budget_limit",
            )
            if normalized_budget <= 0.0:
                raise ValueError("budget_limit must be > 0.0")
            object.__setattr__(self, "budget_limit", normalized_budget)

        if self.min_reliability is not None:
            normalized_reliability = _validate_non_bool_float(
                self.min_reliability,
                "min_reliability",
            )
            if normalized_reliability < 0.0 or normalized_reliability > 1.0:
                raise ValueError("min_reliability must be between 0.0 and 1.0")
            object.__setattr__(self, "min_reliability", normalized_reliability)

        if not isinstance(self.strict_deadline, bool):
            raise ValueError("strict_deadline must be a bool")


@dataclass(frozen=True)
class RuleTrigger:
    rule_id: str
    flag: str
    severity: str
    reason: str


def evaluate_supplier_rules(
    defect_rate_pct: float,
    lead_time_days: int,
    total_cost: float,
    raw_reliability: float,
    config: ScreeningRulesConfig,
) -> list[RuleTrigger]:
    defect_value = _validate_non_bool_float(defect_rate_pct, "defect_rate_pct")
    lead_time_value = _validate_positive_int(int(lead_time_days), "lead_time_days") if not isinstance(lead_time_days, bool) and float(lead_time_days).is_integer() else _validate_positive_int(lead_time_days, "lead_time_days")
    cost_value = _validate_non_bool_float(total_cost, "total_cost")
    reliability_value = _validate_non_bool_float(raw_reliability, "raw_reliability")
    if reliability_value < 0.0 or reliability_value > 1.0:
        raise ValueError("raw_reliability must be between 0.0 and 1.0")

    triggers: list[RuleTrigger] = []

    if defect_value > config.max_defect_rate_pct:
        triggers.append(
            RuleTrigger(
                rule_id=RULE_ID_QUALITY,
                flag=FLAG_POOR_QUALITY_RISK,
                severity=STATUS_REJECTED,
                reason=(
                    f"Defect rate {defect_value:.1f}% exceeds "
                    f"{config.max_defect_rate_pct:.1f}% threshold"
                ),
            )
        )

    if config.max_allowed_days is not None and lead_time_value > config.max_allowed_days:
        severity = STATUS_REJECTED if config.strict_deadline else STATUS_CAUTION
        triggers.append(
            RuleTrigger(
                rule_id=RULE_ID_LEAD_TIME,
                flag=FLAG_LATE_DELIVERY_RISK,
                severity=severity,
                reason=(
                    f"Lead time {lead_time_value} days exceeds "
                    f"{config.max_allowed_days} days limit"
                ),
            )
        )

    if config.budget_limit is not None and cost_value > config.budget_limit:
        triggers.append(
            RuleTrigger(
                rule_id=RULE_ID_BUDGET,
                flag=FLAG_OVER_BUDGET,
                severity=STATUS_REJECTED,
                reason=(
                    f"Total cost ${cost_value:,.2f} exceeds "
                    f"${config.budget_limit:,.2f} budget cap"
                ),
            )
        )

    if config.min_reliability is not None and reliability_value < config.min_reliability:
        triggers.append(
            RuleTrigger(
                rule_id=RULE_ID_RELIABILITY,
                flag=FLAG_LOW_RELIABILITY_RISK,
                severity=STATUS_REJECTED,
                reason=(
                    f"Reliability {reliability_value * 100.0:.1f}% is below "
                    f"{config.min_reliability * 100.0:.1f}% threshold"
                ),
            )
        )

    return triggers


def resolve_compliance_status(triggers: list[RuleTrigger]) -> str:
    if not triggers:
        return STATUS_RECOMMENDED
    highest_trigger = max(triggers, key=lambda trigger: STATUS_PRECEDENCE[trigger.severity])
    return highest_trigger.severity


def screen_supplier_candidates(
    scored_candidates: pd.DataFrame,
    config: ScreeningRulesConfig | None = None,
) -> pd.DataFrame:
    if scored_candidates.empty:
        raise ValueError("scored_candidates must not be empty")
    missing_columns = [
        column
        for column in REQUIRED_SCREENING_COLUMNS
        if column not in scored_candidates.columns
    ]
    if missing_columns:
        missing_list = ", ".join(missing_columns)
        raise ValueError(f"Missing required columns: {missing_list}")

    active_config = ScreeningRulesConfig() if config is None else config
    screened = scored_candidates.copy()
    compliance_statuses: list[str] = []
    risk_flags_list: list[tuple[str, ...]] = []
    risk_flags_texts: list[str] = []
    rule_reasons_list: list[tuple[str, ...]] = []
    rule_reasons_texts: list[str] = []
    within_budget_flags: list[bool] = []
    is_compliant_flags: list[bool] = []

    for row in screened.itertuples(index=False):
        total_cost = float(row.total_cost)
        lead_time_days = int(row.lead_time_days)
        defect_rate_pct = float(row.defect_rate_pct)
        raw_reliability = float(row.raw_reliability)

        triggers = evaluate_supplier_rules(
            defect_rate_pct=defect_rate_pct,
            lead_time_days=lead_time_days,
            total_cost=total_cost,
            raw_reliability=raw_reliability,
            config=active_config,
        )
        status = resolve_compliance_status(triggers)
        flags = tuple(trigger.flag for trigger in triggers)
        reasons = tuple(trigger.reason for trigger in triggers)

        compliance_statuses.append(status)
        risk_flags_list.append(flags)
        risk_flags_texts.append(", ".join(flags) if flags else "None")
        rule_reasons_list.append(reasons)
        rule_reasons_texts.append(
            "; ".join(reasons) if reasons else "All screening rules passed"
        )
        within_budget_flags.append(
            True
            if active_config.budget_limit is None
            else total_cost <= active_config.budget_limit
        )
        is_compliant_flags.append(status != STATUS_REJECTED)

    screened["compliance_status"] = pd.Series(
        compliance_statuses,
        index=screened.index,
        dtype="object",
    )
    screened["risk_flags"] = pd.Series(
        risk_flags_list,
        index=screened.index,
        dtype="object",
    )
    screened["risk_flags_text"] = pd.Series(
        risk_flags_texts,
        index=screened.index,
        dtype="object",
    )
    screened["rule_reasons"] = pd.Series(
        rule_reasons_list,
        index=screened.index,
        dtype="object",
    )
    screened["rule_reasons_text"] = pd.Series(
        rule_reasons_texts,
        index=screened.index,
        dtype="object",
    )
    screened["within_budget"] = pd.Series(
        within_budget_flags,
        index=screened.index,
        dtype="bool",
    )
    screened["is_compliant"] = pd.Series(
        is_compliant_flags,
        index=screened.index,
        dtype="bool",
    )

    return screened


def _select_best_compliant_row(candidates: pd.DataFrame) -> dict[str, object] | None:
    compliant = candidates[candidates["compliance_status"] != STATUS_REJECTED]
    if compliant.empty:
        return None
    records = compliant.to_dict(orient="records")
    best_record = min(
        records,
        key=lambda record: (
            STATUS_PRECEDENCE[str(record["compliance_status"])],
            int(record["rank"]),
        ),
    )
    return dict(best_record)


def select_recommended_supplier(
    screened_candidates: pd.DataFrame,
) -> dict[str, object] | None:
    _validate_required_columns(screened_candidates, ("compliance_status", "rank"))
    return _select_best_compliant_row(screened_candidates)


def find_best_in_budget_alternative(
    screened_candidates: pd.DataFrame,
    budget_limit: float | None,
) -> dict[str, object] | None:
    _validate_required_columns(
        screened_candidates,
        ("compliance_status", "rank", "total_cost"),
    )
    if budget_limit is None:
        return None
    normalized_budget = _validate_non_bool_float(budget_limit, "budget_limit")
    if normalized_budget <= 0.0:
        raise ValueError("budget_limit must be > 0.0")
    in_budget = screened_candidates[
        (screened_candidates["total_cost"].astype(float) <= normalized_budget)
        & (screened_candidates["compliance_status"] != STATUS_REJECTED)
    ]
    return _select_best_compliant_row(in_budget)
