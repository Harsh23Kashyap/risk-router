"""Independent reconstruction of every prospective input; no producer imports."""

import ast
import copy
import hashlib
import json
import math
from pathlib import Path

from scripts.oracle import METHODS, fingerprint


ROOT = Path(__file__).resolve().parents[1]
SOURCES = {
    "crc_math.py": "cc8cc3618986544248541e5b6163983c07dcfacd0430545aca38cbd44df09893",
    "data.py": "dcec9866073f2c944950eb2fe9f873d72a8b7469cda6a246f7850f90f80ce07a",
    "offline.py": "04cb7e446d6f2e42a21fd495c3d28f9c4b04aaafe6e357bbc154d5b63ac212fb",
    "rag_types.py": "26bcbe4adf444d42aa3019ed8b5b672ea8f4061eb1fea04945c21e8f9e100393",
    "online.py": "359e068a8eea404e07a90fb28f1f0f9ea5195b379f58764a36facb538ff92392",
}


def pairs(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError("Duplicate JSON key")
        result[key] = value
    return result


def reject(value):
    raise ValueError("Nonfinite JSON constant: " + value)


def read(path):
    return json.loads(
        Path(path).read_text(), object_pairs_hook=pairs, parse_constant=reject
    )


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def same(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is dict:
        assert set(actual) == set(expected)
        for key in expected:
            same(actual[key], expected[key])
    elif type(expected) is list:
        assert len(actual) == len(expected)
        for left, right in zip(actual, expected, strict=True):
            same(left, right)
    else:
        assert actual == expected


def pipeline():
    return {
        "backend": "authored-result-v1",
        "retriever": "authored-score-v1",
        "semantic_entropy": "authored-entropy-v1",
        "support": "authored-support-v1",
        "samples": 5,
    }


def base(identifier, cohort, bounds, channels, features, scores, snapshot):
    tiers = {}
    for index, name in enumerate(["cheap", "expensive"]):
        policy = {
            "method": "crag_unified_v2",
            "alpha": 0.3,
            "lambda_ret": 1.0,
            "lambda_se": 1.0,
            "w_agree": float(channels[0]),
            "w_sup": float(channels[1]),
            "se_quantile": 0.8,
            "se_scale": 1.0,
            "tau_unified": 0.25,
            "bound": bounds[index],
            "ret_lo": 0.0,
            "ret_hi": 1.0,
        }
        auxiliary = 0.1 if features == "present_low" else 0.9
        tiers[name] = {
            "artifact": {
                "schema": "risk-router/deployment-v1",
                "policy": policy,
                "pipeline": pipeline(),
            },
            "trusted": {
                "requested_alpha": 0.3,
                "policy_sha256": fingerprint(policy),
                "pipeline": pipeline(),
            },
            "runtime": {
                "retrieval": 0.1 if scores[index] == "reject" else 0.9,
                "entropy": 0.9 if scores[index] == "reject" else 0.1,
                "se_valid": int(scores[index] != "invalid_se"),
                "agreement": None
                if features in ["both_missing", "agreement_missing"]
                else auxiliary,
                "support": None
                if features in ["both_missing", "support_missing"]
                else auxiliary,
                "pipeline": pipeline(),
            },
        }
    if snapshot in ["cheap_pipeline", "expensive_pipeline"]:
        tiers[snapshot.split("_", 1)[0]]["runtime"]["pipeline"]["backend"] = (
            "authored-result-v2"
        )
    if snapshot in ["cheap_policy", "expensive_policy"]:
        tiers[snapshot.split("_", 1)[0]]["artifact"]["policy"]["tau_unified"] = 0.3
    return {
        "id": identifier,
        "cohort": cohort,
        "factors": {
            "bounds": list(bounds),
            "channels": list(channels),
            "features": features,
            "scores": list(scores),
            "snapshot": snapshot,
        },
        "tiers": tiers,
    }


def reconstruct():
    bounds = [[0.2, 0.2], [0.4, 0.2], [0.2, 0.4], [0.3, 0.3], [0.4, 0.4]]
    channels = [[0, 0], [1, 0], [0, 1], [1, 1]]
    features = [
        "present_good",
        "present_low",
        "both_missing",
        "agreement_missing",
        "support_missing",
    ]
    scores = [
        ["pass", "pass"],
        ["reject", "pass"],
        ["reject", "reject"],
        ["invalid_se", "pass"],
        ["reject", "invalid_se"],
    ]
    snapshots = [
        "matching",
        "cheap_pipeline",
        "expensive_pipeline",
        "cheap_policy",
        "expensive_policy",
    ]
    rows = []
    for number in range(2500):
        remaining, snapshot = divmod(number, 5)
        remaining, score = divmod(remaining, 5)
        remaining, feature = divmod(remaining, 5)
        bound, channel = divmod(remaining, 4)
        rows.append(
            base(
                f"M{number:04d}",
                "main_product",
                bounds[bound],
                channels[channel],
                features[feature],
                scores[score],
                snapshots[snapshot],
            )
        )
    mutations = [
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
    for number in range(72):
        remaining, mutation = divmod(number, 9)
        side, channel = divmod(remaining, 4)
        name, operation = ["cheap", "expensive"][side], mutations[mutation]
        row = base(
            f"S{number:03d}",
            "schema_boundary",
            bounds[0],
            channels[channel],
            features[0],
            scores[0],
            snapshots[0],
        )
        row["factors"]["schema_mutation"] = [name, operation]
        policy = row["tiers"][name]["artifact"]["policy"]
        if operation == "missing_bound":
            policy.pop("bound")
        elif operation == "unknown_field":
            policy["unknown"] = 1
        elif operation == "unknown_method":
            policy["method"] = "unsupported-version"
        elif operation == "zero_scale":
            policy["se_scale"] = 0.0
        else:
            policy["bound"] = {
                "negative_bound": -0.1,
                "boolean_bound": True,
                "string_bound": "0.2",
                "null_bound": None,
                "nan_string_bound": "NaN",
            }[operation]
        rows.append(row)
    mutations = [
        "retrieval_high",
        "retrieval_low",
        "agreement_high",
        "agreement_low",
        "support_high",
        "support_low",
        "negative_se",
        "invalid_se_flag",
    ]
    for number in range(64):
        remaining, mutation = divmod(number, 8)
        side, channel = divmod(remaining, 4)
        name, operation = ["cheap", "expensive"][side], mutations[mutation]
        row = base(
            f"R{number:03d}",
            "runtime_boundary",
            bounds[0],
            channels[channel],
            features[0],
            scores[0],
            snapshots[0],
        )
        row["factors"]["runtime_mutation"] = [name, operation]
        runtime = row["tiers"][name]["runtime"]
        if operation == "negative_se":
            runtime["entropy"] = -1.0
        elif operation == "invalid_se_flag":
            runtime["se_valid"] = 0
        else:
            key, level = operation.split("_", 1)
            runtime[key] = 2.0 if level == "high" else -1.0
        rows.append(row)
    return rows


def direct_calibration():
    families = [
        ("small_zero", [[0.0] for _ in range(8)], 0.01),
        ("large_zero", [[0.0] * 3 for _ in range(100)], 0.3),
        ("all_one", [[1.0] * 3 for _ in range(100)], 0.3),
        ("mixed", [[0.0, float(i % 2), 1.0] for i in range(100)], 0.3),
        ("equal_columns", [[float(i % 2)] * 2 for i in range(200)], 0.8),
    ]
    radius = math.sqrt(math.log(2 / 0.05) / 200)
    for name, value in [
        ("bound_equal", radius),
        ("bound_below", math.nextafter(radius, -math.inf)),
        ("bound_above", math.nextafter(radius, math.inf)),
    ]:
        families.append((name, [[0.0] for _ in range(100)], value))
    result = []
    for name, loss, alpha in families:
        for direction, suffix in [(True, "increasing"), (False, "decreasing")]:
            result.append(
                {
                    "id": name + "/" + suffix,
                    "losses": copy.deepcopy(loss),
                    "alpha": alpha,
                    "B": 1.0,
                    "ship_increases_with_threshold": direction,
                }
            )
    return result


def policy_inputs():
    rows = []
    for family in ["all_valid", "mixed_failures", "invalid_se", "missing_retrieval"]:
        for a, s in [[0, 0], [1, 0], [0, 1], [1, 1]]:
            examples = []
            for i in range(100):
                r, g = (
                    int(family == "mixed_failures" and i % 4 == 0),
                    int(family == "mixed_failures" and i % 5 == 0),
                )
                examples.append(
                    {
                        "id": family + f"/{i:03d}",
                        "retrieval_score": None
                        if family == "missing_retrieval" and i % 10 == 0
                        else 0.25 + (i % 5) / 8,
                        "semantic_entropy": 0.125 + (i % 3) / 8,
                        "se_valid": int(family != "invalid_se"),
                        "se_n_clusters": 1,
                        "fail_ret": r,
                        "fail_gen": g,
                        "is_correct": int(r + g == 0),
                        "se_p_max_cluster": 0.5 + (i % 3) / 8,
                        "pred_answer_support": 0.5 + (i % 4) / 8,
                    }
                )
            rows.append(
                {
                    "id": family + f"/a{a}s{s}",
                    "examples": examples,
                    "parameters": {
                        "alpha": 0.3,
                        "lambda_ret": 1.0,
                        "lambda_se": 1.0,
                        "se_quantile": 0.8,
                        "w_agree": float(a),
                        "w_sup": float(s),
                    },
                    "null_numeric_encoding": "authored missing value decoded as float NaN only at the native calibration call",
                }
            )
    return rows


def native_manifest(root):
    expected = {}
    for name, bound in SOURCES.items():
        path = root / "sources/upstream/ur_rag" / name
        assert sha(path) == bound
        value = {"sha256": bound, "bytes": path.stat().st_size}
        if name != "online.py":
            value["execution"] = "unchanged complete module; no loader function called"
        else:
            wanted = {
                "_get_meta",
                "_safe_float",
                "_as_float_or_nan",
                "_to_public_optional",
                "_sanitize_retrieval_score",
                "_sanitize_semantic_entropy",
                "_se_is_valid_res",
                "_policy_expected_features",
                "_missing_feature_warnings",
                "_unified_risk_if_available",
                "CRAGUnifiedController",
            }
            nodes = [
                node
                for node in ast.parse(path.read_text()).body
                if getattr(node, "name", None) in wanted
            ]
            assert {node.name for node in nodes} == wanted
            value["selected_ast"] = {
                node.name: hashlib.sha256(
                    ast.dump(node, include_attributes=False).encode()
                ).hexdigest()
                for node in nodes
            }
        expected["ur_rag/" + name] = value
    assert (
        sha(root / "sources/upstream/LICENSE")
        == "505498e9779ce132109a13ebdba7db6ccfb67b5564de6da64053e7cb1751e62c"
    )
    return {
        "pin": "02148083f935639db78eca8449979ad0d82bb266",
        "files": expected,
        "omitted": ["package initializer", "heavy backend and verifier imports"],
    }


def inspect(root=ROOT):
    root = Path(root)
    cases = reconstruct()
    same(read(root / "inputs/cases.json"), cases)
    same(read(root / "inputs/calibration.json"), direct_calibration())
    same(read(root / "inputs/policy-calibration.json"), policy_inputs())
    same(read(root / "inputs/native-bodies.json"), native_manifest(root))
    same(
        read(root / "inputs/environment.json"),
        {"python": "3.11.14", "numpy": "2.4.6", "implementation": "cpython"},
    )
    same(
        read(root / "inputs/census.json"),
        {
            "state": "prospective; zero scored census cases",
            "cohorts": {
                "main_product": 2500,
                "schema_boundary": 72,
                "runtime_boundary": 64,
            },
            "cases": 2636,
            "methods": METHODS,
            "case_method_pairs": 28996,
            "calibration_fixtures": 16,
            "policy_calibration_fixtures": 16,
            "maximum_backend_calls": 57992,
            "model_forwards": 0,
        },
    )
    return {
        "passed": True,
        "cases": 2636,
        "methods": 11,
        "calibration_inputs": 32,
        "source_bodies": 5,
        "scored_cases": 0,
    }


if __name__ == "__main__":
    print(json.dumps(inspect(), indent=2))
