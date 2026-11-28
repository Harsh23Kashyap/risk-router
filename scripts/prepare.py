"""Write the prospective authored census; execute no controller or calibration case."""

from pathlib import Path
import platform
import sys

import numpy as np

from src.cases import calibration_fixtures, census, policy_fixtures
from src.contracts import METHODS
from src.evidence import write_new
from src.native_adapter import manifest


ROOT = Path(__file__).resolve().parents[1]


def prepare(root=ROOT):
    root = Path(root)
    cases, fixtures = census(), calibration_fixtures()
    names = [
        "cases.json",
        "calibration.json",
        "census.json",
        "native-bodies.json",
        "environment.json",
        "policy-calibration.json",
    ]
    if any((root / "inputs" / name).exists() for name in names):
        raise FileExistsError("Prospective inputs already exist; preserve their bytes")
    for name, value in {
        "cases.json": cases,
        "calibration.json": fixtures,
        "policy-calibration.json": policy_fixtures(),
        "census.json": {
            "state": "prospective; zero scored census cases",
            "cohorts": {
                name: sum(row["cohort"] == name for row in cases)
                for name in ("main_product", "schema_boundary", "runtime_boundary")
            },
            "cases": len(cases),
            "methods": METHODS,
            "case_method_pairs": len(cases) * len(METHODS),
            "calibration_fixtures": len(fixtures),
            "policy_calibration_fixtures": 16,
            "maximum_backend_calls": 2 * len(cases) * len(METHODS),
            "model_forwards": 0,
        },
        "native-bodies.json": manifest(root),
        "environment.json": {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "implementation": sys.implementation.name,
        },
    }.items():
        write_new(root / "inputs" / name, value)


if __name__ == "__main__":
    prepare()
