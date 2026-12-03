## Latest controller close observation - complete gate BLOCKED (3 December 2026)

The observed full five-group qualifier used AMBA `446d531c0dcfc541bd8172aff830f9a7a79b05bd`, SoC `4c50d2236e4a38057d9145457f3bb2c1a81ee1d5`, and inventory `e848f1109b332e7fe7e3a2f26813bc71ac06877f`. It returned **4 PASS / 1 FAIL / 0 INCOMPLETE / 0 NOT RUN**, qualifier and outer exits 1. All five qualifier-side controller-log closes were accepted under the unchanged five-second bound; specifically `failure.controller.log` completed and acknowledged with 4,991.823 ms remaining and all four rejection terms false. The prior close rejection was not reproduced in this one instrumented attempt; no fix or repeatability is established.

The gate stopped in `unconfirmed` before worker launch. The controller recorded `PRELAUNCH_GIT_OBSERVATION_FAILED:prelaunch-soc-head`; the qualifier then reported `unconfirmed:WORKER_RECEIPT_NOT_PERSISTED`. The prelaunch stdout contained the expected SoC revision, but the nested command receipt's component fields were not persisted, so the failed component cannot be isolated. This is not a passed gate. W-first and the new 25-entry inventory remain NOT RUN; no simulator was launched. The earlier 2 PASS / 1 INCOMPLETE / 2 NOT RUN record is preserved as a separate attempt.

The observer self-check accepted a normal close and rejected a controlled missing-ACK close, with qualifier/outer exit 0. All **87/87** execution input hashes matched before and after. Full observations, raw logs, receipts and reproduction command are in [the separate report](../reports/rv32i-controller-enclosing-close-2026-12-03/SUMMARY.md). No production source, executor, deadlines or inventory changed.

### Historical status (prior continuation)

# RV32I run intent and progress records

## Current RV32I journal observation ? controller gate BLOCKED (3 December 2026)

Unchanged tested candidate 446d531c0dcfc541bd8172aff830f9a7a79b05bd: one instrumented incomplete fixture passed with actual native exit 75 and all six operations accepted; historical append rejection NOT REPRODUCED. The production journal group passed 4/4, but the complete controller qualifier stopped at the intended-failure controller's enclosing log finalization: **2 PASS / 0 FAIL / 1 INCOMPLETE / 2 NOT RUN**, qualifier and outer exits 1. Worker exit 23, controller exit 1 and neutral marker were observed; enclosing log receipt remained FINALIZATION_UNCONFIRMED. No root cause established. W-first and full inventory NOT RUN. The earlier 3/3 synthetic controls use in-process worker return codes, with zero native child launches; 4/4 targeted and 32/32 executor qualification remain separate provenance-matched evidence. See [raw observations and reproduction](../reports/rv32i-journal-append-observation-2026-12-03/SUMMARY.md). No production change or retry.

### Historical status (prior continuation)

## Current RV32I reporting correction ? controller gate BLOCKED (2 December 2026)

Candidate 446d531c0dcfc541bd8172aff830f9a7a79b05bd retains command errors and receipts across reporting failures; three synthetic reporting controls and four actual targeted controller controls passed, each parent exit 0. The affected complete controller qualification failed its existing journal group (0 PASS / 1 FAIL / 4 NOT RUN, exit 1): the incomplete fixture failed a run_planned append acknowledgement before the intended abrupt-stop marker. The W-first diagnostic and fresh 25-entry inventory are NOT RUN. The earlier full attempt remains failed, executor/source lock unchanged. See [new evidence and reproduction](../reports/rv32i-wfirst-reporting-2026-12-02/SUMMARY.md). No root-cause fix or repeatability is claimed.

### Historical status (prior continuation)

## Current status — controller acceptance passed; full inventory BLOCKED (2 December 2026)

At candidate `bb30fa4a19d22a2c6d37ef9c93953f2e8490d1e0`, the four actual targeted controller controls passed 4/4 and complete controller qualification passed 5/5, each with qualifier and enclosing exits 0. The journal-group accounting now records the attempt before launch and retains its receipt even on failure; three separately labelled synthetic reporting checks passed. The executor and its five-second finalization predicate were unchanged. A one-off observer retained close-thread/ACK observations without writing inside the timed close path; the historical close failure was not reproduced.

The conditional assertion diagnostic passed one legal and eleven negative controls. The subsequent single 25-entry run is BLOCKED with candidate counts 3 PASS / 1 FAIL / 0 INCOMPLETE / 21 NOT RUN. The W-first command deadline, unconfirmed cleanup, journal append ACK and candidate persistence ACK failures are preserved. The neutral AMBA finalization marker exists; the separate locked-executor success marker is absent for the failed run. No unchanged retry was made. See the [new report](../reports/rv32i-controller-close-observation-2026-12-02/SUMMARY.md) and [reproduction scopes](../reports/rv32i-controller-close-observation-2026-12-02/REPRODUCTION.md).

### Historical ACK-scope status (earlier on 2 December 2026)

The outer-report ACK fault is now scoped to the `outer.json` save, and the qualifier records process completion separately from enclosing log finalization. The latest actual four-control run at AMBA candidate `37ac62839f9899953137d08b4a34f0c088421855` stopped with **1 PASS / 0 FAIL / 1 INCOMPLETE / 2 NOT RUN**, exit 1, before the parent marker validator. `FINALIZATION_UNCONFIRMED` remains a blocking failure; no corrected complete controller qualifier, assertion diagnostic, or 25-entry inventory was run. Details and the correct external-bundle sequence are in [the closeout report](../reports/rv32i-controller-ack-closeout-2026-12-02/SUMMARY.md) and [reproduction guide](../reports/rv32i-controller-ack-closeout-2026-12-02/REPRODUCTION.md). The prior 32-case SoC, 5/5 controller, and isolated ISA results remain historical and separate.

`scripts/run_rv32_soc.py` writes two bounded records before launching its worker.
`run-intent.json` contains the exact runner and worker arguments, working
folders, global inventory, requested selection, actual selected inventory in
execution order, full source/input SHA-256 maps, configured command and
aggregate limits, and intended output paths. Its presence means only that the
plan was durably recorded; it does not prove a worker or simulator started.

`progress.jsonl` is append-only, sequence- and run-ID-checked, capped at 256
events and 512 KiB, with each event capped at 8 KiB. Each append is flushed and
fsynced through the existing five-second bounded I/O helper. It records worker
start, command launch requests and returned receipts, case start and terminal
candidates, and the controller's acceptance observation. `PASS_CANDIDATE` is
not an accepted result. A selected case without a start is
`PLANNED_NOT_OBSERVED`; a start without a terminal event is incomplete. If a
process and all its observers are forcibly terminated, a later final receipt
cannot be promised.

The authoritative acceptance path is unchanged: the ordinary runner validates
its actual source locks, required markers, native process completion, selected
case list, result counts and exit codes; the enclosing observer validates the
final candidate/controller/observation bundle. Progress records cannot create
or repair a PASS. Functional coverage, constrained randomization and the
original advanced ALU/APB suites remain separate and are not claimed by this
runner.

The configured SoC compile, simulation, advanced, portable and enclosing
budgets remain the values in `verification/rv32_uvm/inventory.json`. No timeout
was extended by the journal.

The no-HDL journal controls are in `scripts/qualify_run_journal.py`,
`scripts/journal_fixture.py` and `scripts/journal_qualification_controller.py`.
They exercise normal completion, an exact intended nonzero failure, a handled
`KeyboardInterrupt`, and an abrupt incomplete record. They do not launch Questa,
ModelSim, or any other simulator.
