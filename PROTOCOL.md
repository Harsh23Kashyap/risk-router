# Risk Router — prospective deployment-contract study

This specification precedes all scored census execution. Earlier work consists of two retained feasibility fixtures and authored unit tests, which call native functions on unrelated examples. They are not census results. There are no original-author examples, model forwards, real retrieval queries or reproduced paper-scale comparisons. The earlier draft is retained privately at analysis/protocol-before-contract-review.md. This draft alone authorizes no seal or census run.

## Question and expected control tie

Does a deployment wrapper preserve a fixed policy's feasibility status, required input channels and operator-declared pipeline snapshot across storage and two-tier routing, while preserving admissible native shipments?

The extension is an engineering contract and inspection application. Its conventional strict-manifest control gets the same trusted information and should tie the combined wrapper. That expected tie is a central boundary: combining routine checks is not a new conformal method, an observed answer-risk improvement or a novelty claim. Zero conformance failures would establish implementation behavior on this finite authored suite only.

## Native boundary

Use CMU-AGAI/urrag-hallucination-detection at 02148083f935639db78eca8449979ad0d82bb266, MIT. Verify fixed source SHA256 values and the licence before loading crc_math.py, data.py, offline.py, rag_types.py and online.py. The first four execute as complete unchanged modules inside an isolated package whose original initializer is omitted. Online execution selects the exact AST bodies of ten helpers and CRAGUnifiedController. Heavy backend/verifier imports are omitted and annotation names supplied locally. Original function/class bodies remain unchanged; hashes and selected AST identities are retained.

Each arm has a fresh native controller, fresh scripted RAGResult backends and a fresh authored support scorer. The latter reads an explicit numeric field from its supplied document; it performs no semantic inference and sees no evaluation labels. The actual Python infer path selects cheap, expensive or abstain. A policy proxy can veto a tier before delegating risk/threshold arithmetic to the native UnifiedPolicy. Native and warnings-only impose no veto; the original controller already emits optional-feature warnings. Those two labels are diagnostics, not different algorithms.

Record controller entry, backend/support calls, contract decisions, native warning text and artifact-parser errors. Future expensive responses/signals are not read before that backend is called. Known policy/configuration artifacts may be parsed before routing. Every arm gets independent input copies. Provider calls and model forwards stay zero. Full backend, verifier and package CLI execution are outside scope.

## Strict deployment contract

Artifacts have exactly schema, policy and pipeline keys, schema risk-router/deployment-v1. Policy keys are exactly method, alpha, lambda_ret, lambda_se, w_agree, w_sup, se_quantile, se_scale, tau_unified, bound, ret_lo and ret_hi; method is crag_unified_v2. Numeric values must be finite Python integers/floats, with no Boolean/string/null coercion. Alpha and SE quantile are in (0, 1], bound/weights/threshold in [0, 1], SE scale positive, and ret_hi > ret_lo + 1e-12. The four weights are lambda_ret, lambda_se, w_agree and w_sup. Unknown/absent fields fail before native from_dict. Ret_lo/hi themselves need not be probabilities.

Pipeline keys are exactly backend, retriever, semantic_entropy and support nonempty version strings, plus positive exact integer samples. The operator supplies requested_alpha 0.3, expected raw-policy SHA256 and a complete expected pipeline separately. This is a trusted local configuration declaration, not an authenticated source or defense against a backend forging metadata.

Three checks follow the common strict schema:

1. Bound: artifact alpha equals the external requested alpha and 0 <= saved bound <= requested alpha. Equality uses exact recorded floats. The bound is mandatory; native from_dict's absent-bound default 0 is not a certificate. Correct calibration of that declared bound is not established by this check.
2. Features: each enabled channel has a finite original runtime numeric value. w_agree > 0 requires agreement; w_sup > 0 requires support. Disabled channels may be absent. Check original types before native coercion. Signal fidelity, answer truth, independence and distribution shift are not assessed.
3. Snapshot: raw-policy fingerprint, artifact pipeline and runtime pipeline declaration equal the operator snapshot. Fingerprints use sorted-key compact JSON with nonfinite constants forbidden. Matching a backend label alone is insufficient.

Finite runtime retrieval/agreement/support values outside [0, 1] retain native clipping/normalization and remain contract-admissible. They cannot become forbidden after observing outcomes. Negative entropy and invalid SE flags retain native forced failure for every arm. Policy metadata outside the strict schema is a typed contract rejection.

## Fixed census

The main cohort is the complete product in src/cases.py's declared order:

| Factor | Levels |
| --- | --- |
| Cheap/expensive bound pair | (0.2,0.2),(0.4,0.2),(0.2,0.4),(0.3,0.3),(0.4,0.4) |
| Agreement/support weights | (0,0),(1,0),(0,1),(1,1) |
| Feature availability, both tiers | present-good, present-low, both-missing, agreement-missing, support-missing |
| Cheap/expensive score state | pass/pass, reject/pass, reject/reject, invalid-SE/pass, reject/invalid-SE |
| Snapshot | matching, cheap runtime pipeline drift, expensive runtime pipeline drift, cheap threshold drift, expensive threshold drift |

This gives 2,500 cases M0000…M2499. Baseline policy has alpha 0.3, retrieval/SE weights 1, scale 1, quantile 0.8, threshold 0.25, ret_lo 0, ret_hi 1. Passing retrieval/entropy are 0.9/0.1; rejection 0.1/0.9. Good auxiliary values are 0.9 and low 0.1. Invalid SE sets se_valid 0 while entropy stays finite. Threshold drift changes 0.25 to 0.3 without changing the trusted fingerprint; pipeline drift changes a runtime backend version. These are authored features, not measured model outputs.

