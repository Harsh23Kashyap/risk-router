"""One non-overwriting census attempt; code only until the parent launch gate."""

from datetime import datetime, timezone
import json
from pathlib import Path
import os
import platform
import time

import numpy as np

from scripts.seal import verify
from scripts.check_inputs import inspect
from src.calibration import grid_result, policy_result
from src.contracts import METHODS
from src.evidence import digest, read, sha, write_new
from src.native_adapter import load
from src.observe import native_entries
from src.router import run_case


ROOT = Path(__file__).resolve().parents[1]


def utc():
    return datetime.now(timezone.utc).isoformat()


def append(stream, record):
    stream.write(json.dumps(record, allow_nan=False) + "\n")
    stream.flush()
    os.fsync(stream.fileno())


def trace_cost(trace):
    return {
        "cheap_backend_calls": sum(
            r["event"] == "backend" and r["tier"] == "cheap" for r in trace
        ),
        "expensive_backend_calls": sum(
            r["event"] == "backend" and r["tier"] == "expensive" for r in trace
        ),
        "support_calls": sum(r["event"] == "support" for r in trace),
        "controller_entries_logged": sum(
            r["event"] == "controller_started" for r in trace
        ),
        "model_forwards": 0,
    }


def perform(root=ROOT, native_factory=load, case_function=run_case):
    root = Path(root)
    frozen = verify(root)
    inspect(root)
    environment = read(root / "inputs/environment.json")
    if environment != {
        "python": platform.python_version(),
        "numpy": np.__version__,
        "implementation": "cpython",
    }:
        raise ValueError("The runtime differs from the frozen environment")
    cases = read(root / "inputs/cases.json")
    census = read(root / "inputs/census.json")
    if (
        len(cases) != 2636
        or len({r["id"] for r in cases}) != 2636
        or census["methods"] != METHODS
        or census["case_method_pairs"] != 28996
    ):
        raise ValueError("The routing census changed")
    folder = root / "results/study"
    folder.mkdir(parents=True, exist_ok=False)
    bound = {
        "freeze_sha256": frozen,
        "cases_sha256": sha(root / "inputs/cases.json"),
        "native_bodies_sha256": sha(root / "inputs/native-bodies.json"),
        "environment_sha256": sha(root / "inputs/environment.json"),
    }
    write_new(
        folder / "started.json",
        {
            "utc": utc(),
            "pid": os.getpid(),
            "bindings": bound,
            "planned_routing_rows": 28996,
            "planned_calibration_jobs": 32,
        },
    )
    completed = calibration_completed = 0
    counts = {"controller_infer": 0, "grid_crc": 0, "policy_calibration": 0}
    failure = None
    start = time.perf_counter()
    try:
        native = native_factory(root)
        with native_entries(native) as observed:
            try:
                with (folder / "routing.jsonl").open("x", buffering=1) as stream:
                    for case in cases:
                        for method in METHODS:
                            sequence = completed + 1
                            meta = {
                                "sequence": sequence,
                                "id": case["id"],
                                "method": method,
                                "source_sha256": digest(case),
                            }
                            append(stream, {**meta, "status": "started", "utc": utc()})
                            trace = []
                            before = dict(observed)
                            call_start = time.perf_counter()
                            try:
                                result = case_function(
                                    case, method, native, trace=trace
                                )
                            except BaseException as error:
                                append(
                                    stream,
                                    {
                                        **meta,
                                        "status": "failed",
                                        "error": {
                                            "type": type(error).__name__,
                                            "message": str(error),
                                        },
                                        "trace": trace,
                                        "cost": trace_cost(trace),
                                        "native_calls": {
                                            key: observed[key] - before[key]
                                            for key in before
                                        },
                                        "shared_machine_seconds": time.perf_counter()
                                        - call_start,
                                    },
                                )
                                raise
                            append(
                                stream,
                                {
                                    **meta,
                                    "status": "complete",
                                    "result": result,
                                    "native_calls": {
                                        key: observed[key] - before[key]
                                        for key in before
                                    },
                                    "shared_machine_seconds": time.perf_counter()
                                    - call_start,
                                },
                            )
                            completed += 1
                jobs = [
                    ("grid", row) for row in read(root / "inputs/calibration.json")
                ] + [
                    ("policy", row)
                    for row in read(root / "inputs/policy-calibration.json")
                ]
                with (folder / "calibration.jsonl").open("x", buffering=1) as stream:
                    for kind, fixture in jobs:
                        meta = {
                            "sequence": calibration_completed + 1,
                            "kind": kind,
                            "id": fixture["id"],
                            "source_sha256": digest(fixture),
                        }
                        append(stream, {**meta, "status": "started", "utc": utc()})
                        before = dict(observed)
                        call_start = time.perf_counter()
                        try:
                            result = (grid_result if kind == "grid" else policy_result)(
                                fixture, native
                            )
                        except BaseException as error:
                            append(
                                stream,
                                {
                                    **meta,
                                    "status": "failed",
                                    "error": {
                                        "type": type(error).__name__,
                                        "message": str(error),
                                    },
                                    "native_calls": {
                                        key: observed[key] - before[key]
                                        for key in before
                                    },
                                    "shared_machine_seconds": time.perf_counter()
                                    - call_start,
                                },
                            )
                            raise
                        append(
                            stream,
                            {
                                **meta,
                                "status": "complete",
                                "result": result,
                                "native_calls": {
                                    key: observed[key] - before[key] for key in before
                                },
                                "shared_machine_seconds": time.perf_counter()
                                - call_start,
                            },
                        )
                        calibration_completed += 1
            finally:
                counts = dict(observed)
        if verify(root) != frozen:
            raise ValueError("The scientific seal changed during execution")
        if counts != {
            "controller_infer": 28996,
            "grid_crc": 32,
            "policy_calibration": 16,
        }:
            raise ValueError("Observed original native body call counts differ")
    except BaseException as error:
        failure = {"type": type(error).__name__, "message": str(error)}
        raise
    finally:
        write_new(
            folder / "attempt.json",
            {
                "bindings": bound,
                "completed_routing_rows": completed,
                "completed_calibration_jobs": calibration_completed,
                "native_calls": counts,
                "failure": failure,
                "shared_machine_seconds": time.perf_counter() - start,
                "files": {p.name: sha(p) for p in folder.glob("*.jsonl")},
            },
        )
    write_new(
        folder / "complete.json",
        {
            "bindings": bound,
            "completed_routing_rows": completed,
            "completed_calibration_jobs": calibration_completed,
            "native_calls": counts,
            "files": {p.name: sha(p) for p in folder.iterdir() if p.is_file()},
        },
    )


if __name__ == "__main__":
    perform()
