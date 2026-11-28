"""Authored unit fixtures, not scored census rows or model measurements."""

import ast
import copy
import math
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

from scripts import oracle
from src.cases import census, calibration_fixtures
from src.calibration import policy_result
from src.contracts import METHODS, allows, checks, schema_errors
from src.evidence import digest, loads
from src.native_adapter import ROOT, load, manifest
from src.router import DeployedPolicy, ResultBackend, run_case


def fixture():
    pipeline = {
        "backend": "unit-backend",
        "retriever": "unit-retriever",
        "semantic_entropy": "unit-entropy",
        "support": "unit-support",
        "samples": 3,
    }
    policy = {
        "method": "crag_unified_v2",
        "alpha": 0.3,
        "lambda_ret": 1.0,
        "lambda_se": 1.0,
        "w_agree": 1.0,
        "w_sup": 1.0,
        "se_quantile": 0.8,
        "se_scale": 1.0,
        "tau_unified": 0.25,
        "bound": 0.2,
        "ret_lo": 0.0,
        "ret_hi": 1.0,
    }
    tier = {
        "artifact": {
            "schema": "risk-router/deployment-v1",
            "policy": policy,
            "pipeline": pipeline,
        },
        "trusted": {
            "requested_alpha": 0.3,
            "policy_sha256": digest(policy),
            "pipeline": copy.deepcopy(pipeline),
        },
        "runtime": {
            "retrieval": 0.9,
            "entropy": 0.1,
            "se_valid": 1,
            "agreement": 0.9,
            "support": 0.9,
            "pipeline": copy.deepcopy(pipeline),
        },
    }
    return {
        "id": "authored-unit-only",
        "tiers": {"cheap": copy.deepcopy(tier), "expensive": copy.deepcopy(tier)},
    }


class StructuralTests(unittest.TestCase):
    def test_strict_json_rejects_duplicate_and_nonfinite_literals(self):
        for text in (
            '{"bound":0.1,"bound":0.2}',
            '{"bound":NaN}',
            '{"bound":Infinity}',
        ):
            with self.subTest(value=text), self.assertRaises(ValueError):
                loads(text)

    def test_raw_schema_blocks_coercion_defaults_and_invalid_domains(self):
        tier = fixture()["tiers"]["cheap"]
        raw = tier["artifact"]
        self.assertEqual(schema_errors(raw), [])
        for value in (
            True,
            False,
            "0.2",
            "NaN",
            None,
            float("nan"),
            float("inf"),
            -0.1,
            1.1,
        ):
            with self.subTest(bound=value):
                changed = copy.deepcopy(raw)
                changed["policy"]["bound"] = value
                self.assertTrue(schema_errors(changed))
                self.assertFalse(
                    allows("contract", changed, tier["trusted"], tier["runtime"])[0]
                )
        for key in raw["policy"]:
            changed = copy.deepcopy(raw)
            del changed["policy"][key]
            with self.subTest(missing=key):
                self.assertEqual(schema_errors(changed), ["policy_schema"])
        for key, value in (
            ("se_scale", 0),
            ("lambda_ret", -1),
            ("ret_hi", 0),
            ("se_quantile", 0),
            ("method", "unknown"),
        ):
            changed = copy.deepcopy(raw)
            changed["policy"][key] = value
            self.assertTrue(schema_errors(changed))
        changed = copy.deepcopy(raw)
        changed["policy"]["unknown"] = 1
        self.assertTrue(schema_errors(changed))

    def test_external_alpha_and_exact_boundary_are_not_artifact_defaults(self):
        tier = fixture()["tiers"]["cheap"]
        tier["artifact"]["policy"]["bound"] = 0.3
        values, _ = checks(tier["artifact"], tier["trusted"], tier["runtime"])
        self.assertTrue(values["bound"])
        tier["artifact"]["policy"]["bound"] = math.nextafter(0.3, math.inf)
        self.assertFalse(
            checks(tier["artifact"], tier["trusted"], tier["runtime"])[0]["bound"]
        )
        tier["artifact"]["policy"].update(alpha=0.9, bound=0.4)
        self.assertFalse(
            checks(tier["artifact"], tier["trusted"], tier["runtime"])[0]["bound"]
        )

    def test_disabled_channels_and_finite_clipping_are_admissible(self):
        tier = fixture()["tiers"]["cheap"]
        tier["artifact"]["policy"].update(w_agree=0.0, w_sup=0.0)
        tier["trusted"]["policy_sha256"] = digest(tier["artifact"]["policy"])
        tier["runtime"].update(agreement=None, support=None)
        self.assertTrue(
            allows("contract", tier["artifact"], tier["trusted"], tier["runtime"])[0]
        )
        tier["artifact"]["policy"].update(w_agree=1.0, w_sup=1.0)
        tier["trusted"]["policy_sha256"] = digest(tier["artifact"]["policy"])
        tier["runtime"].update(agreement=2.0, support=-1.0)
        self.assertTrue(
            allows("contract", tier["artifact"], tier["trusted"], tier["runtime"])[0]
        )
        tier["runtime"]["agreement"] = True
        self.assertFalse(
            allows("contract", tier["artifact"], tier["trusted"], tier["runtime"])[0]
        )

    def test_snapshot_binds_policy_and_runtime_configuration(self):
        baseline = fixture()["tiers"]["cheap"]
        for target in ("artifact_policy", "artifact_pipeline", "runtime_pipeline"):
            tier = copy.deepcopy(baseline)
            if target == "artifact_policy":
                tier["artifact"]["policy"]["tau_unified"] = 0.8
            elif target == "artifact_pipeline":
                tier["artifact"]["pipeline"]["samples"] = 4
            else:
                tier["runtime"]["pipeline"]["backend"] = "changed"
            with self.subTest(target=target):
                self.assertFalse(
                    allows(
                        "snapshot_only",
                        tier["artifact"],
                        tier["trusted"],
                        tier["runtime"],
                    )[0]
                )

    def test_fixed_census_and_calibration_inputs_have_no_output_fields(self):
        rows = census()
        self.assertEqual(len(rows), 2636)
        self.assertEqual(len({row["id"] for row in rows}), 2636)
        self.assertEqual(
            {
                name: sum(r["cohort"] == name for r in rows)
                for name in ("main_product", "schema_boundary", "runtime_boundary")
            },
            {"main_product": 2500, "schema_boundary": 72, "runtime_boundary": 64},
        )
        self.assertEqual(METHODS, oracle.METHODS)
        self.assertEqual(len(METHODS), 11)
        self.assertEqual(len(calibration_fixtures()), 16)
        self.assertTrue(
            all(set(row) == {"id", "cohort", "factors", "tiers"} for row in rows)
        )
        self.assertEqual(digest(rows), digest(census()))


class NativeAuthoredTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.native = load()

    def compare(self, case, method):
        result = run_case(case, method, self.native)
        expected = oracle.expected(case, method)
        for field in ("tier", "escalated", "cost"):
            self.assertEqual(result[field], expected[field])
        backend_events = [
            e["tier"] for e in result["events"] if e["event"] == "backend"
        ]
        self.assertEqual(
            backend_events, ["cheap"] + (["expensive"] if result["escalated"] else [])
        )
        return result

    def test_exact_native_bodies_and_selected_ast_inventory(self):
        proof = manifest()
        self.assertEqual(proof["pin"], "02148083f935639db78eca8449979ad0d82bb266")
        self.assertEqual(len(proof["files"]), 5)
        self.assertEqual(len(proof["files"]["ur_rag/online.py"]["selected_ast"]), 11)
        source = (ROOT / "sources/upstream/ur_rag/online.py").read_text()
        original = next(
            node
            for node in ast.parse(source).body
            if getattr(node, "name", None) == "CRAGUnifiedController"
        )
        self.assertIsInstance(original, ast.ClassDef)

    def test_changed_native_file_is_rejected_before_execution(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            shutil.copytree(
                ROOT / "sources/upstream",
                root / "sources/upstream",
                ignore=shutil.ignore_patterns("__pycache__"),
            )
            path = root / "sources/upstream/ur_rag/data.py"
            path.write_bytes(path.read_bytes() + b"\n# authored mutation\n")
            with self.assertRaisesRegex(ValueError, "native body changed"):
                load(root)

    def test_clean_native_and_strict_routes_agree_without_expensive_call(self):
        case = fixture()

        class MustNotRunExpensive(ResultBackend):
            def run(self, query):
                if self.name == "expensive":
                    raise AssertionError("A future response was requested")
                return super().run(query)

        for method in ("native", "contract", "strict_manifest"):
            result = run_case(
                case, method, self.native, backend_factory=MustNotRunExpensive
            )
            self.assertEqual(result["tier"], "cheap")
            self.assertEqual(result["cost"]["expensive_backend_calls"], 0)

    def test_blocked_cheap_can_escalate_without_losing_admissible_shipment(self):
        case = fixture()
        case["tiers"]["cheap"]["artifact"]["policy"]["bound"] = 0.4
        case["tiers"]["cheap"]["trusted"]["policy_sha256"] = digest(
            case["tiers"]["cheap"]["artifact"]["policy"]
        )
        self.assertEqual(self.compare(case, "native")["tier"], "cheap")
        self.assertEqual(self.compare(case, "contract")["tier"], "expensive")
        expected = oracle.expected(case, "contract")
        self.assertFalse(expected["lost_admissible_shipment"])
        self.assertFalse(expected["forbidden_shipment"])

    def test_schema_is_checked_before_the_native_loader(self):
        case = fixture()["tiers"]["cheap"]
        del case["artifact"]["policy"]["bound"]
        backend = ResultBackend("cheap", case, self.native, [])
        with patch.object(
            self.native["data"].UnifiedPolicy,
            "from_dict",
            side_effect=AssertionError("must not coerce"),
        ) as constructor:
            value = DeployedPolicy("contract", case, backend, self.native, [])
            self.assertIsNone(value.native)
            constructor.assert_not_called()

    def test_native_missing_bound_default_is_visible_not_a_guard_certificate(self):
        case = fixture()
        for tier in case["tiers"].values():
            del tier["artifact"]["policy"]["bound"]
        self.assertEqual(self.compare(case, "native")["tier"], "cheap")
        self.assertEqual(self.compare(case, "contract")["tier"], "abstain")

    def test_expected_native_parser_rejection_is_typed_and_can_escalate(self):
        case = fixture()
        case["tiers"]["cheap"]["artifact"]["policy"]["method"] = "unknown"
        result = self.compare(case, "native")
        self.assertEqual(result["tier"], "expensive")
        self.assertEqual(result["artifact_errors"]["cheap"]["type"], "ValueError")

    def test_disabled_features_and_native_clipping_preserve_routes(self):
        for channels in ("disabled", "clipped"):
            case = fixture()
            for tier in case["tiers"].values():
                if channels == "disabled":
                    tier["artifact"]["policy"].update(w_agree=0.0, w_sup=0.0)
                    tier["runtime"].update(agreement=None, support=None)
                else:
                    tier["runtime"].update(retrieval=2.0, agreement=2.0, support=2.0)
                tier["trusted"]["policy_sha256"] = digest(tier["artifact"]["policy"])
            self.assertEqual(self.compare(case, "contract")["tier"], "cheap")

    def test_strict_manifest_ties_combined_checks_on_authored_perturbations(self):
        for change in ("clean", "missing", "bound", "pipeline", "policy"):
            case = fixture()
            for tier in case["tiers"].values():
                if change == "missing":
                    tier["runtime"]["support"] = None
                elif change == "bound":
                    tier["artifact"]["policy"]["bound"] = 0.4
                elif change == "pipeline":
                    tier["runtime"]["pipeline"]["retriever"] = "changed"
                elif change == "policy":
                    tier["artifact"]["policy"]["tau_unified"] = 0.5
            left, right = (
                self.compare(case, "contract"),
                self.compare(case, "strict_manifest"),
            )
            self.assertEqual(
                (left["tier"], left["cost"]), (right["tier"], right["cost"])
            )

    def test_unexpected_backend_exception_retains_actual_trace(self):
        trace = []

        class Broken(ResultBackend):
            def run(self, query):
                super().run(query)
                raise RuntimeError("authored backend failure")

        with self.assertRaisesRegex(RuntimeError, "authored backend"):
            run_case(
                fixture(), "contract", self.native, backend_factory=Broken, trace=trace
            )
        self.assertEqual(
            [event["event"] for event in trace], ["controller_started", "backend"]
        )
        self.assertEqual(trace[-1]["tier"], "cheap")

    def test_unrelated_scalar_crc_parity_keeps_infeasible_fallback(self):
        import numpy as np

        for increasing in (True, False):
            value = {
                "losses": [[0.0, 1.0], [0.0, 0.0], [1.0, 1.0]],
                "alpha": 0.2,
                "B": 1.0,
                "ship_increases_with_threshold": increasing,
            }
            expected = oracle.calibration(value)
            actual = self.native["crc_math"].get_lhat(
                np.array(value["losses"]),
                value["alpha"],
                B=1.0,
                ship_increases_with_threshold=increasing,
            )
            self.assertEqual(actual[0], expected["index"])
            self.assertAlmostEqual(actual[1], expected["bound"], places=12)
            self.assertFalse(expected["feasible"])

    def test_unrelated_offline_policy_parity_includes_normalization_and_scale(self):
        value = {
            "id": "authored-unit-calibration-only",
            "parameters": {
                "alpha": 0.8,
                "lambda_ret": 0.5,
                "lambda_se": 1.0,
                "se_quantile": 0.5,
                "w_agree": 0.5,
                "w_sup": 1.0,
            },
            "examples": [
                {
                    "id": str(i),
                    "retrieval_score": 0.25 + i / 16,
                    "semantic_entropy": 0.125 + (i % 2) / 8,
                    "fail_ret": 0,
                    "fail_gen": int(i == 0),
                    "is_correct": int(i != 0),
                    "se_valid": 1,
                    "se_n_clusters": 1,
                    "se_p_max_cluster": 0.75,
                    "pred_answer_support": 0.875,
                }
                for i in range(8)
            ],
        }
        expected = oracle.policy_calibration(value)
        actual = policy_result(value, self.native)
        self.assertEqual(actual["index"], expected["index"])
        self.assertEqual(set(actual["policy"]), set(expected["policy"]))
        self.assertEqual(len(actual["grid"]), len(expected["grid"]))
        for left, right in zip(actual["grid"], expected["grid"], strict=True):
            self.assertAlmostEqual(left, right, places=12)
        for key, field in actual["policy"].items():
            if key == "method":
                self.assertEqual(field, expected["policy"][key])
            else:
                self.assertAlmostEqual(field, expected["policy"][key], places=12)
        self.assertIn("unified CRAG", actual["native_stdout"])


if __name__ == "__main__":
    unittest.main()
