"""Independent scalar contract and routing specification; no production imports."""

import hashlib
import json
import math


METHODS = [
    "native",
    "warnings_only",
    "schema_only",
    "bound_only",
    "features_only",
    "snapshot_only",
    "bound_features",
    "bound_snapshot",
    "features_snapshot",
    "contract",
    "strict_manifest",
]
REQUIRED = {
    "method",
    "alpha",
    "lambda_ret",
    "lambda_se",
    "w_agree",
    "w_sup",
    "se_quantile",
    "se_scale",
    "tau_unified",
    "bound",
    "ret_lo",
    "ret_hi",
}


def real(value):
    return type(value) in (int, float) and math.isfinite(value)


def fingerprint(value):
    text = json.dumps(value, separators=(",", ":"), sort_keys=True, allow_nan=False)
    return hashlib.sha256(text.encode()).hexdigest()


def schema(value):
    if type(value) is not dict or set(value) != {"schema", "policy", "pipeline"}:
        return "artifact_schema"
    if value["schema"] != "risk-router/deployment-v1":
        return "artifact_version"
    policy = value["policy"]
    if type(policy) is not dict or set(policy) != REQUIRED:
        return "policy_schema"
    if policy["method"] != "crag_unified_v2":
        return "policy_version"
    for key in REQUIRED - {"method"}:
        if not real(policy[key]):
            return "policy_numeric_type"
    if (
        policy["alpha"] <= 0
        or policy["alpha"] > 1
        or policy["bound"] < 0
        or policy["bound"] > 1
    ):
        return "policy_numeric_domain"
    if any(
        policy[k] < 0 or policy[k] > 1
        for k in ["lambda_ret", "lambda_se", "w_agree", "w_sup", "tau_unified"]
    ):
        return "policy_numeric_domain"
    if (
        not 0 < policy["se_quantile"] <= 1
        or policy["se_scale"] <= 0
        or policy["ret_hi"] <= policy["ret_lo"] + 1e-12
    ):
        return "policy_numeric_domain"
    pipeline = value["pipeline"]
    if type(pipeline) is not dict or set(pipeline) != {
        "backend",
        "retriever",
        "semantic_entropy",
        "support",
        "samples",
    }:
        return "pipeline_schema"
    if any(
        type(pipeline[k]) is not str or len(pipeline[k]) == 0
        for k in ["backend", "retriever", "semantic_entropy", "support"]
    ):
        return "pipeline_identity_type"
    if type(pipeline["samples"]) is not int or pipeline["samples"] <= 0:
        return "pipeline_sample_count"
    return None


def conditions(tier):
    artifact, trusted, runtime = tier["artifact"], tier["trusted"], tier["runtime"]
    error = schema(artifact)
    if error is not None:
        return {"schema": False, "bound": False, "features": False, "snapshot": False}
    p = artifact["policy"]
    return {
        "schema": True,
        "bound": 0 <= p["bound"] <= trusted["requested_alpha"]
        and p["alpha"] == trusted["requested_alpha"],
        "features": (p["w_agree"] == 0 or real(runtime["agreement"]))
        and (p["w_sup"] == 0 or real(runtime["support"])),
        "snapshot": fingerprint(p) == trusted["policy_sha256"]
        and artifact["pipeline"] == trusted["pipeline"]
        and runtime["pipeline"] == trusted["pipeline"],
    }


def parsed_policy(raw):
    """The native loader's scalar conversions, including its documented defaults."""
    try:
        if raw.get("method", "crag_unified") not in (
            "crag_unified",
            "crag_unified_v1",
            "crag_unified_v2",
        ):
            return None
        required = [
            "alpha",
            "lambda_ret",
            "lambda_se",
            "se_quantile",
            "se_scale",
            "tau_unified",
        ]
        result = {key: float(raw[key]) for key in required}
        result.update(
            {
                key: float(raw.get(key, default))
                for key, default in [
                    ("w_agree", 0),
                    ("w_sup", 0),
                    ("bound", 0),
                    ("ret_lo", 0),
                    ("ret_hi", 1),
                ]
            }
        )
        return result
    except (ValueError, TypeError, KeyError, OverflowError):
        return None


def risk(policy, runtime):
    retrieval = float(runtime["retrieval"])
    entropy = float(runtime["entropy"])
    denominator = policy["ret_hi"] - policy["ret_lo"]
    normalized = (
        retrieval
        if not math.isfinite(denominator) or denominator <= 1e-12
        else (retrieval - policy["ret_lo"]) / denominator
    )
    normalized = min(1.0, max(0.0, normalized))
    se_scale = policy["se_scale"] if policy["se_scale"] > 0 else 1.0
    se_risk = (
        1.0
        if not math.isfinite(entropy) or entropy < 0
        else min(1.0, entropy / se_scale)
    )
    channels = []
    for name, weight in (("agreement", "w_agree"), ("support", "w_sup")):
        value = runtime[name]
        component = 0.0 if value is None else 1 - min(1.0, max(0.0, float(value)))
        channels.append(policy[weight] * component)
    return max(
        policy["lambda_ret"] * (1 - normalized),
        policy["lambda_se"] * se_risk,
        *channels,
    )


def native_passes(tier):
    policy = parsed_policy(tier["artifact"]["policy"])
    runtime = tier["runtime"]
    return bool(
        policy is not None
        and runtime["se_valid"] == 1
        and real(runtime["entropy"])
        and runtime["entropy"] >= 0
        and risk(policy, runtime) <= policy["tau_unified"]
    )


