"""Declared finite products; all features and policy metadata are authored."""

import copy
import itertools
import math

from src.evidence import digest


PIPELINE = {
    "backend": "authored-result-v1",
    "retriever": "authored-score-v1",
    "semantic_entropy": "authored-entropy-v1",
    "support": "authored-support-v1",
    "samples": 5,
}
BOUNDS = [(0.2, 0.2), (0.4, 0.2), (0.2, 0.4), (0.3, 0.3), (0.4, 0.4)]
CHANNELS = [(0, 0), (1, 0), (0, 1), (1, 1)]
FEATURES = [
    "present_good",
    "present_low",
    "both_missing",
    "agreement_missing",
    "support_missing",
]
SCORES = [
    ("pass", "pass"),
    ("reject", "pass"),
    ("reject", "reject"),
    ("invalid_se", "pass"),
    ("reject", "invalid_se"),
]
SNAPSHOTS = [
    "matching",
    "cheap_pipeline",
    "expensive_pipeline",
    "cheap_policy",
    "expensive_policy",
]
SCHEMA = [
    "missing_bound",
    "negative_bound",
    "boolean_bound",
    "string_bound",
    "unknown_field",
    "unknown_method",
    "null_bound",
    "zero_scale",
    "nan_string_bound",
]
RANGES = [
    "retrieval_high",
    "retrieval_low",
    "agreement_high",
    "agreement_low",
    "support_high",
    "support_low",
    "negative_se",
    "invalid_se_flag",
]


def artifact(bound, channels):
    return {
        "schema": "risk-router/deployment-v1",
        "pipeline": copy.deepcopy(PIPELINE),
        "policy": {
            "method": "crag_unified_v2",
            "alpha": 0.3,
            "lambda_ret": 1.0,
            "lambda_se": 1.0,
            "w_agree": float(channels[0]),
            "w_sup": float(channels[1]),
            "se_quantile": 0.8,
            "se_scale": 1.0,
            "tau_unified": 0.25,
            "bound": bound,
            "ret_lo": 0.0,
            "ret_hi": 1.0,
        },
    }


def tier(bound, channels, feature, score):
    saved = artifact(bound, channels)
    agreement = (
        None
        if feature in ("both_missing", "agreement_missing")
        else 0.1
        if feature == "present_low"
        else 0.9
    )
    support = (
        None
        if feature in ("both_missing", "support_missing")
        else 0.1
        if feature == "present_low"
        else 0.9
    )
    return {
        "artifact": saved,
        "trusted": {
            "requested_alpha": 0.3,
            "pipeline": copy.deepcopy(PIPELINE),
            "policy_sha256": digest(saved["policy"]),
        },
        "runtime": {
            "retrieval": 0.1 if score == "reject" else 0.9,
            "entropy": 0.9 if score == "reject" else 0.1,
            "se_valid": 0 if score == "invalid_se" else 1,
            "agreement": agreement,
            "support": support,
            "pipeline": copy.deepcopy(PIPELINE),
        },
    }


def make_case(identifier, cohort, bounds, channels, feature, scores, snapshot):
    row = {
        "id": identifier,
        "cohort": cohort,
        "factors": {
            "bounds": list(bounds),
            "channels": list(channels),
            "features": feature,
            "scores": list(scores),
            "snapshot": snapshot,
        },
        "tiers": {
            name: tier(bound, channels, feature, score)
            for name, bound, score in zip(
                ("cheap", "expensive"), bounds, scores, strict=True
            )
        },
    }
    if snapshot != "matching":
        name, field = snapshot.rsplit("_", 1)
        selected = row["tiers"][name]
        if field == "pipeline":
            selected["runtime"]["pipeline"]["backend"] = "authored-result-v2"
        else:
            selected["artifact"]["policy"]["tau_unified"] = 0.3
    return row


