"""Count original Python body entries without replacing native functions."""

import contextlib
import sys


@contextlib.contextmanager
def native_entries(native):
    functions = {
        "controller_infer": native["online"].CRAGUnifiedController.infer,
        "grid_crc": native["crc_math"].get_lhat,
        "policy_calibration": native["offline"].calibrate_unified_thresholds,
    }
    identities = {id(function.__code__): name for name, function in functions.items()}
    counts = dict.fromkeys(functions, 0)
    previous = sys.getprofile()

    def observe(frame, event, argument):
        if event == "call" and id(frame.f_code) in identities:
            counts[identities[id(frame.f_code)]] += 1
        if previous is not None:
            previous(frame, event, argument)

    sys.setprofile(observe)
    try:
        yield counts
    finally:
        sys.setprofile(previous)
