# RV32I primary failure reporting correction — controller gate BLOCKED

2 December 2026. Owner: `M-Roohan-Khan-28`, account ID `270144410`.

The focused reporting correction qualified, but requalification of the affected complete controller gate failed during the journal fixture group. The prepared W-first diagnostic and new full 25-entry run are NOT RUN. Both PRs remain unmerged; AMBA #23 remains draft.

## Preserved prior failure

The [previous full attempt](../rv32i-controller-close-observation-2026-12-02/SUMMARY.md) at `bb30fa4a19d22a2c6d37ef9c93953f2e8490d1e0` remains failed with 3 candidate PASS, 1 FAIL, 0 INCOMPLETE, 21 NOT RUN. `isa_w_first` started at monotonic 3545847.6955356 and reached its 120-second deadline at 3545967.6955356. Cleanup entered at 3545967.6958835; termination was requested successfully at 3545967.696915. At the last cleanup snapshot, root PID/creation `34720/134406827388430738` was signalled (wait 0) and the exit query succeeded with value 124. Three retained descendants (`51236/134406827389915617`, `49628/134406828077324141`, `10632/134406828106948375`) were unsignalled (wait 258, error 0), despite successful exit queries returning 124. Native root termination is observed; the unsignalled descendants and a natural completed simulator outcome are not established. Cleanup remained `OWNED_COMPLETION_UNCONFIRMED`; job close succeeded at 3545972.7022029. Later absence does not establish timely completion.

The subsequent journal append failed its ACK; the later append attempt replaced that error with `JOURNAL_WRITE_PREVIOUSLY_FAILED`. The candidate result save entered at 3545977.7207587, opened at 3545979.8534551 and wrote at 3545979.8536157; the ACK wait returned false at 3545982.723895 with helper alive. The actual worker/controller/observer exits were 1/1/1. The neutral AMBA `finalization-complete.json` exists and was acknowledged; the separate success-only marker is absent for the failed outcome. These historical results and files are unchanged.

## Correction

Tested candidate `446d531c0dcfc541bd8172aff830f9a7a79b05bd`, derived from reviewed evidence head `c56d31f137d9157efdcd6f83aa683a6f6e592814`.

- `scripts/run_rv32_soc.py`: retain the original command exception and receipt even when failure journaling raises, attach structured secondary errors using `exception_record`, do not attempt failure emits once the journal is broken, and keep the result-save failure separate in `WORKER_FAILURE_EVIDENCE` in the owned worker log. The controller reads that diagnostic from a completed nonzero worker, without accepting its candidate. Fault-child receipts are retained before journal emission, and portable command receipts are retained even when reporting fails. A journal/persistence failure remains a nonzero result.
- `scripts/run_journal.py`: expose the existing broken state through a read-only property; no change to bounded I/O, deadlines or append behavior.
- `scripts/qualify_rv32_failure_reporting.py`: focused synthetic reporting qualification using actual production worker and journal, synthetic command/provenance inputs, and the locked bounded missing-ACK control.

SoC DUT/executor remains `4c50d2236e4a38057d9145457f3bb2c1a81ee1d5`. Inventory remains `e848f1109b332e7fe7e3a2f26813bc71ac06877f`. `PROVENANCE.json` verifies 87 source files against Git blobs: only the two runner/journal inputs changed from the previous campaign; all SoC, HDL, inventory and four external qualification bundle hashes match. The prior 32/32 executor qualification remains applicable to these identical executor inputs. Prior assertion success remains historical evidence for unchanged HDL/assertion inputs; no repeat assertion run occurred. Both controller qualifiers consume changed runner/journal bytes and were therefore requalified once.

## Actual qualification

| Scope | PASS | FAIL | INCOMPLETE | NOT RUN | Exit |
| --- | ---: | ---: | ---: | ---: | --- |
| Synthetic failure-reporting controls | 3 | 0 | 0 | 0 | Qualifier 0; each subject worker 1 |
| Four actual targeted controller controls | 4 | 0 | 0 | 0 | Qualifier / enclosing wrapper 0 / 0 |
| Complete affected controller qualification | 0 | 1 | 0 | 4 | Qualifier / enclosing wrapper 1 / 1 |
| Selected W-first HDL diagnostic | 0 | 0 | 0 | 1 | NOT RUN |
| New full serial inventory | 0 | 0 | 0 | 25 | NOT RUN |

