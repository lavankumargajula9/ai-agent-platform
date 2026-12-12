"""Validate the synthetic CSV and aggregate clean rows without modifying input."""

import csv
import json
from collections import Counter, defaultdict
from datetime import date
from decimal import Decimal, InvalidOperation
from importlib.resources import files

REQUIRED = (
    "claim_id",
    "patient_id",
    "provider_npi",
    "cpt_code",
    "diagnosis_code",
    "payer_id",
    "service_date",
    "billed_amount",
)


def validate(row):
    # DictReader returns None for fields missing at the end of a short row.
    issues = [f"missing {key}" for key in REQUIRED if not (row.get(key) or "").strip()]
    if None in row:
        issues.append("unexpected fields")
    for key, length in (("provider_npi", 10), ("cpt_code", 5)):
        value = row.get(key, "")
        if value and (
            len(value) != length or not value.isascii() or not value.isdigit()
        ):
            issues.append(f"invalid {key}")
    if row.get("service_date"):
        try:
            if (
                date.fromisoformat(row["service_date"]).isoformat()
                != row["service_date"]
            ):
                issues.append("invalid service_date")
        except ValueError:
            issues.append("invalid service_date")
    if row.get("billed_amount"):
        try:
            amount = Decimal(row["billed_amount"])
            if (
                not amount.is_finite()
                or amount <= 0
                or amount > 999999999
                or amount.as_tuple().exponent < -2
            ):
                issues.append("invalid billed_amount")
        except InvalidOperation:
            issues.append("invalid billed_amount")
    return issues


def sample():
    with (
        files("seed_data").joinpath("sample_claims.csv").open(encoding="utf8") as source
    ):
        return list(csv.DictReader(source))


def summarize(rows):
    rows = list(rows)
    ids = Counter(row.get("claim_id") for row in rows)
    totals = defaultdict(Decimal)
    reasons = Counter()
    flagged = 0
    for row in rows:
        issues = validate(row)
        if ids[row.get("claim_id")] > 1:
            issues.append("duplicate claim_id")
        if issues:
            flagged += 1
            reasons.update(issues)
        else:
            totals[row["payer_id"]] += Decimal(row["billed_amount"])
    return {
        "rows": len(rows),
        "valid": len(rows) - flagged,
        "review": flagged,
        "reasons": dict(reasons),
        "billed_by_payer": {
            payer: f"{total:.2f}" for payer, total in sorted(totals.items())
        },
    }


if __name__ == "__main__":
    print(json.dumps(summarize(sample()), indent=2))
