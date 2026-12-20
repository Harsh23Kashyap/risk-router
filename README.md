# Risk Router

A native deployment-contract audit and interactive route inspector for UR-RAG. The combined checks tied a conventional strict-manifest baseline on every authored case and triggered more expensive-tier calls than native routing.

The study contains 2,636 owned cases, 11 methods, 28,996 actual native-controller invocations and 32 calibration jobs. Both strict methods retained 476 admissible shipments with zero contract-invalid shipments and zero lost admissible shipments. Both made 363 more expensive-tier calls than the native control. These are conformance outcomes on authored inputs, not answer-correctness or hallucination measurements.

Read [FINDINGS.md](FINDINGS.md) for the complete outcomes, [PROTOCOL.md](PROTOCOL.md) for the prospective specification, [SOURCE_COVERAGE.md](SOURCE_COVERAGE.md) for exact reading/use boundaries and [EXECUTION.md](EXECUTION.md) for the pre-score gate and actual run.

[QUALITY.md](QUALITY.md) records native browser checks, repaired failures, unresolved accessibility checks and the current delivery state. [The UI review](website/UI-REVIEW.md) scores the interface against its design contract.

The native code is pinned to [CMU-AGAI/urrag-hallucination-detection](https://github.com/CMU-AGAI/urrag-hallucination-detection/tree/02148083f935639db78eca8449979ad0d82bb266). Five selected source files and the MIT notice are retained. The adapter executes unchanged calibration/data/type bodies and exact selected online-controller AST bodies, with the heavy initializer and provider imports omitted. It uses scripted RAGResult backends and an authored numeric scorer. No model or paid service is required.

## Inspect the saved evidence

Use Python 3.11.14 and NumPy 2.4.6. For example, with uv:


For the commands below, first use the isolated research checkout described in the [reproduction guide](presentation/REPRODUCING.md). This branch also contains maintained website and publishing changes.

```sh
uv venv --python 3.11.14
uv pip install --python .venv/bin/python -r requirements.lock
.venv/bin/python -m scripts.check_inputs
.venv/bin/python -m scripts.check_results
.venv/bin/python -m unittest discover -s tests -v
```

Input checking and the independent saved-record audit do not run the scientific census. The authored test suite makes separate small native-function calls; it does not score the census. The complete committed validation report is [results/validation.json](results/validation.json).

The full native runner is `python -m scripts.run`. It refuses an existing result directory. Preserve the shipped artifacts before any fresh reproduction in a disposable checkout, and keep new attempts separate from the original evidence. The 34-file scientific seal, complete inventory, source identities and environment must still verify. The public interface is built only after a complete saved-record audit.

To build and inspect the application from the saved records:

```sh
.venv/bin/python website/build.py
node website/check.mjs
.venv/bin/python -m http.server 8000 --directory website/dist
```

Open `http://127.0.0.1:8000/`. The builder independently audits the saved bank before replacing its output, then checks the main page's literal DOM bindings. Use the pinned Python version: native AST identity is part of the source contract, and another interpreter can produce a different AST. Node checks compare all 28,996 projected routes with the saved records and exercise 384 separately authored browser scenarios. Neither command reruns the census.

## Scope

This project tests strict schema, declared-bound feasibility, enabled input availability and operator snapshot matching across native two-tier routing. Its strict-manifest control has the same trusted information and ties the proposal; the project claims no new conformal method. A trusted snapshot is not external authentication. Authored signal values cannot establish real calibration quality, semantic support, answer truth, distribution-shift behavior or a composed-cascade risk bound.

The central manuscript's reported paper-scale comparison is not reproduced here. All local result figures must identify the authored census. Browser what-ifs are local application demonstrations, kept separate from the saved native records.

Built by Harsh Kashyap. Source notices and self-hosted font licences are retained with their respective files.