def census():
    rows = []
    for values in itertools.product(BOUNDS, CHANNELS, FEATURES, SCORES, SNAPSHOTS):
        rows.append(make_case(f"M{len(rows):04d}", "main_product", *values))
    for index, (side, channels, mutation) in enumerate(
        itertools.product(("cheap", "expensive"), CHANNELS, SCHEMA)
    ):
        row = make_case(
            f"S{index:03d}",
            "schema_boundary",
            (0.2, 0.2),
            channels,
            "present_good",
            ("pass", "pass"),
            "matching",
        )
        row["factors"]["schema_mutation"] = [side, mutation]
        value = row["tiers"][side]["artifact"]["policy"]
        if mutation == "missing_bound":
            del value["bound"]
        elif mutation == "unknown_field":
            value["unknown"] = 1
        elif mutation == "unknown_method":
            value["method"] = "unsupported-version"
        elif mutation == "zero_scale":
            value["se_scale"] = 0.0
        else:
            value["bound"] = {
                "negative_bound": -0.1,
                "boolean_bound": True,
                "string_bound": "0.2",
                "null_bound": None,
                "nan_string_bound": "NaN",
            }[mutation]
        rows.append(row)
    for index, (side, channels, mutation) in enumerate(
        itertools.product(("cheap", "expensive"), CHANNELS, RANGES)
    ):
        row = make_case(
            f"R{index:03d}",
            "runtime_boundary",
            (0.2, 0.2),
            channels,
            "present_good",
            ("pass", "pass"),
            "matching",
        )
        row["factors"]["runtime_mutation"] = [side, mutation]
        values = row["tiers"][side]["runtime"]
        field, direction = mutation.rsplit("_", 1)
        if mutation == "negative_se":
            values["entropy"] = -1.0
        elif mutation == "invalid_se_flag":
            values["se_valid"] = 0
        else:
            values[field] = 2.0 if direction == "high" else -1.0
        rows.append(row)
    assert len(rows) == 2636 and len({r["id"] for r in rows}) == 2636
    return rows


def calibration_fixtures():
    base = [
        ("small_zero", [[0.0]] * 8, 0.01),
        ("large_zero", [[0.0, 0.0, 0.0]] * 100, 0.3),
        ("all_one", [[1.0, 1.0, 1.0]] * 100, 0.3),
        ("mixed", [[0.0, 0.0, 1.0], [0.0, 1.0, 1.0]] * 50, 0.3),
        ("equal_columns", [[0.0, 0.0], [1.0, 1.0]] * 100, 0.8),
    ]
    radius = math.sqrt(math.log(2 / 0.05) / 200)
    for name, alpha in (
        ("bound_equal", radius),
        ("bound_below", math.nextafter(radius, -math.inf)),
        ("bound_above", math.nextafter(radius, math.inf)),
    ):
        base.append((name, [[0.0]] * 100, alpha))
    return [
        {
            "id": name + ("/increasing" if increasing else "/decreasing"),
            "losses": losses,
            "alpha": alpha,
            "B": 1.0,
            "ship_increases_with_threshold": increasing,
        }
        for name, losses, alpha in base
        for increasing in (True, False)
    ]


def policy_fixtures():
    rows = []
    for family, channels in itertools.product(
        ("all_valid", "mixed_failures", "invalid_se", "missing_retrieval"), CHANNELS
    ):
        examples = []
        for index in range(100):
            fail_ret = int(family == "mixed_failures" and index % 4 == 0)
            fail_gen = int(family == "mixed_failures" and index % 5 == 0)
            examples.append(
                {
                    "id": f"{family}/{index:03d}",
                    "retrieval_score": None
                    if family == "missing_retrieval" and index % 10 == 0
                    else 0.25 + (index % 5) / 8,
                    "semantic_entropy": 0.125 + (index % 3) / 8,
                    "se_valid": 0 if family == "invalid_se" else 1,
                    "se_n_clusters": 1,
                    "fail_ret": fail_ret,
                    "fail_gen": fail_gen,
                    "is_correct": int(not (fail_ret or fail_gen)),
                    "se_p_max_cluster": 0.5 + (index % 3) / 8,
                    "pred_answer_support": 0.5 + (index % 4) / 8,
                }
            )
        rows.append(
            {
                "id": family + f"/a{channels[0]}s{channels[1]}",
                "examples": examples,
                "parameters": {
                    "alpha": 0.3,
                    "lambda_ret": 1.0,
                    "lambda_se": 1.0,
                    "se_quantile": 0.8,
                    "w_agree": float(channels[0]),
                    "w_sup": float(channels[1]),
                },
                "null_numeric_encoding": "authored missing value decoded as float NaN only at the native calibration call",
            }
        )
    return rows
