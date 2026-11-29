# Persistence acknowledgement qualification

**BLOCKED** - Integrated lifecycle repeatability is not established; ALU recovery remains incomplete.

Candidate `0d062232ffecdffd2b45c528e4aa88a1d8ade6a3`; unchanged DUT lock `d87cb160e86f50f74b2836d247d3384e0c03fdba`. [Source/input locks](SOURCE_REVISIONS.json), [decision JSON](RESULT.json), [captured-byte manifest](COPIED_ARTIFACTS.json).

The original 15-second persistence stall remains **UNRESOLVED**: the instrumented natural Git diagnostic completed successfully and did not reproduce it. No USB, filesystem, fsync or scheduler cause is inferred. The healthy diagnostic measured the legacy completion timestamp at 0.27187310019508004 s, before receipt readback 0.2718998999334872-0.2975909002125263 s and acknowledgement publication 0.29779080022126436 s. [Initial measurements](provenance/diagnosis-initial.json).

The controlled old implementation accepted a late writer completion after its explicitly shortened test acknowledgement budget. Its qualifier failed with `EXPIRED_PERSISTENCE_FALSELY_ACCEPTED` and actual outer exit 1. The correction timestamps completion after readback/hash and requires the bounded wait, exact final sequence and actual writer-thread completion before accepting acknowledgement. Durability operations and the production 15-second allowance are retained. [Old control](runs/old-ack-control/results.json), [earlier three-control run](runs/persistence-focused/results.json), [first four-control run](runs/persistence-focused-final/results.json) and [latest clock-aware controls](runs/persistence-focused-clock/results.json) remain distinct. All four input snapshots, each containing four exact source files, are preserved separately; the latest execution inputs must match the candidate.

The first four-control run recorded 3 PASS and 1 FAIL, outer exit 1. Its late-after-return case rejected an unsignalled wait that returned approximately 0.0003625 s before the absolute acknowledgement deadline (`EXPECTED_READBACK_NOT_HELD_BEFORE_ACK_DEADLINE`). The follow-up correction repeats the wait only for the remaining time to the same original deadline, with at most 64 attempts. It neither resets the clock nor increases the allowance. This measured early-return defect is separate from the unreproduced original 15-second stall. Earlier failed evidence remains unchanged.

| Run | PASS / FAIL / NOT RUN | State | Saved result exit | Actual outer exit | Owning tree complete |
| --- | --- | --- | --- | --- | --- |
| [diagnostic-instrumented](runs/diagnostic-instrumented/results.json) | 0 / 0 / 0 | finalized | 0 | 0 | True |
| [old-ack-control](runs/old-ack-control/results.json) | 0 / 1 / 0 | finalized | 1 | 1 | True |
| [persistence-focused](runs/persistence-focused/results.json) | 3 / 0 / 0 | finalized | 0 | 0 | True |
| [persistence-focused-final](runs/persistence-focused-final/results.json) | 3 / 1 / 0 | finalized | 1 | 1 | True |
| [persistence-focused-clock](runs/persistence-focused-clock/results.json) | 4 / 0 / 0 | finalized | 0 | 0 | True |
| [candidate-lifecycle](runs/candidate-lifecycle/results.json) | 18 / 1 / 4 | PARTIAL / no completion record | 1 | 1 | True |
| [candidate-predicates](runs/candidate-predicates/results.json) | 79 / 0 / 0 | finalized | 0 | 0 | True |
| [integrated-01](runs/integrated-01/NOT_RUN.json) | NOT RUN | NOT RUN | None | None | None |
| [integrated-02](runs/integrated-02/NOT_RUN.json) | NOT RUN | NOT RUN | None | None | None |

The candidate lifecycle output is **partial**, not a finalized qualification: 23 of 24 inventory cases have records. Recorded counts are 18 PASS, 1 FAIL and 4 explicitly NOT RUN. Unrecorded: `persistence-late-after-return`. An unrecorded case is not credited as executed or silently converted into a raw NOT RUN result. The saved exit field is 1; there is no `finished_utc`. The independent outer guard actually timed out and ended the runner with exit 1, confirming the owned tree ended before report packaging.

The recorded failure is `focus-ready-delayed-persistence`: `KeyError: 'process_tree_complete_seconds'`. READY was recorded at 0.5951515999622643 s; native termination returned at 1.5304518998600543 s, but root/tree completion was not observed within the existing cleanup bound. Fallback ended at 3.564432399813086 s and did not confirm completion. Persistence nevertheless acknowledged exact final sequence 4 at 4.689345499966294 s with writer-thread completion and hashes. That acknowledgement does not establish native cleanup success. No additional persistence correction is inferred from this cleanup failure.

Both integrated selections are **NOT RUN** because the mandatory candidate lifecycle prerequisite failed to complete successfully. No fresh detached integrated checkout was created or executed for this attempt.

The lifecycle inventory retains all 20 existing cases and adds 4 persistence controls (24 total). The 79 predicate checks remain separate. Both fresh detached selections must execute both required substeps at the same candidate and exit 0; standalone success never replaces either integrated result.

The persistence inventory covers fast successful final hashes; final submission while an interim fsync boundary is deliberately held; a short **test-only** acknowledgement expiry with writer completion before the helper returns to detect false late acceptance; and a separate late-after-return case that freezes the returned failure while the writer is still alive, then releases and joins it after that failed return before inspecting late files. Native Git exit 0, helper infrastructure failure, writer-thread completion and the parent qualification result are distinct fields. The expiry controls require production gate rejection, zero subsequent launches, immutable original failure and exact late hashes only after writer-thread exit. A late file/hash never upgrades an expired command. Raw operation start/return traces, sequence IDs, pending-operation snapshots and actual timings remain in the linked JSON; they are not duplicated here.

No simulator (including a version query), optimizer diagnosis, ALU smoke or full HDL regression ran. Functional coverage, constrained randomization and the original advanced ALU/APB environments remain **NOT RUN**. Prior releases, reports, source locks, RTL, licences and attribution are preserved. No synthesis, timing, FPGA or hardware claim is made.

[Actual commands and conditional fresh reproduction](REPRODUCE.md).

Remaining blockers:

- candidate-lifecycle: {'PASS': 18, 'FAIL': 1, 'NOT RUN': 4}; 1 inventory case(s) unrecorded; finalized=False, actual outer exit=1, outer timeout=True
- integrated-01: NOT RUN because the required candidate lifecycle gate did not complete successfully; no detached integrated checkout/run is claimed
- integrated-02: NOT RUN because the required candidate lifecycle gate did not complete successfully; no detached integrated checkout/run is claimed

The predicate qualifier has no `finished_utc` field in its schema; its complete 79-case result and successful outer termination establish completion.
