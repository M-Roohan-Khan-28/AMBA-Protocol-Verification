# Observed RV32I controller log finalization - BLOCKED

Date: 3 December 2026 (Pakistan time). The existing five-group controller qualification was observed once with a bounded close observer. No RTL, executor, fixture, acceptance predicate, deadline, inventory, or source lock was changed.

## Revisions and provenance

- AMBA implementation used by the run: `446d531c0dcfc541bd8172aff830f9a7a79b05bd`.
- SoC DUT/executor lock: `4c50d2236e4a38057d9145457f3bb2c1a81ee1d5`.
- Inventory: `e848f1109b332e7fe7e3a2f26813bc71ac06877f`.
- PR #23 was OPEN/DRAFT at `0288e52ce177ee6d83355019ce5657de13c6b917` before evidence publication; SoC PR #6 remained OPEN at `d86c1594e973404c0c207dd5f9b7a240c13c5006`.
- The post-run byte check matched all **87/87** execution inputs to the precheck, expected hashes, Git blobs and working bytes. Both test source worktrees were clean. See `source-inputs.json` and `POSTCHECK.json`.
- Python: `Python 3.14.3`. Simulator launches: **0**. All group commands ran serially; enclosing deadline 180 seconds, journal command 90 seconds, controller commands 120 seconds, file-close bound 5 seconds.

## Result

The observer captured the actual production qualifier in its normal five-group order. Aggregate counts were **4 PASS / 1 FAIL / 0 INCOMPLETE / 0 NOT RUN**. Qualifier exit **1**; outer wrapper exit **1**. The outer process completed. This result does not pass the complete gate.

| Group | Recorded result | Controller/process outcome |
|---|---|---|
| `existing_journal_controls` | PASS, 4/4 | command exit 0, process complete |
| `normal` | PASS | controller exit 0, worker exit 0 |
| `failure` | PASS as intended controlled-failure case | controller exit 1; worker native exit 23; complete receipt and finalization marker |
| `bookkeeping` | PASS as intended reporting-control case | controller exit 1; failure record `JOURNAL_SEQUENCE_INVALID` retained |
| `unconfirmed` | FAIL | controller exit 1 before worker launch: `PRELAUNCH_GIT_OBSERVATION_FAILED:prelaunch-soc-head`; qualifier diagnostic `unconfirmed:WORKER_RECEIPT_NOT_PERSISTED` |

The raw `unconfirmed/prelaunch-soc-head.log` contains the expected SoC revision `4c50d2236e4a38057d9145457f3bb2c1a81ee1d5`. The controller's original condition requires the nested `run_owned` receipt to satisfy `status == COMPLETE`, `process_complete is True`, `exit_code == 0`, and no unresolved owned members. The receipt values for that specific prelaunch command were not persisted, so the rejecting term cannot be isolated. The controller did not request or observe a worker launch; there is no worker native exit for that mode. This is the current gate blocker. It is distinct from an enclosing log close rejection.

## Enclosing log-close observations

The observer recorded five qualifier-side `FileIO.close` calls. All five were **ACCEPTED** under the original `bounded_io` result and 5-second deadline. Each ACK was received, the thread was no longer alive when observed, all four rejection terms were false, and there were zero dropped observations or instrumentation errors. Exact original observations are in `raw/observer.json`; complete raw output and receipts are in `raw/complete-supervision/command.log` and `raw/controller-qualification/`.

| Qualifier output log | Result | Completed | ACK | Decision | Remaining at decision | Rejection terms |
|---|---|---:|---:|---:|---:|---|
| `existing-journal-controls.outer.log` | ACCEPTED | 3616936.3890840 | 3616936.3890987 | 3616936.3894292 | 4991.419 ms | `not_received=False`, `completion_missing_or_late=False`, `ack_missing_or_late=False`, `caller_decision_late=False` |
| `normal.controller.log` | ACCEPTED | 3616939.3746529 | 3616939.3746783 | 3616939.3749187 | 4992.314 ms | `not_received=False`, `completion_missing_or_late=False`, `ack_missing_or_late=False`, `caller_decision_late=False` |
| `failure.controller.log` | ACCEPTED | 3616942.1913506 | 3616942.1913616 | 3616942.1916312 | 4991.823 ms | `not_received=False`, `completion_missing_or_late=False`, `ack_missing_or_late=False`, `caller_decision_late=False` |
| `bookkeeping.controller.log` | ACCEPTED | 3616945.4309516 | 3616945.4309692 | 3616945.4312611 | 4987.371 ms | `not_received=False`, `completion_missing_or_late=False`, `ack_missing_or_late=False`, `caller_decision_late=False` |
| `unconfirmed.controller.log` | ACCEPTED | 3616953.1734754 | 3616953.1734944 | 3616953.1738000 | 4993.996 ms | `not_received=False`, `completion_missing_or_late=False`, `ack_missing_or_late=False`, `caller_decision_late=False` |


For the previously failing `failure.controller.log`, the close returned and was accepted: completion `3616942.1913506`, ACK `3616942.1913616`, decision `3616942.1916312`, deadline `3616947.1834537`; the decision had about **4,991.823 ms** remaining. The controlled worker's native exit 23, controller exit 1, and enclosing log close were all observed. The earlier `FINALIZATION_UNCONFIRMED` close rejection was **NOT REPRODUCED** in this one instrumented attempt. This does not establish a fix or repeatability, and it gives no cause for the earlier rejection.

The observer's bounded self-check separately accepted a normal close and rejected the intentional missing-ACK control with `FINALIZATION_UNCONFIRMED`; its qualifier and outer exits were 0. This establishes that the observer records both outcomes for the control path. Line tracing and observation add timing overhead; the original helper return/exception, deadline, wait, and acceptance predicate remained authoritative. No later completion upgraded a rejected outcome.

## Stop point and limitations

The observed complete qualification **FAILED** because `unconfirmed` did not reach its intended worker run. Do not treat the close observations as a controller-gate pass. W-first and the new 25-entry inventory were **NOT RUN**; no simulator or optimizer was launched. The previous 2 PASS / 1 INCOMPLETE / 2 NOT RUN attempt remains unchanged as historical evidence.

Functional coverage, constrained randomization, the original advanced ALU/APB suites, complete RV32I/AXI compliance, synthesis, timing, FPGA and hardware remain NOT RUN or unverified. No supported root-cause correction or lifecycle repeatability is established.

## Reproduction

The exact full-gate launch argv, receipts and observed results are preserved in `raw/LAUNCH.json`, `raw/LAUNCH_RETURN.json`, `raw/complete-supervision/` and `raw/controller-qualification/`. The highest successfully accepted production group was the 4/4 journal group; its one-command reproduction is in [REPRODUCTION.md](REPRODUCTION.md). No unchanged complete-gate retry is implied.
