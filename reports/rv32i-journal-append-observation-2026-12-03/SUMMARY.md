# RV32I initial journal append observation and production controller qualification — BLOCKED

Date: 3 December 2026 (Pakistan). Owner verified: `M-Roohan-Khan-28` / `270144410`.

The one focused instrumented incomplete fixture passed. The historical initial append rejection was not reproduced. The subsequent production journal group passed 4/4, but the complete five-group controller qualifier stopped at the intended-failure controller's enclosing log finalization. No new HDL was run.

## Immutable inputs and prior evidence

- Reviewed AMBA evidence head: `f87014fc53d0aec9b636e0c5bce86a336e995b56`.
- Exact tested implementation: `446d531c0dcfc541bd8172aff830f9a7a79b05bd` (clean detached checkout).
- SoC DUT/executor: `4c50d2236e4a38057d9145457f3bb2c1a81ee1d5`; `soc_exec.py` SHA-256 `fbcb3c75cad6ec520952093de37ce17217f57fcc0c6a320cb777c134bb5b33b1`.
- Inventory revision: `e848f1109b332e7fe7e3a2f26813bc71ac06877f`.
- SoC PR #6 head: `d86c1594e973404c0c207dd5f9b7a240c13c5006`.

All 87 previous execution input hashes matched actual Git blobs and working bytes before and after. The external four-file qualification bundle and its source map matched all prior hashes (`PRECHECK.json`, `POSTCHECK.json`). The 32-case executor qualification remains applicable to the identical executor inputs. The three prior synthetic reporting controls and four actual targeted controller controls were not rerun, since their production inputs and acceptance paths did not change. Precisely, the three synthetic controls' `worker_exit` fields record in-process worker return codes, with **zero native child launches**. Their recorded qualifier pass remains unchanged. Earlier assertion evidence, W-first timeout and candidate-only rows also remain unchanged.

The [prior complete qualification failure](../rv32i-wfirst-reporting-2026-12-02/SUMMARY.md) remains 0 PASS / 1 FAIL / 4 NOT RUN, outer exit 1. Its incomplete fixture threw `JournalOperationFailure` from `FinalizationError('FINALIZATION_UNCONFIRMED')` during the first `run_planned` append, before its intended abrupt-stop marker and exit 75. Native exit was 1; progress reconciled to `PLANNED_NOT_OBSERVED`. The retained trace did not expose the specific rejecting predicate. Event bytes observed later did not establish timely acknowledgement or operation completion. No underlying filesystem, fsync or scheduler cause is identified.

## One focused diagnostic

`observe_incomplete_fixture.py` imports the actual production `journal_fixture.main` and uses task-local line tracing for the existing callback and `bounded_io` function during each journal operation. The original executor, journal, stream calls, fsync, deadline/decision predicate and intended fixture are unchanged. The trace records line-entry boundaries (not instrumented native API internals), the actual decision locals immediately before the timeout predicate, and the original bounded helper observations. A rejected operation preserves `JournalOperationFailure.operation_context` including nested structured observations; it is reported to the owned log rather than recursively through a broken journal. The diagnostic flushes once after the intended abrupt-stop marker and invokes the original `os._exit(75)`; its time is inside the same eight-second command budget. No extra file probe, retry or wait is introduced in the measured operation. Trace overhead is a difference from the historical uninstrumented run. No production change was necessary or justified.

`run_one_incomplete.py` invokes exactly one actual incomplete fixture under the unchanged owned executor, 8-second command budget and normal 5-second cleanup/finalization limits. It validates the expected native exit, process and log completion, exact marker, absence of candidate, incomplete reconciliation and diagnostic observations; its qualifier exit is independent of the intended native exit. Literal command, source hashes, receipt and all observations are in `focused-incomplete/qualification.json` and `fixture.log`. Diagnostic source SHA-256 `a849117b43c69f1e20b6f4fe2b4ec58a7202722460f2d59418bf01b7afb5ef55`; launcher SHA-256 `2c85102435c7be048de9c87cc82f263bc26a86567c6abfec0c92d6f490ae952a`.

Observed **PASS**, native exit **75**, qualifier / outer shell exit **0**, process complete, unresolved identities empty. All six operations (create, intent, four appends) accepted, no observation drops, exact `FIXTURE_ABRUPT_STOP_AFTER_DURABLE_START` marker, no fixture candidate, reconciliation `INCOMPLETE_NO_TERMINAL`. The command receipt spanned 3.4854823 seconds. All four timeout predicate terms were false for every operation; no operation exception. This fixture's intended abrupt-stop result was qualified; its journal never authorizes a candidate PASS.

