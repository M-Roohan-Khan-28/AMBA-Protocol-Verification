# RV32I controller prelaunch receipt retention — Stage 2 BLOCKED

Date: 4 December 2026 (Pakistan time). The reporting correction and its focused controls are published on the existing AMBA PR #23 branch. The complete five-group controller qualification was **not run** because an affected existing reporting control failed before its intended fixture condition. No W-first diagnostic or 25-entry SoC inventory was run.

## Scope and source identities

- AMBA starting PR head: `477c9c3af99367da8e4d8fd7d1cadbb823cfc1f0`.
- Corrected implementation commit, tested by the no-HDL controls: `8666cff8a5edac1380ff9a615b2e4564d6ec89f7`.
- Corrected runner SHA-256: `d993c8c177e5fc82eff08efa13044a34acf9184aed1dad12c32534353e7c053e`.
- New focused qualifier SHA-256: `834a1607e87210847ede82ff13e98d81dcc4af68c68bffbb9665bea127aebe6d`.
- SoC/DUT/executor lock: `4c50d2236e4a38057d9145457f3bb2c1a81ee1d5`.
- Inventory lock: `e848f1109b332e7fe7e3a2f26813bc71ac06877f`.
- The unchanged SoC executor qualification was reused, not rerun: 32/32 PASS. Its eight provenance input hashes were verified against the retained SoC checkout; the bundle and verification are preserved under `raw/reused-soc-executor-bundle/`.
- Before publication, owner identity was verified with the established GitHub CLI as `M-Roohan-Khan-28`, ID `270144410`. AMBA PR #23 was OPEN/DRAFT at the starting head; SoC PR #6 remained OPEN at `d86c1594e973404c0c207dd5f9b7a240c13c5006`. Neither PR is merged.

## Reporting correction

The old path held `run_owned()`'s receipt in a local variable and called `require()` before the parent report had retained it. A rejected receipt therefore stopped the path correctly but could be absent from the persisted report. The correction appends an in-memory observation before validation, records the full returned receipt and the four existing acceptance conditions separately, and retains operation context through the existing exception/report serializer. It records command-receipt, log-read, UTF-8-decode, and source/cleanliness-validation phases. It records whether a receipt was returned, preserves the original exception context and available structured observations, and keeps primary failures separate from later reporting/finalization errors.

The successful run-intent shape remains compatible. Rejected receipts still stop before reading their output, later prelaunch operations and worker launch remain suppressed, and the existing acceptance rules, source checks, process ownership semantics, and deadlines were not changed. This is an evidence-retention correction; it does not explain or fix the historical controller runtime, optimizer, cleanup, or finalization failures.

## Executed results

| Check | Result | Actual exits and limits |
|---|---:|---|
| New production-path prelaunch/reporting controls | 16/16 PASS | Python qualifier exit 0; 0 simulator, worker, decoder, or native execution-child launches; 1 read-only `git show` subprocess loads the old runner for the old/new control. All injected prelaunch receipts are synthetic and parent calls are in-process. |
| Existing actual controller acceptance controls | 4/4 PASS | Qualifier exit 0; each expected controller child completed with exit 1, no unresolved owned members; no simulator/decoder launch. The child exit 1 is the expected fault/control behavior, not a failing control. |
| Existing worker failure-reporting control | **BLOCKED before intended condition** | Python control process exit 1 after an uncaught `IndexError`; no native worker or simulator was launched. Its produced result says 0 PASS / 0 FAIL / 0 INCOMPLETE / 2 NOT RUN. |
| Reused SoC executor qualification | 32/32 PASS, provenance verified | Reused record; no rerun. Source revision `4c50d2236e4a38057d9145457f3bb2c1a81ee1d5`; all 8 listed file hashes match. |

The new controls independently reject bad status, incomplete process ownership, nonzero exit, and unresolved identities; reject a bad receipt at each of the four Git positions; retain earlier receipts and suppress later calls/worker launch; retain log-read, UTF-8, source-lock, and dirty-tree failures; preserve a `run_owned()` exception raised before a receipt; and retain a primary failure when a secondary finalization failure occurs. The old/new control shows the old outer report dropped a rejected receipt and the corrected report kept the complete receipt. The old implementation already rejected the run; only its evidence retention differed.

The separate existing worker failure-reporting control stopped at its `amba-head` journal `command_launch_requested` event. The event's bounded progress append returned `FINALIZATION_UNCONFIRMED` after 5.0061 seconds (`3735659.2800967` to `3735664.2861996` monotonic); no `command_receipt_observed` event was recorded, `commands` was empty, and `isa_w_first` was not reached. A later candidate-result save also returned `FINALIZATION_UNCONFIRMED` after about 5.0076 seconds (`3735664.2980974` to `3735669.30568`); open/write/flush were observed, but fsync/close/operation completion were not recorded before the acknowledgement deadline. The expected `secondary_reporting_errors[0]` was absent, so the control itself ended with `IndexError`. This is a precondition/finalization failure, not a detected DUT fault or an expected-negative PASS. Available records do not establish the underlying OS or storage cause. The complete failed attempt is retained under `raw/existing-failure-reporting-control-incomplete/`.

## Stop point and remaining work

The receipt-retention correction passed its 16 focused controls and the existing 4-case controller controls. Stage 2 as a whole remains **BLOCKED** by the existing failure-reporting control's incomplete attempt. Therefore the complete five-group controller qualification (Stage 3), W-first diagnostic (Stage 4), and complete 25-entry SoC inventory (Stage 5) are **NOT RUN**. No unchanged retry was made. The prior 4 PASS / 1 FAIL controller gate remains historical and is not replaced by these controls.

Python was 3.14.3. No simulator, optimizer, W-first run, or SoC HDL regression was launched in this task. Functional coverage, constrained randomization, the original advanced ALU/APB environments, complete RV32I/AXI compliance, synthesis, timing, FPGA, and hardware remain NOT RUN or unverified.

Raw JSON, logs, receipts, source copies, and the reused qualification bundle are in `raw/`. `SOURCE_LOCKS.json` and `MANIFEST.sha256` identify the tested inputs and published evidence bytes. See `REPRODUCTION.md` for one command reproducing the highest successfully accepted scope.
