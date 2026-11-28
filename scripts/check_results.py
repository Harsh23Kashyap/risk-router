"""Independent receipt, scalar and endpoint checks; no producer imports."""

import json
import math
from pathlib import Path
import subprocess

from scripts import oracle
from scripts.check_inputs import inspect, pairs, read, reject, same, sha


ROOT = Path(__file__).resolve().parents[1]
CALLS = {"controller_infer": 1, "grid_crc": 0, "policy_calibration": 0}


def near(actual, expected):
    if expected is None or type(expected) is str:
        return type(actual) is type(expected) and actual == expected
    return (
        type(actual) in (int, float)
        and math.isfinite(actual)
        and abs(actual - expected) <= 1e-12 + 1e-12 * abs(expected)
    )


def timing(value):
    assert type(value) in (int, float) and math.isfinite(value) and value >= 0


def native_loaded(tier, method):
    return oracle.parsed_policy(tier["artifact"]["policy"]) is not None and (
        method in ("native", "warnings_only") or oracle.schema(tier["artifact"]) is None
    )


def contract_event(tier, method):
    problem = oracle.schema(tier["artifact"])
    if not native_loaded(tier, method):
        return False, [problem] if problem else ["native_artifact_rejected"], True
    values = oracle.conditions(tier)
    reasons = (
        [key for key in ("bound", "features", "snapshot") if not values[key]]
        if problem is None
        else [problem]
    )
    if method in ("native", "warnings_only"):
        return True, reasons, False
    names = {
        "schema_only": [],
        "bound_only": ["bound"],
        "features_only": ["features"],
        "snapshot_only": ["snapshot"],
        "bound_features": ["bound", "features"],
        "bound_snapshot": ["bound", "snapshot"],
        "features_snapshot": ["features", "snapshot"],
        "contract": ["bound", "features", "snapshot"],
        "strict_manifest": ["bound", "features", "snapshot"],
    }[method]
    return (
        oracle.admitted(tier, method),
        [key for key in reasons if key in names],
        False,
    )


def parser_error(tier, method):
    if (
        method not in ("native", "warnings_only")
        and oracle.schema(tier["artifact"]) is not None
    ):
        return None
    raw = tier["artifact"]["policy"]
    try:
        if raw.get("method", "crag_unified") not in (
            "crag_unified",
            "crag_unified_v1",
            "crag_unified_v2",
        ):
            raise ValueError(f"Not a CRAG unified policy dict: {raw.get('method')}")
        for key in [
            "alpha",
            "lambda_ret",
            "lambda_se",
            "se_quantile",
            "se_scale",
            "tau_unified",
        ]:
            float(raw[key])
        for key, default in [
            ("w_agree", 0),
            ("w_sup", 0),
            ("bound", 0),
            ("ret_lo", 0),
            ("ret_hi", 1),
        ]:
            float(raw.get(key, default))
    except (KeyError, TypeError, ValueError, OverflowError) as error:
        return {"type": type(error).__name__, "message": str(error)}
    return None