def admitted(tier, method):
    if method in ("native", "warnings_only"):
        return True
    values = conditions(tier)
    if method in ("contract", "strict_manifest"):
        return all(values.values())
    names = {
        "schema_only": [],
        "bound_only": ["bound"],
        "features_only": ["features"],
        "snapshot_only": ["snapshot"],
        "bound_features": ["bound", "features"],
        "bound_snapshot": ["bound", "snapshot"],
        "features_snapshot": ["features", "snapshot"],
    }[method]
    return values["schema"] and all(values[name] for name in names)


def expected(case, method):
    assert method in METHODS
    accepted = {
        name: native_passes(tier) and admitted(tier, method)
        for name, tier in case["tiers"].items()
    }
    chosen = (
        "cheap"
        if accepted["cheap"]
        else "expensive"
        if accepted["expensive"]
        else "abstain"
    )
    full = {
        name: native_passes(tier) and all(conditions(tier).values())
        for name, tier in case["tiers"].items()
    }
    reference = (
        "cheap" if full["cheap"] else "expensive" if full["expensive"] else "abstain"
    )
    return {
        "tier": chosen,
        "escalated": chosen != "cheap",
        "cost": {
            "cheap_backend_calls": 1,
            "expensive_backend_calls": int(chosen != "cheap"),
            "support_calls": 1 + int(chosen != "cheap"),
            "model_forwards": 0,
        },
        "reference_tier": reference,
        "forbidden_shipment": chosen != "abstain" and not full[chosen],
        "lost_admissible_shipment": any(full.values())
        and (chosen == "abstain" or not full[chosen]),
        "correct_route": chosen == reference,
    }


def calibration(fixture):
    losses, alpha, cap = fixture["losses"], fixture["alpha"], fixture["B"]
    assert (
        losses
        and losses[0]
        and real(alpha)
        and 0 < alpha <= 1
        and real(cap)
        and cap > 0
    )
    width = len(losses[0])
    assert all(
        len(row) == width and all(real(v) and 0 <= v <= cap + 1e-12 for v in row)
        for row in losses
    )
    radius = cap * math.sqrt(math.log(2 * width / 0.05) / (2 * len(losses)))
    upper = [
        min(cap, math.fsum(row[j] for row in losses) / len(losses) + radius)
        for j in range(width)
    ]
    valid = [j for j, bound in enumerate(upper) if bound <= alpha]
    increasing = fixture["ship_increases_with_threshold"]
    index = (
        (valid[-1] if increasing else valid[0])
        if valid
        else (0 if increasing else width - 1)
    )
    return {
        "index": index,
        "bound": upper[index],
        "feasible": bool(valid),
        "all_bounds": upper,
    }


def quantile(values, probability):
    ordered = sorted(values)
    position = (len(ordered) - 1) * probability
    lower = math.floor(position)
    upper = math.ceil(position)
    return ordered[lower] + (ordered[upper] - ordered[lower]) * (position - lower)


def policy_calibration(fixture):
    """Scalar reconstruction of the native unified calibration body's used path."""
    rows, parameters = fixture["examples"], fixture["parameters"]
    retrieval = [row["retrieval_score"] for row in rows]
    available = [value for value in retrieval if real(value)]
    if not available:
        raise ValueError("No finite retrieval calibration value")
    floor = min(available) - 1.0
    bad = [not real(value) for value in retrieval]
    retrieval = [
        floor if missing else value
        for value, missing in zip(retrieval, bad, strict=True)
    ]
    low, high = quantile(retrieval, 0.05), quantile(retrieval, 0.95)
    if high <= low + 1e-12:
        low, high = 0.0, 1.0
    entropy_values = [
        row["semantic_entropy"]
        for row in rows
        if row["se_valid"] == 1
        and row["se_n_clusters"] != 0
        and real(row["semantic_entropy"])
        and 0 <= row["semantic_entropy"] < 1e6 - 1e-6
    ]
    scale = (
        quantile(entropy_values, parameters["se_quantile"]) if entropy_values else 1.0
    )
    if not real(scale) or scale <= 0:
        average = (
            math.fsum(entropy_values) / len(entropy_values) if entropy_values else 0
        )
        scale = average if real(average) and average > 0 else 1.0
    risks, fail = [], []
    for row, retrieval_value, missing in zip(rows, retrieval, bad, strict=True):
        r = min(1.0, max(0.0, (retrieval_value - low) / (high - low)))
        entropy = row["semantic_entropy"]
        se_risk = min(1.0, entropy / scale) if real(entropy) and entropy >= 0 else 1.0
        agreement = row["se_p_max_cluster"]
        support = row["pred_answer_support"]
        a = 1 - min(1.0, max(0.0, agreement)) if real(agreement) else 0.0
        s = 1 - min(1.0, max(0.0, support)) if real(support) else 0.0
        risks.append(
            max(
                parameters["lambda_ret"] * (1 - r),
                parameters["lambda_se"] * se_risk,
                parameters["w_agree"] * a,
                parameters["w_sup"] * s,
            )
        )
        fail.append(int(missing or row["fail_ret"] == 1 or row["fail_gen"] == 1))
    grid = sorted(set(risks))
    losses = [
        [float(failed == 1 and value <= threshold) for threshold in grid]
        for value, failed in zip(risks, fail, strict=True)
    ]
    crc = calibration(
        {
            "losses": losses,
            "alpha": parameters["alpha"],
            "B": 1.0,
            "ship_increases_with_threshold": True,
        }
    )
    policy = {
        "method": "crag_unified_v2",
        **parameters,
        "se_scale": scale,
        "tau_unified": grid[crc["index"]],
        "bound": crc["bound"],
        "ret_lo": low,
        "ret_hi": high,
    }
    return {
        "policy": policy,
        "grid": grid,
        "index": crc["index"],
        "risks": risks,
        "losses": losses,
    }