Two fixed boundary cohorts extend coverage without claiming the universe of corruptions:

- Schema: 2 affected tiers × 4 channel configurations × 9 mutations= 72 cases S000…S071. Mutations: absent bound, negative bound, Boolean bound, numeric-string bound, unknown policy field, unknown method, null bound, zero scale, string NaN bound. Other factors use clean first levels. Expected contract/native-parser rejection is a normal route outcome.
- Runtime: 2 tiers × 4 configurations × 8 mutations= 64 cases R000…R063. Mutations: retrieval2/-1, agreement 2/-1, support 2/-1, entropy -1, invalid SE flag. Other factors are clean. Native clipping and SE rejection remain unchanged.

Total 2,636 cases, no tuning/split. Eleven methods give 28,996 case/method rows, at most 57,992 backend calls and the same maximum support calls. One controller infer invocation is attempted per row after setup. These are Python controller calls, not transformer forwards or real retrieval queries. All authored values and exact case order are committed before execution.

## Methods

Native and warnings-only retain native loading/coercion/defaults. All other arms share strict schema checking before native loading: schema-only; bound-only; features-only; snapshot-only; bound+features; bound+snapshot; features+snapshot; Contract with all three; and conventional strict-manifest with the complete operator snapshot, required inputs and feasible declared bound. Strict-manifest has identical trusted information and is expected to tie Contract.

All arms share the same native arithmetic, owned features and fresh state. An invalid cheap tier may escalate; an invalid expensive tier abstains. No future expensive response is used in a cheap decision. Original paper result numbers never substitute for a local baseline.

## Endpoints and reference

The separate scalar oracle imports no producer policy/router/native-adapter code. It reconstructs normalization, four risk components, threshold decisions, schema, required features and snapshot conditions. Full-contract reference chooses the first eligible natively passing tier, else abstains.

A forbidden shipment emits a tier that fails the full contract or native decision. Lost admissible shipment means at least one eligible native-passing tier exists but the arm emits none of those eligible tiers. Thus blocked cheap followed by eligible expensive is not lost. Correct route additionally requires the reference's first tier. A forbidden shipment can also lose an available admissible shipment; both counts remain visible.

Report forbidden/lost shipments, correct routes, escalations, typed reasons and exact backend/support costs for every method/cohort/factor level. Zero-answer arms retain the request denominator. Conditional answer error is undefined because there are no model-correctness labels. Target for Contract: zero forbidden, zero lost, all reference routes, complete native/scalar agreement. Report conventional strict-manifest and ablation ties. There is no population CI, significance test, answer-risk reduction percentage or measured latency benefit.

## Native calibration parity

Sixteen direct get_lhat fixtures cover eight loss-table/alpha families in both threshold directions: small zero/no-feasible, larger zero, all-one, mixed, equal columns, and a 100-row one-column radius boundary at equality/adjacent representable alpha values. Use actual radius B*sqrt(log(2*m/0.05)/(2*n)), not the shorter docstring formula. Preserve conservative fallback index and returned upper bound even when infeasible. A returned threshold/index alone is not feasibility.

Sixteen calibrate_unified_thresholds fixtures are four owned 100-row families × four channel configurations: all-valid/no failures, mixed authored failures, invalid SE flags, some missing retrieval values. Here numeric null means float NaN only at the native calibration call. No pickle/provider is used. The scalar oracle reconstructs finite-floor sanitization/assigned retrieval failures, linear quantiles, SE scale/fallback, optional clipping, unique grid, loss matrix, index and policy. These labels are mechanism fixtures, not measured model errors.

Indices, keys, IDs, types, order and fallback direction must match exactly. Finite scalar values compare with atol=1e-12, rtol=1e-12. Native threshold decisions stay unrounded: an adjacent-float discrepancy is a numerical conformance failure, never rescued with tolerance. Actual native results/stdout are retained before comparison. These 32 native parity calls are separate from routing rows.

## Integrity gate

Expected artifact/contract rejection is a normal typed route. Unexpected setup/backend/scorer/loader/adapter exceptions are integrity failures. Preserve current traces, actual counts, typed errors and unattempted count; never fabricate missing rows. Such an incomplete case makes overall conclusions inconclusive. Refuse output overwrite and silent retry. Do not tune or repair scientific inputs after results.

Before scoring, authored tests cover strict keys/types, missing bound, external alpha, disabled channels, finite clipping, stale fingerprints, missing inputs, changed source bytes, omitted controls, order/count corruption and durable setup/backend failures. Bind protocol, source coverage, native bodies/licence, all owned source/tests/validators, environment and complete input inventory in Git/manifests. A parent current-byte/output-absence gate precedes scored execution. No seal or census/native-calibration study call has yet occurred.

## Application and delivery

Risk Router shows actual conformance counts, per-case receipts and a finite two-tier route animation. A separate browser what-if changes authored fields locally and executes no backend/model. Risk bars describe a declared score, not predicted correctness. Calibration figures retain infeasible and undefined states.

Before publication: actual native 390/768/1440 screenshots/controls,200/250% text, both themes, source/edit utility, keyboard/loading/empty/error/reduced-motion branches, whole-document axe with incompletes disclosed. Spoken screen reader, physical-device, OS-motion and print checks are separate. Parent reviews a public allowlist; then owned GitHub/Pages, exact CI/hosted-byte checks and one dated official mobile/desktop performance measurement. Papers, private QA, owner files and correspondence remain private. Owner reviews and sends any eventual email.