def check_result(case, method, result):
    same(
        set(result),
        {
            "id",
            "method",
            "tier",
            "escalated",
            "answer",
            "events",
            "warnings",
            "native_scores",
            "native_debug",
            "artifact_errors",
            "cost",
        },
    )
    same(result["id"], case["id"])
    same(result["method"], method)
    assert result["tier"] in ("cheap", "expensive", "abstain")
    visited = ["cheap"] + (["expensive"] if result["tier"] != "cheap" else [])
    same(result["escalated"], len(visited) == 2)
    same(
        result["answer"],
        None
        if result["tier"] == "abstain"
        else "Authored " + result["tier"] + " response",
    )
    same(
        result["cost"],
        {
            "cheap_backend_calls": 1,
            "expensive_backend_calls": len(visited) - 1,
            "support_calls": len(visited),
            "model_forwards": 0,
        },
    )
    same(
        result["artifact_errors"],
        {name: parser_error(tier, method) for name, tier in case["tiers"].items()},
    )
    events = result["events"]
    same(events[0], {"event": "controller_started"})
    position = 1
    warnings = []
    debug = {}
    for name in visited:
        tier = case["tiers"][name]
        runtime = tier["runtime"]
        same(
            events[position],
            {
                "event": "backend",
                "tier": name,
                "query": "Authored deployment-contract query",
            },
        )
        same(events[position + 1], {"event": "support", "tier": name})
        position += 2
        se_ok = (
            runtime["se_valid"] == 1
            and oracle.real(runtime["entropy"])
            and runtime["entropy"] >= 0
        )
        if se_ok:
            allowed, reasons, rejected = contract_event(tier, method)
            event = {
                "event": "contract",
                "tier": name,
                "allowed": allowed,
                "reasons": reasons,
            }
            if rejected:
                event["parse_error"] = parser_error(tier, method)
            same(events[position], event)
            position += 1
        policy = (
            oracle.parsed_policy(tier["artifact"]["policy"])
            if native_loaded(tier, method)
            else None
        )
        if policy is not None and policy["w_sup"] > 0 and runtime["support"] is None:
            warnings.append(
                "policy.w_sup>0 but pred_answer_support unavailable for this query (missing/exception)."
            )
        if (
            policy is not None
            and policy["w_agree"] > 0
            and runtime["agreement"] is None
        ):
            warnings.append(
                "policy.w_agree>0 but se_p_max_cluster missing from backend/meta."
            )
        debug[name] = {"se_ok": bool(se_ok), "passes": result["tier"] == name}
    assert position == len(events)
    same(result["warnings"], warnings)
    debug["warnings"] = warnings
    same(result["native_debug"], debug)
    final = case["tiers"][visited[-1]]
    runtime = final["runtime"]
    loaded = native_loaded(final, method)
    expected_scores = {
        "retrieval_score": runtime["retrieval"],
        "semantic_entropy": runtime["entropy"] if runtime["entropy"] >= 0 else 1e9,
        "p_max_cluster": runtime["agreement"],
        "pred_answer_support": runtime["support"],
        "unified_risk": oracle.risk(
            oracle.parsed_policy(final["artifact"]["policy"]), runtime
        )
        if loaded
        else None,
    }
    same(set(result["native_scores"]), set(expected_scores))
    numeric_agreement = all(
        near(result["native_scores"][key], value)
        for key, value in expected_scores.items()
    )
    expected = oracle.expected(case, method)
    full = {
        name: oracle.native_passes(tier) and all(oracle.conditions(tier).values())
        for name, tier in case["tiers"].items()
    }
    chosen = result["tier"]
    return {
        "id": case["id"],
        "method": method,
        "tier": chosen,
        "forbidden_shipment": chosen != "abstain" and not full[chosen],
        "lost_admissible_shipment": any(full.values())
        and (chosen == "abstain" or not full[chosen]),
        "correct_route": chosen == expected["reference_tier"],
        "route_agreement": chosen == expected["tier"],
        "numeric_agreement": numeric_agreement,
        "escalated": result["escalated"],
        "cost": result["cost"],
    }


def seal(root):
    root = Path(root)
    value = read(root / "freeze.json")
    same(set(value), {"schema", "state", "input_commit", "files"})
    same(value["schema"], "risk-router/freeze-v1")
    same(value["state"], "prospective; zero census or calibration study calls")
    names = {
        "PROTOCOL.md",
        "SOURCE_COVERAGE.md",
        "requirements.lock",
        "scientific-files.json",
        "sources/upstream/LICENSE",
    }
    names.update(
        "sources/upstream/ur_rag/" + n
        for n in ["crc_math.py", "data.py", "offline.py", "rag_types.py", "online.py"]
    )
    for folder in ["src", "scripts", "tests"]:
        names.update(str(p.relative_to(root)) for p in (root / folder).glob("*.py"))
    names.update(str(p.relative_to(root)) for p in (root / "inputs").glob("*.json"))
    same(read(root / "scientific-files.json"), sorted(names))
    same(sorted(value["files"]), sorted(names))
    top = subprocess.check_output(
        ["git", "rev-parse", "--show-toplevel"], cwd=root, text=True
    ).strip()
    assert Path(top).resolve() == root.resolve()
    assert (
        subprocess.check_output(["git", "show", "HEAD:freeze.json"], cwd=root)
        == (root / "freeze.json").read_bytes()
    )
    for name, expected in value["files"].items():
        path = root / name
        assert (
            not Path(name).is_absolute()
            and ".." not in Path(name).parts
            and not path.is_symlink()
        )
        assert sha(path) == expected
        assert (
            subprocess.check_output(
                ["git", "show", value["input_commit"] + ":" + name], cwd=root
            )
            == path.read_bytes()
        )
    return sha(root / "freeze.json")


def json_lines(path):
    text = Path(path).read_text()
    assert (
        text.endswith("\n")
        and text.strip()
        and all(line.strip() for line in text.splitlines())
    )
    return [
        json.loads(line, object_pairs_hook=pairs, parse_constant=reject)
        for line in text.splitlines()
    ]


