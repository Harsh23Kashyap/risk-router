"""An explicit operator contract, separate from the native risk calculation."""

from src.evidence import digest, finite


POLICY_KEYS = {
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
PIPELINE_KEYS = {"backend", "retriever", "semantic_entropy", "support", "samples"}
MASKS = {
    "schema_only": (),
    "bound_only": ("bound",),
    "features_only": ("features",),
    "snapshot_only": ("snapshot",),
    "bound_features": ("bound", "features"),
    "bound_snapshot": ("bound", "snapshot"),
    "features_snapshot": ("features", "snapshot"),
    "contract": ("bound", "features", "snapshot"),
}
METHODS = ["native", "warnings_only", *MASKS, "strict_manifest"]


def schema_errors(artifact):
    if type(artifact) is not dict or set(artifact) != {"schema", "policy", "pipeline"}:
        return ["artifact_schema"]
    if artifact["schema"] != "risk-router/deployment-v1":
        return ["artifact_version"]
    policy, pipeline = artifact["policy"], artifact["pipeline"]
    if type(policy) is not dict or set(policy) != POLICY_KEYS:
        return ["policy_schema"]
    if policy["method"] != "crag_unified_v2":
        return ["policy_version"]
    if any(not finite(policy[key]) for key in POLICY_KEYS - {"method"}):
        return ["policy_numeric_type"]
    if not (
        0 < policy["alpha"] <= 1
        and 0 <= policy["bound"] <= 1
        and all(
            0 <= policy[k] <= 1
            for k in ("lambda_ret", "lambda_se", "w_agree", "w_sup", "tau_unified")
        )
        and 0 < policy["se_quantile"] <= 1
        and policy["se_scale"] > 0
        and policy["ret_hi"] > policy["ret_lo"] + 1e-12
    ):
        return ["policy_numeric_domain"]
    if type(pipeline) is not dict or set(pipeline) != PIPELINE_KEYS:
        return ["pipeline_schema"]
    if any(
        type(pipeline[k]) is not str or not pipeline[k]
        for k in PIPELINE_KEYS - {"samples"}
    ):
        return ["pipeline_identity_type"]
    if type(pipeline["samples"]) is not int or pipeline["samples"] < 1:
        return ["pipeline_sample_count"]
    return []


def checks(artifact, trusted, runtime):
    errors = schema_errors(artifact)
    if errors:
        return {
            "schema": False,
            "bound": False,
            "features": False,
            "snapshot": False,
        }, errors
    policy = artifact["policy"]
    bound = (
        policy["alpha"] == trusted["requested_alpha"]
        and 0 <= policy["bound"] <= trusted["requested_alpha"]
    )
    features = all(
        policy[weight] == 0 or finite(runtime[field])
        for weight, field in (("w_agree", "agreement"), ("w_sup", "support"))
    )
    snapshot = (
        digest(artifact["policy"]) == trusted["policy_sha256"]
        and artifact["pipeline"] == trusted["pipeline"]
        and runtime["pipeline"] == trusted["pipeline"]
    )
    values = {
        "schema": True,
        "bound": bound,
        "features": features,
        "snapshot": snapshot,
    }
    return values, [
        name for name in ("bound", "features", "snapshot") if not values[name]
    ]


def allows(method, artifact, trusted, runtime):
    if method not in METHODS:
        raise ValueError("Unknown contract arm")
    values, reasons = checks(artifact, trusted, runtime)
    if method in ("native", "warnings_only"):
        return True, reasons
    if not values["schema"]:
        return False, reasons
    if method == "strict_manifest":
        # Conventional strict deployment: all declared inputs and snapshot fields must match.
        return all(values.values()), reasons
    enabled = ("schema", *MASKS[method])
    return all(values[key] for key in enabled), [
        name
        for name in reasons
        if name in enabled
        or name.endswith("schema")
        or name.startswith("policy_")
        or name.startswith("pipeline_")
    ]
