# RV32I controller finalization qualification and conditional inventory — BLOCKED

2 December 2026. Owner verified as `M-Roohan-Khan-28`, account ID `270144410`.

The controller acceptance gates passed at AMBA candidate `bb30fa4a19d22a2c6d37ef9c93953f2e8490d1e0`. The single conditional 25-entry run failed and was not retried. AMBA PR #23 stays draft/open and SoC PR #6 stays open; neither is merged.

## Source locks and implemented change

- AMBA starting evidence head: `695249e5c7219f3a0dee2450e4a093aa143c69ec`.
- Tested AMBA candidate: `bb30fa4a19d22a2c6d37ef9c93953f2e8490d1e0`.
- SoC DUT and executor lock: `4c50d2236e4a38057d9145457f3bb2c1a81ee1d5`; `soc_exec.py` SHA-256 `fbcb3c75cad6ec520952093de37ce17217f57fcc0c6a320cb777c134bb5b33b1`.
- Inventory revision: `e848f1109b332e7fe7e3a2f26813bc71ac06877f`; file SHA-256 `74746b5e7ac80387f348d95202dec4fa9faee0385724cf1953ac9ac4c75301d8`.
- Controller runner script revision: `6839e002b7fd58937170b24e69ebff35fe26ba5f`.

The only production change in this follow-up is journal-group attempt accounting in `qualify_rv32_controller.py`: record INCOMPLETE before launch, retain the returned receipt, and classify the actual launched outcome before parsing its log/result. A failed or incomplete launched journal group can no longer remain NOT RUN. The executor, DUT RTL, simulator inputs, inventory, deadlines and acceptance predicates are unchanged. The prior 32-case executor qualification was reused only after matching its provenance; it was not rerun. `SOURCE_LOCKS.json` records the full byte map.

## Actual outcomes

| Scope | PASS | FAIL | INCOMPLETE | NOT RUN | Native / wrapper outcome |
| --- | ---: | ---: | ---: | ---: | --- |
| Single instrumented ACK-loss control | 1 | 0 | 0 | 3 unselected | Qualifier 0, enclosing diagnostic process 0, outer wrapper 0 |
| Synthetic journal reporting controls | 3 | 0 | 0 | 0 | Controlled subject exits 1; reporting-control parent exit 0; no child processes |
| Four actual targeted controller controls | 4 | 0 | 0 | 0 | Qualifier 0, enclosing process and outer wrapper 0 |
| Complete corrected controller qualification | 5 | 0 | 0 | 0 | Qualifier 0, enclosing process and outer wrapper 0 |
| One assertion-only diagnostic | 1 | 0 | 0 | 0 | Compile, vsim, diagnostic and outer wrapper all 0 |
| One complete 25-entry inventory attempt | 3 candidate rows | 1 | 0 | 21 | Worker 1, controller 1, observer / shell 1; not accepted as an aggregate PASS |

The targeted controls executed prelaunch journal failure, intended worker failure with lost outer-report ACK, launched controller with missing outer report, and a correctly finalized intended worker failure. The actual ACK-loss parent verified worker exit 23 and complete ownership, a matching controller-local candidate hash, exactly one outer save and one suppressed ACK, no neutral completion marker, and completed enclosing log finalization. The actual marker validator executed and rejected exactly `FINALIZATION_ACK_MISSING`; the negative-control parent qualified that intended rejection. The legacy predicate comparison would accept the saved record. All four expected controller exits were 1, with process and enclosing log completion confirmed. See `targeted-controls/controls.json` and `targeted-supervision/supervision.json`.

The full controller qualifier executed the four existing journal fixture controls plus normal, intended failure, bookkeeping failure and unconfirmed-worker modes. All five groups passed, with no simulator launches. Its detailed receipts are in `controller-qualification/` and its enclosing receipt is in `complete-supervision/`. Synthetic reporting controls are separately labelled in `journal-accounting/`; they are not native lifecycle proof.

## Unchanged close boundary: failure not reproduced

`inspect_controller_close.py` observes the original locked `run_owned()` and `bounded_io()` calls without changing their acceptance rule. Only the qualifier's `FileIO.close` boundary is wrapped; the controller child imports the unchanged executor. Events remain in bounded memory until after the timed operation. The observer is restored in `finally`; it adds no timed join, retry, filesystem probe, late acceptance, or new deadline. Source hash: `94fefa5d2036b3da865049861e4c4f9eb651f179fe94cceac72448e712346dda`.

For the one actual controller-log close:

| Recorded monotonic boundary | Seconds |
| --- | ---: |
| Original caller entry / deadline | 3537515.8797319 / 3537520.879725 |
| Thread start entry / return | 3537515.8798016 / 3537515.8805745 |
| Helper thread entry | 3537515.8805024 |
| `output.close` entry / return | 3537515.8805195 / 3537515.8890921 |
| Operation completed | 3537515.8891214 |
| Event.set entry / return | 3537515.8891396 / 3537515.8891937 |
| Event.wait return, true | 3537515.8893696 |
| Original ACK observation / accepted decision | 3537515.8896392 / 3537515.8896499 |
| Later nonblocking thread observation, not alive | 3537515.8896713 |

No observations were dropped and the original 48-event cap was not reached. The `helper_run_return_boundary` marker is not used as proof of thread exit; the separate nonblocking `is_alive` observation is recorded. `diagnostic-01/close-observation.json` contains all boundaries and the original native ownership receipt. The historical enclosing close failure is **NOT REPRODUCED in this diagnostic**. No cause, implementation fix for that historical failure, or lifecycle repeatability is established.