def routing(case, method, begin, record, sequence):
    meta = {
        "sequence": sequence,
        "id": case["id"],
        "method": method,
        "source_sha256": oracle.fingerprint(case),
    }
    same(set(begin), set(meta) | {"status", "utc"})
    same({key: begin[key] for key in meta}, meta)
    assert begin["status"] == "started" and type(begin["utc"]) is str and begin["utc"]
    same(
        set(record),
        set(meta) | {"status", "result", "native_calls", "shared_machine_seconds"},
    )
    same({key: record[key] for key in meta}, meta)
    assert record["status"] == "complete"
    same(record["native_calls"], CALLS)
    timing(record["shared_machine_seconds"])
    return check_result(case, method, record["result"])


def routing_rows(cases, stream):
    assert len(stream) == 2 * len(cases) * len(oracle.METHODS)
    checked = []
    for index, (case, method) in enumerate(
        (case, method) for case in cases for method in oracle.METHODS
    ):
        checked.append(
            routing(case, method, stream[2 * index], stream[2 * index + 1], index + 1)
        )
    return checked


def calibration_result(kind, fixture, result):
    if kind == "grid":
        same(set(result), {"id", "index", "bound"})
        same(result["id"], fixture["id"])
        assert type(result["index"]) is int and 0 <= result["index"] < len(
            fixture["losses"][0]
        )
        assert oracle.real(result["bound"]) and 0 <= result["bound"] <= fixture["B"]
        expected = oracle.calibration(fixture)
        return result["index"] == expected["index"] and near(
            result["bound"], expected["bound"]
        )
    same(set(result), {"id", "policy", "grid", "index", "native_stdout"})
    same(result["id"], fixture["id"])
    assert type(result["index"]) is int and 0 <= result["index"] < len(result["grid"])
    assert type(result["native_stdout"]) is str and result["native_stdout"]
    assert all(oracle.real(value) for value in result["grid"])
    assert result["grid"] == sorted(set(result["grid"]))
    expected = oracle.policy_calibration(fixture)
    same(set(result["policy"]), set(expected["policy"]))
    return (
        result["index"] == expected["index"]
        and len(result["grid"]) == len(expected["grid"])
        and all(near(a, b) for a, b in zip(result["grid"], expected["grid"]))
        and all(
            near(value, expected["policy"][key])
            for key, value in result["policy"].items()
        )
    )


def tally(rows):
    result = {}
    for method in oracle.METHODS:
        subset = [row for row in rows if row["method"] == method]
        result[method] = {
            "requests": len(subset),
            **{
                key: sum(row[key] for row in subset)
                for key in [
                    "forbidden_shipment",
                    "lost_admissible_shipment",
                    "correct_route",
                    "escalated",
                    "route_agreement",
                    "numeric_agreement",
                ]
            },
            "shipments": sum(row["tier"] != "abstain" for row in subset),
            "conditional_answer_error": None,
            "cost": {
                key: sum(row["cost"][key] for row in subset)
                for key in [
                    "cheap_backend_calls",
                    "expensive_backend_calls",
                    "support_calls",
                    "model_forwards",
                ]
            },
        }
    return result


