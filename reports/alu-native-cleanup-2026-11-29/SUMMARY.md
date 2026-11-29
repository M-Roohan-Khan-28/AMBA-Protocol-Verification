# Native cleanup observation and failure-finalization qualification

**BLOCKED**. Selected lifecycle repeatability is not established; optimizer investigation remains ineligible.

Candidate `a0e7b6dcb5b0af9786edf66b10979587f134320f`; unchanged, unexecuted ALU DUT lock `d87cb160e86f50f74b2836d247d3384e0c03fdba`. [Source/input hashes](SOURCE_REVISIONS.json), [actual outcomes](RESULT.json), [diagnosis and uncertainty](DIAGNOSIS.md), [byte manifest](COPIED_ARTIFACTS.json).

The prior 23-of-24 partial failure is preserved. Its missing case was never fabricated. The first instrumented delayed-persistence diagnostic passed. A later focused cleanup-deadline control reproduced unconfirmed root exit: original and retained root handles returned WAIT_TIMEOUT despite populated exit fields, with matching identities and no API errors. The underlying native cause remains **UNRESOLVED**; no semantic cleanup fix is claimed. Native termination success, exit fields, an empty job or later PID disappearance never substitutes for timely retained-handle exit observation. [New failure measurements](provenance/native-failure-diagnosis.json).

| Execution | Recorded counts | Child/aggregate exit | Actual outer exit |
| --- | --- | --- | --- |
| native-instrumented | 1 PASS, 0 FAIL, 0 NOT RUN | 0 | 0 |
| reporting-focused | 0 PASS, 1 FAIL, 4 NOT RUN | 1 | 1 |
| reporting-controls | 2 PASS, 0 FAIL, 0 NOT RUN | 0 | 0 |
| candidate-lifecycle | NOT RUN | unavailable | unavailable |
| candidate-predicates | 79 PASS, 0 FAIL, 0 NOT RUN | 0 | 0 |
| integrated-1 | NOT RUN | unavailable | unavailable |
| integrated-2 | NOT RUN | unavailable | unavailable |

All original 24 lifecycle cases remain; inventory now contains 26 cases. Predicate qualification retains 79 independent checks. Counts are qualification cases, not HDL coverage. See each run’s raw results and finalization-timing/progress records.

[Measured reporting costs](provenance/report-cost-measurement.json): seven representative old-style full rewrites took 27.9005705 seconds of write_text time and 0.3566050 seconds serialization; one full retained object write took 3.9521815 seconds. These measurements do not prove the historical timeout’s cause.

[Exact commands and conditional reproduction](REPRODUCE.md). Functional coverage, constrained randomization, original advanced ALU/APB, simulator/optimizer work and full HDL regression remain **NOT RUN**. No synthesis, timing, FPGA, hardware, full protocol compliance or coverage-closure result is implied.

Remaining gate blockers:

- candidate-lifecycle: required evidence failed, incomplete or absent
- integrated-1: required evidence failed, incomplete or absent
- integrated-2: required evidence failed, incomplete or absent
