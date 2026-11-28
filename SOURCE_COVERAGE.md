# Source coverage — Mohamed Farag

Intake on 28 November 2026. No source model inference, calibration experiment, original-author provider request or publication has occurred. Reading is distinct from reproduction.

## Central paper

UR-RAG: Unified Risk Calibration for Retrieval-Augmented Generation, Research Square v1, DOI 10.21203/rs.3.rs-9985651/v1, posted 11 June 2026. It is an unreviewed preprint. PDF 60 pages including cover, 1,312,901 bytes, SHA256 1d7ef776418071709ce8d3c08869d16ef9553af2b6210c9dba32ee09828e8fb9. All 3,361 physical extracted lines were read through EOF, including appendices and references. The retained compact view removes repeated spaces and numbers the same splitlines; it is a reading aid, not a replacement PDF. Truncated tool outputs were reread in bounded windows. Figures on physical PDF pages 13, 29 and 34 were inspected visually. Other figures were read via their text/captions only. Article CC BY 4.0 does not license every cited external dataset or model.

The paper's measured results are author reports until independently reconstructed. Original paper-scale per-example outputs and policy artifacts are not in the acquired code release. Paid generators, original GPU experiments, semantic-entropy/NLI models and13-cell cross-fit have not run locally. The article explicitly scopes its bound to fixed tier-local scores/pipeline/calibration; it does not prove the composed cascade or general distribution-shift safety.

## Supporting paper

Corpus-Supported Distractors: Auditing Retrieval-Augmented Quiz Generation Against the Stem, Preprints.org 202609.2167v1, posted 24 September 2026, also unreviewed. The complete extracted publisher page, 561 lines, was read through EOF including all displayed tables/references/figure captions and footer. The raw extraction is retained privately with its hash in analysis/root-reading-ledger.json.

Coverage limit: the extraction omits some inline and display math; direct publisher PDF download returned 403, and a native browser visit displayed an Akamai protection page. Neither was bypassed. No full mathematical or visual figure-reading claim is made for this supporting manuscript. Its role is qualitative motivation about support versus correctness, dependent denominators and filter/endpoint circularity. The proposed experiment must not depend on a missing formula or reproduce its machine-judge outcomes by assumption. The article's absent replication, control confound, detector limits and non-significant filter contrasts remain part of the reading.

The archived EVRAG Springer DOI 10.1007/978-3-032-07715-8_14 was identified in search metadata; its full text is not selected or read. No claim relies on its unexamined methods.

## Pinned code

CMU-AGAI/urrag-hallucination-detection at 02148083f935639db78eca8449979ad0d82bb266 has 88 inventoried blobs; the tree response is not truncated. Seventeen selected files, 107,661 bytes / 3,227 lines, were acquired, exact Git-blob verified and read through EOF. Per-path SHA256, Git blob, size and coverage are in analysis/artifact-acquisition.json.

The selected files are LICENSE, README.md, PIPELINE.md, pyproject.toml; ur_rag/__init__.py, crc_math.py, data.py, offline.py, online.py, metrics.py, rag_types.py, verifier.py; scripts/offline/calibrate_crag_unified.py, split_crc_ready_rag.py, eval_policy.py, posthoc/crossfit_urrag_autotune.py; and tests/test_smoke.py. The other 71 blobs were inventoried but not read. No upstream pickle was loaded, no author code executed and no heavy backend/provider instantiated at intake.

MIT permission was read in full. Any subsequently used exact bodies must retain the original notice and bind their source hashes. A partial import or extracted-function adapter must be described precisely, without claiming the unexecuted full CLI or backend. Additional reachable code must be acquired/read before execution if it becomes part of the used path.

## Observations that affect the extension

- README/PIPELINE say audit and posthoc scripts are absent, while the exact pinned tree contains those scripts. The acquired tree controls the file inventory; no unseen experiment outputs are inferred.
- get_lhat returns the most conservative grid index even when every upper bound exceeds alpha. It returns that bound explicitly; a returned threshold alone is not a feasible-risk certificate. Runtime UnifiedPolicy.passes compares risk to threshold without checking bound.
- Missing enabled support/agreement terms become inactive at inference. The controller emits warnings but may still ship. This is observable documented optional-feature behavior, not evidence that a real answer became wrong.
- The article already proposes multi-hop support composition, joint cascade calibration and cost-aware extensions. Adding those words or a generic provenance channel is not conceptual novelty.
- A useful next test can examine whether a deployment contract preserves calibration status and required feature availability across policy serialization and two-tier routing. It must compare against separate bound-only and feature-only controls, preserve valid decisions and report the abstention/cost consequences. No result or performance target is asserted before its prospective protocol and independent review.

