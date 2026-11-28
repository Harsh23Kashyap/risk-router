"""Corruption and durable failure fixtures; never execute the scientific census."""

import copy
import json
from pathlib import Path
import platform
import sys
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

from scripts import check_inputs, check_results, oracle, run
from src.evidence import read, sha
from src.native_adapter import load
from src.observe import native_entries
from src.router import ResultBackend, run_case
from tests.test_contracts import fixture


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, allow_nan=False) + "\n")


class ReceiptTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.native = load()

    def measured(self, case, method, sequence=1):
        with native_entries(self.native) as counts:
            result = run_case(case, method, self.native)
        meta = {
            "sequence": sequence,
            "id": case["id"],
            "method": method,
            "source_sha256": oracle.fingerprint(case),
        }
        return {**meta, "status": "started", "utc": "authored fixture"}, {
            **meta,
            "status": "complete",
            "result": result,
            "native_calls": counts,
            "shared_machine_seconds": 0.0,
        }

    def test_actual_native_frame_counter_and_independent_result_check(self):
        case = fixture()
        begin, row = self.measured(case, "contract")
        self.assertEqual(
            row["native_calls"],
            {"controller_infer": 1, "grid_crc": 0, "policy_calibration": 0},
        )
        checked = check_results.routing(case, "contract", begin, row, 1)
        self.assertTrue(checked["route_agreement"] and checked["numeric_agreement"])
        self.assertFalse(checked["forbidden_shipment"])

    def test_all_arms_have_independently_checked_owned_unit_routes(self):
        case = fixture()
        case["tiers"]["cheap"]["runtime"]["support"] = None
        for method in oracle.METHODS:
            with self.subTest(method=method):
                start, row = self.measured(case, method)
                checked = check_results.routing(case, method, start, row, 1)
                self.assertTrue(
                    checked["route_agreement"] and checked["numeric_agreement"]
                )

    def test_metadata_types_source_order_counts_and_status_cannot_be_changed(self):
        case = fixture()
        begin, row = self.measured(case, "contract")
        for key, value in {
            "sequence": True,
            "id": "changed",
            "method": "native",
            "source_sha256": "0" * 64,
            "status": "failed",
            "shared_machine_seconds": -1,
            "native_calls": {
                "controller_infer": 0,
                "grid_crc": 0,
                "policy_calibration": 0,
            },
        }.items():
            with self.subTest(field=key):
                changed = copy.deepcopy(row)
                changed[key] = value
                with self.assertRaises(AssertionError):
                    check_results.routing(case, "contract", begin, changed, 1)
        for key, value in {
            "id": "changed",
            "source_sha256": "0" * 64,
            "sequence": 2,
            "status": "complete",
        }.items():
            changed = copy.deepcopy(begin)
            changed[key] = value
            with self.subTest(start_field=key), self.assertRaises(AssertionError):
                check_results.routing(case, "contract", changed, row, 1)

    def test_native_trace_cost_debug_and_raw_parser_error_corruption_rejected(self):
        case = fixture()
        _, row = self.measured(case, "contract")
        baseline = row["result"]
        variants = {}
        for key, value in {
            "id": "changed",
            "method": "native",
            "escalated": True,
            "answer": "different",
            "warnings": ["invented"],
            "unknown": 1,
        }.items():
            variants[key] = {**copy.deepcopy(baseline), key: value}
        variants["cost_bool"] = copy.deepcopy(baseline)
        variants["cost_bool"]["cost"]["cheap_backend_calls"] = True
        variants["missing_event"] = copy.deepcopy(baseline)
        variants["missing_event"]["events"].pop(1)
        variants["reordered"] = copy.deepcopy(baseline)
        variants["reordered"]["events"][1:3] = reversed(
            variants["reordered"]["events"][1:3]
        )
        variants["debug"] = copy.deepcopy(baseline)
        variants["debug"]["native_debug"]["cheap"]["se_ok"] = False
        variants["parser"] = copy.deepcopy(baseline)
        variants["parser"]["artifact_errors"]["cheap"] = {
            "type": "ValueError",
            "message": "invented",
        }
        for name, value in variants.items():
            with (
                self.subTest(mutation=name),
                self.assertRaises((AssertionError, IndexError)),
            ):
                check_results.check_result(case, "contract", value)

    def test_omitted_strong_control_duplicate_and_swapped_rows_rejected(self):
        case = fixture()
        stream = []
        for sequence, method in enumerate(oracle.METHODS, 1):
            stream.extend(self.measured(case, method, sequence))
        self.assertEqual(len(check_results.routing_rows([case], stream)), 11)
        variants = {
            "omitted_manifest": stream[:-2],
            "duplicate": stream[:2] + stream,
            "same_count_duplicate": stream[:2] + stream[:2] + stream[4:],
            "swapped": stream[2:4] + stream[:2] + stream[4:],
        }
        for name, changed in variants.items():
            with self.subTest(mutation=name), self.assertRaises(AssertionError):
                check_results.routing_rows([case], changed)

    def test_numerical_mismatch_is_visible_not_replaced_or_tolerated_as_agreement(self):
        case = fixture()
        _, row = self.measured(case, "contract")
        row["result"]["native_scores"]["unified_risk"] += 0.01
        retained = row["result"]["native_scores"]["unified_risk"].hex()
        checked = check_results.check_result(case, "contract", row["result"])
        self.assertFalse(checked["numeric_agreement"])
        self.assertEqual(row["result"]["native_scores"]["unified_risk"].hex(), retained)

    def test_changed_prepared_source_and_duplicate_json_are_rejected(self):
        actual = check_inputs.reconstruct()
        expected = copy.deepcopy(actual)
        actual[0]["tiers"]["cheap"]["runtime"]["support"] = 0.1
        with self.assertRaises(AssertionError):
            check_inputs.same(actual, expected)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "duplicate.jsonl"
            path.write_text('{"id":"a","id":"b"}\n')
            with self.assertRaises(ValueError):
                check_results.json_lines(path)

    def test_profiler_is_restored_when_native_controller_raises(self):
        class Broken(ResultBackend):
            def run(self, query):
                super().run(query)
                raise RuntimeError("authored native-body exception")

        previous = sys.getprofile()
        with self.assertRaises(RuntimeError), native_entries(self.native) as counts:
            run_case(fixture(), "native", self.native, backend_factory=Broken)
        self.assertIs(sys.getprofile(), previous)
        self.assertEqual(counts["controller_infer"], 1)


class DurableExecutionTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        rows = []
        for number in range(2636):
            value = fixture()
            value["id"] = f"authored-unit-{number:04d}"
            rows.append(value)
        save(self.root / "inputs/cases.json", rows)
        save(
            self.root / "inputs/environment.json",
            {
                "python": platform.python_version(),
                "numpy": np.__version__,
                "implementation": "cpython",
            },
        )
        save(
            self.root / "inputs/native-bodies.json", {"scope": "authored unit fixture"}
        )
        save(
            self.root / "inputs/census.json",
            {"methods": oracle.METHODS, "case_method_pairs": 28996},
        )
        self.folder = self.root / "results/study"

    def test_setup_failure_is_durable_and_does_not_fabricate_case_attempts(self):
        def unavailable(root):
            raise OSError("authored setup failure")

        with (
            patch.object(run, "verify", return_value="f" * 64),
            patch.object(run, "inspect", return_value=None),
            self.assertRaisesRegex(OSError, "authored setup"),
        ):
            run.perform(self.root, native_factory=unavailable)
        started, attempt = (
            read(self.folder / "started.json"),
            read(self.folder / "attempt.json"),
        )
        self.assertEqual(started["planned_routing_rows"], 28996)
        self.assertEqual(attempt["completed_routing_rows"], 0)
        self.assertEqual(
            attempt["native_calls"],
            {"controller_infer": 0, "grid_crc": 0, "policy_calibration": 0},
        )
        self.assertEqual(attempt["failure"]["type"], "OSError")
        self.assertEqual(attempt["files"], {})
        self.assertFalse((self.folder / "routing.jsonl").exists())
        self.assertFalse((self.folder / "complete.json").exists())
        before = {p.name: sha(p) for p in self.folder.iterdir()}
        with (
            patch.object(run, "verify", return_value="f" * 64),
            patch.object(run, "inspect", return_value=None),
            self.assertRaises(FileExistsError),
        ):
            run.perform(self.root, native_factory=unavailable)
        self.assertEqual(before, {p.name: sha(p) for p in self.folder.iterdir()})

    def test_backend_failure_preserves_observed_original_body_call_and_partial_trace(
        self,
    ):
        native = load()

        class Broken(ResultBackend):
            def run(self, query):
                super().run(query)
                raise RuntimeError("authored backend failure")

        def failing(case, method, loaded, trace):
            return run_case(case, method, loaded, backend_factory=Broken, trace=trace)

        with (
            patch.object(run, "verify", return_value="f" * 64),
            patch.object(run, "inspect", return_value=None),
            self.assertRaisesRegex(RuntimeError, "authored backend"),
        ):
            run.perform(
                self.root, native_factory=lambda root: native, case_function=failing
            )
        events = check_results.json_lines(self.folder / "routing.jsonl")
        self.assertEqual([row["status"] for row in events], ["started", "failed"])
        failed = events[-1]
        self.assertEqual(failed["error"]["type"], "RuntimeError")
        self.assertEqual(
            [row["event"] for row in failed["trace"]], ["controller_started", "backend"]
        )
        self.assertEqual(
            failed["cost"],
            {
                "cheap_backend_calls": 1,
                "expensive_backend_calls": 0,
                "support_calls": 0,
                "controller_entries_logged": 1,
                "model_forwards": 0,
            },
        )
        self.assertEqual(
            failed["native_calls"],
            {"controller_infer": 1, "grid_crc": 0, "policy_calibration": 0},
        )
        report = read(self.folder / "attempt.json")
        self.assertEqual(report["completed_routing_rows"], 0)
        self.assertEqual(report["native_calls"], failed["native_calls"])
        self.assertEqual(
            report["files"], {"routing.jsonl": sha(self.folder / "routing.jsonl")}
        )
        self.assertFalse((self.folder / "complete.json").exists())


if __name__ == "__main__":
    unittest.main()