Attempt 01's wrong-hash-path FAIL and attempt 02's enclosing-log INCOMPLETE remain unchanged in the [earlier report](../rv32i-controller-ack-closeout-2026-12-02/SUMMARY.md). Confirmed process completion is not relabelled as missing ownership or substituted for log finalization.

## Assertion diagnostic

Both controller gates passed before this diagnostic ran. It used a fresh work library, the actual locked compile inputs, `work.rv32_sva_controls`, seed `682016495`, and a single 120-second vsim cap covering automatic optimization, load and simulation. No separate optimizer budget was added. Installed `vsim -help all` documents `-stats` and `-do`; `vsim-help-options/command.log` retains that help. Diagnostic Tcl markers distinguish load completion and run entry/return, while the original runner checks the legal case and all eleven individually named negative detections.

Questa reported `Questa Altera Starter FPGA Edition-64 vsim 2025.2 Simulator 2025.05 May 31 2025`. Compile completed in 8.823 seconds, exit 0, zero errors/warnings. The assertion command completed in 12.059 seconds, exit 0, zero errors/warnings, with one legal and eleven expected negative detections. Command, tool/configuration and UVM-library hashes, PID/creation identities, image-query results, receipts, seed and input maps are in `assertion-01/diagnostic.json`. Diagnostic and outer wrapper exited 0. This was one attempt.

The earlier passing `advanced-targeted-02` UVM input SHA-256 was `2240b0a0e9c47c868e820ef5dc8a2ed2d86344bef2347997501385b280012939`; the later timeout and current diagnostic use `047265c8ef372ffb1804cda9bf6554d9a0acfb50d1cb8ee44fd9b8e1494ffe44`. The compile-input difference is preserved. The successful diagnostic does not fix or invalidate the historical assertion timeout.

## Single full inventory: failure preserved

The standard controller and locked observer ran the complete existing 25-entry inventory serially from the same clean detached AMBA candidate. The first three candidate rows passed: assertion qualification (one legal/eleven negatives), smoke (21 observations, 120 comparisons, 7 retirements, 2 accepted/completed requests), and `isa_aw_first` (351 observations, 1,012 comparisons, 235 retirements, 9 accepted/completed requests). Command durations were 5.264, 68.714 and 116.606 seconds respectively. These rows do not constitute a completed aggregate.

`isa_w_first` exceeded its 120-second command bound while its last captured phase was optimization. Its receipt is `FAIL / COMMAND_DEADLINE`, code 124, `process_complete=false`; the call returned after 125.008 seconds including cleanup. The five-second cleanup observation ended `OWNED_COMPLETION_UNCONFIRMED` for these PID/creation-FILETIME pairs:

- `51236 / 134406827389915617`
- `49628 / 134406828077324141`
- `10632 / 134406828106948375`

Each retained handle's last wait result was 258, wait error 0, exit-query API success true and output value 124. Those values are not a signalled native completion or natural simulator result. No root-cause attribution is made from the optimization message. Later read-only checks found no matching live identities; the original deadline/cleanup failure remains unchanged.

The worker subsequently failed a bounded `progress.jsonl` append acknowledgement, then its candidate-result persistence acknowledgement. `results.json` has candidate counts **3 PASS / 1 FAIL / 0 INCOMPLETE / 21 NOT RUN**, error `JOURNAL_WRITE_PREVIOUSLY_FAILED`; the failed row retains the append operation/path and `FINALIZATION_UNCONFIRMED`. The candidate-result save observed open/write completion, but at its deadline the ACK was absent and the helper was alive. Its eventual bytes do not upgrade the failed save. The worker returned 1 with confirmed process completion.

The parent returned 1 with confirmed process completion and no unresolved owned members. Its own outer-report write was acknowledged, and its neutral `finalization-complete.json` plus `CONTROLLER_FINALIZATION_COMPLETE` line exist. The locked executor emits the separate success marker only for outer exit 0; that success marker is absent, as expected for this failed run. The observer returned 1 with `EXECUTION_FINALIZATION_MARKER_MISSING`. This is not a claim that the neutral AMBA marker was missing. `full-inventory-01/` preserves the entire failed candidate/controller/observer bundle, logs, progress, exact command and captured waves.

The remaining 21 entries, including all seven fault parents and the portable baseline, are NOT RUN. No fault or portable result is filled from an earlier run. The prior failed 25-entry assertion timeout and the original incomplete `advanced-faults-01` remain separate historical evidence.

## Evidence, reproduction and limits

`COPY_MANIFEST.json` maps each copied file to its original USB path and SHA-256; `MANIFEST.sha256` maps the committed bytes. The report is scoped `-text`, preserving exact captured bytes. `SOURCE_LOCKS.json` and `POSTCHECK.json` are read-only byte checks after execution; they do not replace the failed in-run finalization or accept a candidate. Simulator build libraries and task TEMP contents are retained privately on the USB, not included in this report. No historical report is edited.

See [REPRODUCTION.md](REPRODUCTION.md) for the highest successfully qualified scope (the assertion-only diagnostic) and separate recorded commands for the failed full attempt. Functional coverage, constrained randomization, original advanced ALU/APB environments, full RV32I/AXI compliance, synthesis, timing, FPGA and hardware remain NOT RUN or unverified. Existing eleven-project and other completed releases are preserved.

Next: inspect the preserved `isa_w_first` optimization timeout, unconfirmed cleanup and accompanying journal/result acknowledgement failures under the existing limits before authorizing any further execution. No unchanged retry is queued.
