"""Pinned MIT bodies with an omitted package initializer and provider imports."""

import ast
import hashlib
import importlib.util
from pathlib import Path
import sys
import types

from src.evidence import sha


ROOT = Path(__file__).resolve().parents[1]
PIN = "02148083f935639db78eca8449979ad0d82bb266"
FILES = ("crc_math.py", "data.py", "offline.py", "rag_types.py", "online.py")
EXPECTED = {
    "ur_rag/crc_math.py": "cc8cc3618986544248541e5b6163983c07dcfacd0430545aca38cbd44df09893",
    "ur_rag/data.py": "dcec9866073f2c944950eb2fe9f873d72a8b7469cda6a246f7850f90f80ce07a",
    "ur_rag/offline.py": "04cb7e446d6f2e42a21fd495c3d28f9c4b04aaafe6e357bbc154d5b63ac212fb",
    "ur_rag/rag_types.py": "26bcbe4adf444d42aa3019ed8b5b672ea8f4061eb1fea04945c21e8f9e100393",
    "ur_rag/online.py": "359e068a8eea404e07a90fb28f1f0f9ea5195b379f58764a36facb538ff92392",
}
ONLINE = {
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


def manifest(root=ROOT):
    root = Path(root)
    if (
        sha(root / "sources/upstream/LICENSE")
        != "505498e9779ce132109a13ebdba7db6ccfb67b5564de6da64053e7cb1751e62c"
    ):
        raise ValueError("Native MIT notice changed")
    result = {}
    for name in FILES:
        relative = "ur_rag/" + name
        path = root / "sources/upstream" / relative
        if sha(path) != EXPECTED[relative]:
            raise ValueError("A native body changed: " + name)
        entry = {"sha256": sha(path), "bytes": path.stat().st_size}
        if name == "online.py":
            tree = ast.parse(path.read_text())
            nodes = [n for n in tree.body if getattr(n, "name", None) in ONLINE]
            if {node.name for node in nodes} != ONLINE:
                raise ValueError("Online controller dependency inventory changed")
            entry["selected_ast"] = {
                node.name: hashlib.sha256(
                    ast.dump(node, include_attributes=False).encode()
                ).hexdigest()
                for node in nodes
            }
        else:
            entry["execution"] = "unchanged complete module; no loader function called"
        result[relative] = entry
    return {
        "pin": PIN,
        "files": result,
        "omitted": ["package initializer", "heavy backend and verifier imports"],
    }


def load(root=ROOT):
    root = Path(root)
    proof = manifest(root)
    package_name = "risk_router_native"
    package = types.ModuleType(package_name)
    package.__path__ = []
    sys.modules[package_name] = package
    modules = {}
    for filename in FILES[:-1]:
        name = filename.removesuffix(".py")
        path = root / "sources/upstream/ur_rag" / filename
        spec = importlib.util.spec_from_file_location(package_name + "." + name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
        modules[name] = module
    source = root / "sources/upstream/ur_rag/online.py"
    original = ast.parse(source.read_text())
    nodes = [n for n in original.body if getattr(n, "name", None) in ONLINE]
    for node in nodes:
        actual = hashlib.sha256(
            ast.dump(node, include_attributes=False).encode()
        ).hexdigest()
        if actual != proof["files"]["ur_rag/online.py"]["selected_ast"][node.name]:
            raise ValueError("Extracted native AST differs")
    online = types.ModuleType(package_name + ".online")
    sys.modules[online.__name__] = online
    import dataclasses
    import typing
    import numpy as np

    online.__dict__.update(
        np=np,
        dataclass=dataclasses.dataclass,
        RAGBackend=object,
        EvidenceSupportScorer=object,
        RAGResult=modules["rag_types"].RAGResult,
        Thresholds=modules["offline"].Thresholds,
        UnifiedPolicy=modules["data"].UnifiedPolicy,
        **{
            name: getattr(typing, name)
            for name in ("Any", "Dict", "Optional", "Tuple", "List")
        },
    )
    future = ast.ImportFrom(
        module="__future__", names=[ast.alias(name="annotations")], level=0
    )
    executable = ast.fix_missing_locations(
        ast.Module(body=[future, *nodes], type_ignores=[])
    )
    exec(compile(executable, str(source), "exec"), online.__dict__)
    modules["online"] = online
    modules["source_manifest"] = proof
    return modules