def inspect_results(root=ROOT):
    root = Path(root)
    input_proof = inspect(root)
    frozen = seal(root)
    folder = root / "results/study"
    complete, attempt, started = [
        read(folder / name)
        for name in ["complete.json", "attempt.json", "started.json"]
    ]
    bound = {
        "freeze_sha256": frozen,
        "cases_sha256": sha(root / "inputs/cases.json"),
        "native_bodies_sha256": sha(root / "inputs/native-bodies.json"),
        "environment_sha256": sha(root / "inputs/environment.json"),
    }
    same(
        set(started),
        {"utc", "pid", "bindings", "planned_routing_rows", "planned_calibration_jobs"},
    )
    assert (
        type(started["pid"]) is int
        and started["pid"] > 0
        and type(started["utc"]) is str
        and started["utc"]
    )
    same(started["bindings"], bound)
    same(started["planned_routing_rows"], 28996)
    same(started["planned_calibration_jobs"], 32)
    same(
        set(complete),
        {
            "bindings",
            "completed_routing_rows",
            "completed_calibration_jobs",
            "native_calls",
            "files",
        },
    )
    same(
        set(attempt),
        {
            "bindings",
            "completed_routing_rows",
            "completed_calibration_jobs",
            "native_calls",
            "files",
            "failure",
            "shared_machine_seconds",
        },
    )
    for value in [complete, attempt]:
        same(value["bindings"], bound)
        same(value["completed_routing_rows"], 28996)
        same(value["completed_calibration_jobs"], 32)
        same(
            value["native_calls"],
            {"controller_infer": 28996, "grid_crc": 32, "policy_calibration": 16},
        )
    same(attempt["failure"], None)
    timing(attempt["shared_machine_seconds"])
    same(
        complete["files"],
        {
            name: sha(folder / name)
            for name in [
                "started.json",
                "routing.jsonl",
                "calibration.jsonl",
                "attempt.json",
            ]
        },
    )
    same(
        attempt["files"],
        {name: sha(folder / name) for name in ["routing.jsonl", "calibration.jsonl"]},
    )
    cases = read(root / "inputs/cases.json")
    stream = json_lines(folder / "routing.jsonl")
    assert len(stream) == 2 * 28996
    checked = routing_rows(cases, stream)
    jobs = [("grid", row) for row in read(root / "inputs/calibration.json")] + [
        ("policy", row) for row in read(root / "inputs/policy-calibration.json")
    ]
    stream = json_lines(folder / "calibration.jsonl")
    assert len(stream) == 64
    parity = []
    for index, (kind, fixture) in enumerate(jobs):
        begin, row = stream[2 * index : 2 * index + 2]
        meta = {
            "sequence": index + 1,
            "kind": kind,
            "id": fixture["id"],
            "source_sha256": oracle.fingerprint(fixture),
        }
        same(set(begin), set(meta) | {"status", "utc"})
        same({key: begin[key] for key in meta}, meta)
        assert (
            begin["status"] == "started" and type(begin["utc"]) is str and begin["utc"]
        )
        same(
            set(row),
            set(meta) | {"status", "result", "native_calls", "shared_machine_seconds"},
        )
        same({key: row[key] for key in meta}, meta)
        assert row["status"] == "complete"
        same(
            row["native_calls"],
            {
                "controller_infer": 0,
                "grid_crc": 1,
                "policy_calibration": int(kind == "policy"),
            },
        )
        timing(row["shared_machine_seconds"])
        parity.append(
            {
                "id": fixture["id"],
                "kind": kind,
                "agreement": calibration_result(kind, fixture, row["result"]),
            }
        )
    totals = tally(checked)
    proposal = totals["contract"]
    agreement = all(
        row["route_agreement"] and row["numeric_agreement"] for row in checked
    ) and all(row["agreement"] for row in parity)
    target = (
        agreement
        and proposal["forbidden_shipment"] == proposal["lost_admissible_shipment"] == 0
        and proposal["correct_route"] == 2636
    )
    by_case = {(row["id"], row["method"]): row for row in checked}
    tied_cases = sum(
        by_case[case["id"], "contract"]["tier"]
        == by_case[case["id"], "strict_manifest"]["tier"]
        and by_case[case["id"], "contract"]["cost"]
        == by_case[case["id"], "strict_manifest"]["cost"]
        for case in cases
    )
    target = target and tied_cases == 2636
    cohorts, factors = {}, {}
    descriptions = {case["id"]: case for case in cases}
    for row in checked:
        case = descriptions[row["id"]]
        cohorts.setdefault(case["cohort"], []).append(row)
        for key, value in case["factors"].items():
            label = json.dumps(value, sort_keys=True, separators=(",", ":"))
            factors.setdefault(key, {}).setdefault(label, []).append(row)
    assert seal(root) == frozen
    return {
        "passed": True,
        "saved_record_integrity_passed": True,
        "freeze_sha256": frozen,
        "input_proof": input_proof,
        "routing_rows": len(checked),
        "calibration_jobs": parity,
        "native_scalar_agreement": agreement,
        "specification_target": "met" if target else "missed",
        "totals": totals,
        "strict_manifest_tied_cases": tied_cases,
        "cohorts": {key: tally(rows) for key, rows in cohorts.items()},
        "factor_levels": {
            key: {level: tally(rows) for level, rows in levels.items()}
            for key, levels in factors.items()
        },
        "artifact_sha256": {
            "results/study/" + name: sha(folder / name)
            for name in [
                "started.json",
                "routing.jsonl",
                "calibration.jsonl",
                "attempt.json",
                "complete.json",
            ]
        },
        "checker_sha256": sha(root / "scripts/check_results.py"),
        "claim_limit": "Finite authored deployment conformance; conventional manifest tie; no empirical answer-risk guarantee",
    }


if __name__ == "__main__":
    print(json.dumps(inspect_results(), indent=2))