All three reporting controls preserved `COMMAND_DEADLINE`, the synthetic command receipt, and the structured `JournalOperationFailure` for the actual append with intentionally suppressed ACK. Each retains 0 PASS / 1 FAIL / 0 INCOMPLETE / 1 NOT RUN as the subject counts and no later case launch. In two controls the synthetic cleanup status was `OWNED_COMPLETION_UNCONFIRMED` with a retained unsignalled identity. In the third, the candidate save actually wrote bytes but its acknowledgement was deliberately suppressed; the worker still exited 1, the `result_persistence_error` is separately recorded with bounded I/O observations, the original error remains `COMMAND_DEADLINE`, and the candidate remains `CANDIDATE_ONLY`. The negative control parent passed 3/3. These are synthetic command/cleanup receipts and real controlled reporting operations, not a native cleanup qualification or a root-cause explanation. Files: `reporting-controls/qualification.json` and each control's worker log/results/progress.

The requalified actual targeted acceptance controls returned 4/4, including actual parent `REJECTED:FINALIZATION_ACK_MISSING`, with qualifier and wrapper exit 0. No simulator launch occurred. The complete controller requalification stopped in `existing_journal_controls`: its nested journal fixtures recorded **3 PASS / 1 FAIL / 0 NOT RUN**, nested exit 1. The `incomplete` mode never reached its intended abrupt-stop marker/exit 75. Its initial `run_planned` append raised a real `JournalOperationFailure` caused by `FinalizationError('FINALIZATION_UNCONFIRMED')`; eventual progress bytes contain sequence 1 but no case start. Reconciliation is `PLANNED_NOT_OBSERVED` and the qualifier rejected `INCOMPLETE_RECONCILIATION_MISMATCH`. Native fixture process and enclosing journal qualifier both completed with exit 1. The complete controller group was correctly accounted as FAIL, not NOT RUN: 0 PASS, 1 FAIL, 0 INCOMPLETE, 4 NOT RUN; actual qualifier/outer exits 1. The raw traceback does not retain the individual bounded-I/O observations for that failed append. No specific cause or causal link to the reporting correction has been established. The new failure is preserved, with no unchanged retry.

## W-first diagnostic prepared but blocked

AW-first and W-first used a single compiled work library in `full-inventory-01`, `work.rv32_soc_uvm`, seed 682016495, depth 1024, identical ISA and golden inputs and 120-second command budget. Their recorded argument vectors differ only in `-gSCENARIO=1` vs `=2` and VCD destination; the W-first log ends during optimization, before established simulation progress. The preserved post-failure library has `@_opt` 25 files/79,577,969 bytes, `@_opt1` 24 files/79,819,217 bytes and `@_opt2` 24 files/79,819,538 bytes; lock records are retained. This snapshot cannot show the precise historical optimization phase or cause. AW-first's observed command elapsed 116.606 seconds; W-first returned after 125.008 seconds including cleanup. Do not infer a functional AXI deadlock from these facts.

`wfirst_diagnostic.py` is a prepared external observer, syntax checked only, NOT RUN. It would observe the actual production parent/worker, with an explicitly recorded diagnostic worker entrypoint; reuse the previously verified installed-tool `-stats` and `-do` options, mark load/run boundaries, observe executable identity and bounded journal operation ACKs in memory, and keep the locked executor/save observations and normal parent acceptance. No work library was created for this diagnostic, no simulator/optimizer was launched, and no source/tool hash is claimed as a new simulator-run observation. A new library would differ from the historical reused state. No speculative RTL/stimulus change or timeout increase was made.

The prerequisite gate failed, so the W-first diagnostic and complete inventory were suppressed. No new HDL execution, fault campaign or portable result. Coverage, constrained randomization, original advanced ALU/APB, full ISA/AXI compliance, synthesis, timing, FPGA and hardware remain NOT RUN or unverified.

See [REPRODUCTION.md](REPRODUCTION.md) for the current highest successfully qualified scope and exact candidate. Next: diagnose the preserved `run_planned` append ACK failure in the journal fixture group under unchanged limits before authorizing W-first execution. Do not repeat the failed qualifier unchanged.
