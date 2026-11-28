"""Actual native routing over owned results, with fresh state for every arm."""

import copy
import json

from src.contracts import METHODS, allows


class ResultBackend:
    def __init__(self, name, scenario, native, events):
        self.name, self.scenario, self.native, self.events = (
            name,
            scenario,
            native,
            events,
        )
        self.calls = 0
        self.last = None

    def run(self, query):
        self.calls += 1
        self.last = copy.deepcopy(self.scenario["runtime"])
        self.events.append({"event": "backend", "tier": self.name, "query": query})
        types = self.native["rag_types"]
        return types.RAGResult(
            query=query,
            answer="Authored " + self.name + " response",
            documents=[
                types.Document(
                    id=self.name,
                    text=json.dumps({"authored_support": self.last["support"]}),
                    score=self.last["retrieval"],
                )
            ],
            retrieval_score=self.last["retrieval"],
            semantic_entropy=self.last["entropy"],
            samples=[],
            meta={
                "se_valid": self.last["se_valid"],
                "se_n_clusters": 1,
                "se_p_max_cluster": self.last["agreement"],
                "pipeline": self.last["pipeline"],
            },
        )


class AuthoredSupport:
    def __init__(self, events):
        self.events = events
        self.calls = 0

    def max_over_docs(self, documents, answer):
        self.calls += 1
        if len(documents) != 1:
            raise ValueError("Authored support fixture expects one supplied document")
        self.events.append({"event": "support", "tier": documents[0].id})
        return {"support": json.loads(documents[0].text)["authored_support"]}


class DeployedPolicy:
    def __init__(self, method, scenario, backend, native, events):
        self.method, self.scenario, self.backend, self.events = (
            method,
            scenario,
            backend,
            events,
        )
        self.native = None
        self.parse_error = None
        self.w_agree = self.w_sup = 0.0
        # Guarded arms validate the original types/required keys before native coercion.
        from src.contracts import schema_errors

        self.schema = schema_errors(scenario["artifact"])
        if self.schema and method not in ("native", "warnings_only"):
            return
        try:
            self.native = native["data"].UnifiedPolicy.from_dict(
                scenario["artifact"]["policy"]
            )
            self.w_agree, self.w_sup = self.native.w_agree, self.native.w_sup
        except (KeyError, TypeError, ValueError, OverflowError) as error:
            self.parse_error = {"type": type(error).__name__, "message": str(error)}

    def passes(self, retrieval, entropy, **features):
        if self.native is None:
            self.events.append(
                {
                    "event": "contract",
                    "tier": self.backend.name,
                    "allowed": False,
                    "reasons": self.schema or ["native_artifact_rejected"],
                    "parse_error": self.parse_error,
                }
            )
            return False
        allowed, reasons = allows(
            self.method,
            self.scenario["artifact"],
            self.scenario["trusted"],
            self.backend.last,
        )
        self.events.append(
            {
                "event": "contract",
                "tier": self.backend.name,
                "allowed": allowed,
                "reasons": reasons,
            }
        )
        return bool(allowed and self.native.passes(retrieval, entropy, **features))

    def unified_risk(self, *args, **kwargs):
        return (
            self.native.unified_risk(*args, **kwargs)
            if self.native is not None
            else None
        )


def run_case(
    case,
    method,
    native,
    backend_factory=ResultBackend,
    support_factory=AuthoredSupport,
    trace=None,
):
    if method not in METHODS:
        raise ValueError("Unknown routing method")
    events = [] if trace is None else trace
    backends = {
        name: backend_factory(name, copy.deepcopy(case["tiers"][name]), native, events)
        for name in ("cheap", "expensive")
    }
    policies = {
        name: DeployedPolicy(
            method, copy.deepcopy(case["tiers"][name]), backends[name], native, events
        )
        for name in backends
    }
    support = support_factory(events)
    controller = native["online"].CRAGUnifiedController(
        cheap_policy=policies["cheap"],
        exp_policy=policies["expensive"],
        cheap_backend=backends["cheap"],
        expensive_backend=backends["expensive"],
        support_scorer=support,
    )
    events.append({"event": "controller_started"})
    result = controller.infer("Authored deployment-contract query")
    return {
        "id": case["id"],
        "method": method,
        "tier": result["tier"],
        "escalated": result["escalated"],
        "answer": result["answer"],
        "events": events,
        "warnings": result["debug"]["warnings"],
        "native_scores": result["scores"],
        "native_debug": result["debug"],
        "artifact_errors": {
            name: policy.parse_error for name, policy in policies.items()
        },
        "cost": {
            "cheap_backend_calls": backends["cheap"].calls,
            "expensive_backend_calls": backends["expensive"].calls,
            "support_calls": support.calls,
            "model_forwards": 0,
        },
    }