## Current contact

The full official INI profile and AGAI homepage were read from the live-enabled connector response. The profile identifies an Assistant Teaching Professor and prints farag(through)cmu.edu; the group lists agai@cmu.edu for questions. No current opening, applicant exception, eligibility, submitted application or SOP mention is established. Direct refresh/date/hash and any additional contact-policy review must precede the owner-send draft.

## Prospective implementation review, 28 November 2026

A second reader inspected FEASIBILITY, the first protocol draft and this ledger, then the complete selected crc_math, data, offline, online and rag_types files through EOF: 1,384 physical source lines using `wc -l`. The offline section obscured by a truncated tool response was reread in bounded windows. The central/supporting paper coverage above belongs to the root reader; the second reader does not claim an additional full-paper reading.

The implementation uses complete unchanged crc_math/data/offline/rag_types modules and exact selected online AST bodies, under the retained MIT notice. The original initializer and provider/verifier imports are omitted. Source hashes, extracted AST identities and the independently reconstructed source manifest are explicit. No native pickle loader, heavy model, retrieval backend or provider is invoked. Selected native definitions are loaded during authored unit tests; that is distinct from exercising the full original application.

The prospective inputs contain 2,636 owned conformance cases, 11 methods and 32 native calibration fixtures. A separate scalar implementation reconstructs every input, route, score and declared endpoint without importing producer code. Twenty-eight authored tests passed before any census scoring. Their temporary fixtures use different identifiers and configuration values from the scientific census. Setup and backend-failure fixtures preserve typed receipts and actual original-function call counts; a test-only floating-point literal error and its first failing log remain privately recorded. Those tests establish no census outcome or answer-risk claim.

At this entry's time, the prospective input check passes, but no scientific freeze, study result directory or census execution exists. Subsequent execution must have its own dated evidence. The archived provenance-channel plan remains superseded by the bounded deployment-contract study in PROTOCOL.md.

The selected online AST inventory is exactly `_get_meta`, `_safe_float`, `_as_float_or_nan`, `_to_public_optional`, `_sanitize_retrieval_score`, `_sanitize_semantic_entropy`, `_se_is_valid_res`, `_policy_expected_features`, `_missing_feature_warnings`, `_unified_risk_if_available` and `CRAGUnifiedController`. The original class executes its own routing and warnings; the deployment proxy supplies only the declared policy veto/delegation interface. Ordinary Python frame observation counts entries into the original controller, CRC and offline-calibration bodies without replacing their functions. Previous profiling state is restored after success or exceptions.

## Owned scientific code coverage before the seal

The author inspected every authored line while implementing the files below. The parent peer reported full EOF review of the substantive implementation, tests and protocol before any scored census execution. The three blank one-line package initializers are listed explicitly rather than omitted. The independent receipt checker and scalar oracle import no producer functions. Shared input equality helpers belong to the independently implemented checker side. The current inventory is frozen only after the parent's fresh tests and current-byte/absence check.

| Owned path | Lines |
| --- | ---: |
| src/__init__.py | 1 |
| src/calibration.py | 42 |
| src/cases.py | 275 |
| src/contracts.py | 123 |
| src/evidence.py | 51 |
| src/native_adapter.py | 126 |
| src/observe.py | 28 |
| src/router.py | 171 |
| scripts/__init__.py | 1 |
| scripts/check_inputs.py | 412 |
| scripts/check_results.py | 577 |
| scripts/oracle.py | 365 |
| scripts/prepare.py | 60 |
| scripts/run.py | 244 |
| scripts/seal.py | 117 |
| tests/__init__.py | 1 |
| tests/test_contracts.py | 405 |
| tests/test_receipts.py | 302 |

The source reading above, authored tests, prospective input reconstruction, native study execution, independent outcome validation and public delivery are separate evidence states. At this point only the first three are complete.
