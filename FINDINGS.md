# The combined checks tied the strict manifest

Contract and a conventional strict-manifest control chose the same route, with the same call counts, in all 2,636 authored cases. Both retained 476 contract-admissible shipments, emitted no shipment outside the declared contract, and lost no available admissible shipment. The combined checks made 363 more expensive-tier calls than the native control.

This is a deployment-contract conformance result. It establishes neither improved answer correctness nor a new risk-control method. The inputs, response strings, auxiliary values and calibration labels are authored. The experiment executed the licensed native Python controller and calibration functions, with no LLM, retrieval or provider call. It does not reproduce the central paper's reported performance.

## Actual routing outcomes

Each method processed the same 2,636 requests. A contract-admissible shipment must satisfy the shared strict schema, feasible declared bound, enabled input requirements, operator snapshot and native threshold decision. The reference prefers cheap, then expensive, then abstains. A rejected cheap tier followed by an eligible expensive shipment is preserved rather than counted as lost.

| Method | Shipments | Outside contract | Lost admissible | Correct first route | Expensive calls |
| --- | ---: | ---: | ---: | ---: | ---: |
| Native | 1,411 | 1,033 | 98 | 1,603 | 2,099 |
| Warnings only | 1,411 | 1,033 | 98 | 1,603 | 2,099 |
| Schema only | 1,411 | 1,005 | 70 | 1,631 | 2,127 |
| Bound only | 986 | 550 | 40 | 2,086 | 2,297 |
| Features only | 886 | 480 | 70 | 2,156 | 2,302 |
| Snapshot only | 1,071 | 605 | 10 | 2,031 | 2,297 |
| Bound + features | 636 | 200 | 40 | 2,436 | 2,402 |
| Bound + snapshot | 714 | 238 | 0 | 2,398 | 2,399 |
| Features + snapshot | 686 | 220 | 10 | 2,416 | 2,402 |
| Contract | 476 | 0 | 0 | 2,636 | 2,462 |
| Strict manifest | 476 | 0 | 0 | 2,636 | 2,462 |

“Outside contract” is an authored specification endpoint. It is not a count of hallucinations or incorrect answers. The native controller already emits missing-feature warnings; the warnings-only arm intentionally has identical routing. The schema and individual-check ablations show where each declared engineering condition matters, rather than providing a stronger scientific baseline than strict-manifest validation.

## The cost was more escalation

Every arm made 2,636 cheap backend calls. Native made 2,099 expensive calls and 4,735 support calls; Contract and strict manifest each made 2,462 expensive calls and 5,098 support calls. Thus both strict methods added 363 expensive and 363 support calls. These are actual calls to scripted Python backends and an authored numeric scorer. They are not measured token, money or deployment-latency costs.

The complete run took 15.566385 seconds on the shared local machine. That number includes this implementation's receipt writing and is descriptive; there is no isolated timing experiment or speedup claim.

## Calibration parity retained infeasibility

All 16 direct CRC fixtures and all 16 native offline-policy calibration fixtures agreed with the separately implemented scalar reconstruction. Indices and ordering matched exactly; finite scalar comparisons used the frozen absolute and relative tolerance of 1e-12. No numerical disagreement was discarded or repaired.

Six direct fixtures returned an explicit infeasible bound while still returning a fallback index. In the small all-zero fixture, eight examples and one grid column produced index 0 with bound 0.48016139565996035, exceeding alpha 0.01. The index exists; feasibility does not follow from its existence. The equality and immediately adjacent alpha fixtures also remained in the fixed suite.

Offline-policy parity covered retrieval normalization, the missing-retrieval floor and assigned failure, SE scaling/fallback, optional components, unique grids and threshold selection. This checks arithmetic on authored values. It does not validate a real signal's fidelity or the statistical assumptions of a deployed RAG pipeline.

## Evidence and limits

The complete census contains 2,500 declared factor-product cases, 72 schema boundary cases and 64 runtime boundary cases. All 28,996 case/method rows and 32 calibration jobs completed without an unexpected setup/runtime failure. Original Python body counters recorded 28,996 controller entries, 32 CRC entries and 16 offline-calibration entries. There were zero model forwards and provider calls.

The frozen independent checker reconstructed every input and checked every saved route, score, warning, trace, source identity, call count, cohort and factor-level endpoint. The parent performed a second complete recount and obtained the same report. All 34 pre-score scientific files remained unchanged.

Strict-manifest validation is a same-information control, and its exact tie is the main finding. The snapshot is a trusted local declaration; it does not authenticate an external backend. The contract does not establish semantic support, actual calibration quality, answer truth, distribution-shift robustness or a composed-cascade risk guarantee. There is no sampled-population confidence interval. All public application replays and browser what-ifs retain those boundaries.