First `run_planned` append, actual monotonic seconds:

| Boundary | Observed time |
| --- | ---: |
| Original caller / deadline | 3614968.1367845 / 3614973.1367811 |
| Before helper `thread.start()` | 3614968.1368126 |
| Original worker operation start | 3614968.1370527 |
| Before open / next statement (write) | 3614968.1370708 / 3614968.1371975 |
| Before flush / before fsync | 3614968.1372923 / 3614968.1372951 |
| After fsync / before context exit | 3614968.1436701 |
| Callback return boundary after file close | 3614968.1495694 |
| Actual `completed_at` / `ack_at` | 3614968.1495824 / 3614968.1495972 |
| Original ACK emission entry / return | 3614968.1495994 / 3614968.1496423 |
| Actual `decision_at` (wait returned true) | 3614968.1497657 |
| Original caller decision, accepted | 3614968.1500314 |

The original helper's ACK-received observation was true and its thread was not alive at that observation. No rejected predicate was observed. The whole first append wrapper elapsed about 13.47 ms. Line boundaries bracket calls; individual OS API internals are not independently traced. The historical failure is **NOT REPRODUCED** in this one observation, not repaired or shown repeatable. No change to production executor or deadline was made.

## One complete production controller gate

After the focused control passed, ran the existing five-group qualifier once at the same clean detached candidate with the **unmodified production fixture**, original 90-second journal-group / 180-second enclosing budgets. The results are separate from the diagnostic.

| Scope | PASS | FAIL | INCOMPLETE | NOT RUN | Exit(s) |
| --- | ---: | ---: | ---: | ---: | --- |
| Focused instrumented fixture | 1 | 0 | 0 | 0 | Native 75 (expected), qualifier/shell 0 |
| Production journal group | 4 | 0 | 0 | 0 | Actual child exits 0, 23, 130, 75; qualifier 0 |
| Complete controller qualification | 2 | 0 | 1 | 2 | Qualifier / enclosing wrapper 1 / 1 |
| W-first diagnostic | 0 | 0 | 0 | 1 | NOT RUN |
| New full inventory | 0 | 0 | 0 | 25 | NOT RUN |

The production journal cases `normal`, `failure`, `interrupt`, `incomplete` all passed their exact reconciliation predicates and native completion. The complete gate accepted `existing_journal_controls` and `normal`, then stopped at `failure`. `bookkeeping` and `unconfirmed` were NOT RUN. Diagnostic: `failure:CONTROLLER_PROCESS_COMPLETE_LOG_FINALIZATION_INCOMPLETE:FINALIZATION_UNCONFIRMED`.

The intended-failure worker receipt is COMPLETE, native exit 23, process complete, unresolved identities empty. The controller's saved `outer.json` reports exit 1, primary `CONTROLLED_WORKER_FAILURE`, no secondary reporting/finalization error, candidate-only acceptance. The neutral marker exists and its hash matches the outer report, and the candidate hash matches the local candidate (`POSTCHECK.json`). The controller process also exited 1 and was completely observed; the enclosing qualifier receipt itself is FAIL, `process_complete=true`, `job_active_observed=0`, unresolved identities empty, `FINALIZATION_UNCONFIRMED`. Native root PID/creation `50872/134407518940170780`; process completion at 3615012.7088222, job closed successfully at 3615012.7091761, receipt finished at 3615017.7207476. The finalization marker and later readable log do not substitute for the actual enclosing log-close decision. The existing receipt does not retain the individual close/ACK observations or which timeout predicate was true. This is a distinct failed acceptance gate; its cause is unresolved. The actual parent stopped before accepting the intended-failure controller. The complete qualifier and outer wrapper both exited 1, with the qualifier process itself completely observed. No unchanged retry.

## Closeout

AMBA PR #23 remains draft/open and SoC PR #6 remains open; no merge or SoC source/pin change. Only local diagnostic helpers and new documentation/evidence are added. The historical failure reports, work libraries and source locks remain intact. See [REPRODUCTION.md](REPRODUCTION.md) for the highest successfully qualified scope executed in this continuation. The prepared W-first diagnostic and full 25-entry inventory are NOT RUN because the complete gate failed. No simulator, optimizer, ALU recovery, coverage, constrained randomization or original advanced ALU/APB run. Full ISA/AXI compliance and physical implementation remain unverified.

Next: investigate the intended-failure controller's enclosing log-close rejection at the actual complete-gate boundary with the existing five-second limit and exact decision observations; no W-first execution until that gate passes. No speculative source correction or unchanged retry is authorized by this report.
