"""Call the original calibration functions on explicitly authored numeric inputs."""

import contextlib
import io
import math

import numpy as np


def grid_result(fixture, native):
    index, bound = native["crc_math"].get_lhat(
        np.array(fixture["losses"], dtype=float),
        fixture["alpha"],
        B=fixture["B"],
        ship_increases_with_threshold=fixture["ship_increases_with_threshold"],
    )
    return {"id": fixture["id"], "index": index, "bound": bound}


def policy_result(fixture, native):
    examples = []
    for raw in fixture["examples"]:
        values = {
            name: math.nan if value is None else value for name, value in raw.items()
        }
        examples.append(
            native["data"].CheapExample(
                question="Authored calibration example", **values
            )
        )
    output = io.StringIO()
    with contextlib.redirect_stdout(output):
        result = native["offline"].calibrate_unified_thresholds(
            examples, **fixture["parameters"]
        )
    return {
        "id": fixture["id"],
        "policy": result.to_dict(),
        "grid": result.grid.tolist(),
        "index": result.idx,
        "native_stdout": output.getvalue(),
    }
