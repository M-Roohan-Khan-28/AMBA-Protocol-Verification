# RV32I internal-drive qualification and accepted candidate

5 December 2026 (Pakistan). This is a new declared environment execution, not a root-cause fix. The historical USB failures remain failed. No production RTL, executor, acceptance predicate or deadline changed. Only the external W-first diagnostic now forwards the two current optional prelaunch observation arguments; old signature rejection and corrected binding are recorded.

**Tested AMBA:** `5a226771de9e489e3aa7585dc505b28074a2ead1`. **SoC/executor:** `4c50d2236e4a38057d9145457f3bb2c1a81ee1d5`. Inventory revision `e848f1109b332e7fe7e3a2f26813bc71ac06877f`. Seed `682016495`. Python 3.14.3. Simulator: Questa Altera Starter FPGA Edition-64 vsim 2025.2 Simulator 2025.05 May 31 2025.

| Scope | Actual result | Native / outer exits |
|---|---|---|
| New C: executor qualification | 32/32 PASS | 0 / 0 |
| Complete controller qualification | 5/5 PASS, including four journal subcontrols | 0 / 0 |
| Isolated W-first diagnostic | 1/1 PASS; 351 observations, 1,012 comparisons; 9 accepted/completed requests, 4 W-first writes | 0 / 0 |
| Complete SoC inventory | 25/25 PASS; no FAIL/INCOMPLETE/NOT RUN | worker/controller/observer 0 / 0 / 0 |
| Assertion group (included above) | 1 legal + 11 exact expected-negative controls | simulation 0 |
| Disposable faults (included above) | 7/7 intended diagnoses, each child exits 1; parent accepts | parent 0 |
| Portable baseline (included above) | 24/24 runs; separate checker 1 legal + 8 expected negatives | worker/controller/observer 0 / 0 / 0 |

These are different units, not combined coverage. All 76 SoC and 11 AMBA execution inputs remained unchanged. The full candidate, controller, observation hashes and finalization marker were externally revalidated. There are no unresolved owned identities in the completed enclosures.

## Environment and persistence boundary

Execution checkout, required qualification inputs, native build libraries, logs, journals, receipts, results, captures and TEMP/TMP were on `C:\rk-soc-261205-f9ff5b`. Installed tools stayed in place. The independent AMBA checkout came from GitHub; the SoC checkout is a no-hardlink local clone at the exact lock. The initial text materialization was corrected to exact Git bytes before qualification. The old USB workspace was neither moved nor overwritten.

The executor was requalified because native process and persistence behavior are environment-sensitive. Prior focused 12, prelaunch 16 and observed three-control acceptance are retained as source-matched behavioral evidence, not newly executed counts. The full five-group gate exercised the actual receipt save. In its unconfirmed negative control, `worker_receipt_persisted=true` and `secondary_reporting_error=WORKER_COMPLETION_NOT_CONFIRMED`: intended child failure is retained while its required receipt is accepted. Original five-second persistence and 180-second qualifier bounds were unchanged. This accepted C: invocation does not establish a USB, OS, scheduler or antivirus cause, or general lifecycle repeatability.

## Complete measured inventory

| Case | Status | Observations / comparisons or qualification |
|---|---|---|
| assertion_qualification | PASS | 1 legal / 11 negative |
| smoke | PASS | 21 / 120 |
| isa_aw_first | PASS | 351 / 1012 |
| isa_w_first | PASS | 351 / 1012 |
| isa_simultaneous | PASS | 281 / 802 |
| isa_varying_stalls | PASS | 411 / 1191 |
| reset_aw_only | PASS | 637 / 1649 |
| reset_w_only | PASS | 637 / 1649 |
| reset_ar_pending | PASS | 642 / 1682 |
| reset_b_held | PASS | 639 / 1661 |
| reset_r_held | PASS | 645 / 1694 |
| reset_before_cpu_completion | PASS | 639 / 1664 |
| depth_one_smoke | PASS | 21 / 120 |
| depth_three_smoke | PASS | 21 / 120 |
| illegal_instruction | PASS | 7 / 50 |
| misaligned_store | PASS | 9 / 54 |
| out_of_range_store | PASS | 13 / 80 |
| fault_data | PASS | intended child exit 1 |
| fault_address | PASS | intended child exit 1 |
| fault_control | PASS | intended child exit 1 |
| fault_duplicate_write | PASS | intended child exit 1 |
| fault_duplicate_read | PASS | intended child exit 1 |
| fault_fetch | PASS | intended child exit 1 |
| fault_progress | PASS | intended child exit 1 |
| portable_baseline | PASS | 24 runs + 1/8 checker |

## Measured captures and byte policy

Six [measured figure crops](raw/figures-c/MANIFEST.json) show AW-first, W-first, simultaneous ordering, read stalls, pending-B reset and pending-R reset. They are selected from actual VCD edges; the scoreboards determine acceptance. Per-tick final-value rendering does not reconstruct delta-cycle ordering. Original capture bytes are committed with scoped `-text`, with original/committed-expected SHA-256 and newline counts explicitly recorded. [Raw copy map](RAW_COPY_MAP.json) identifies every copied artifact; no compiled libraries or machine-wide ETL/XML are published.

## Reproduction

The exact executed arguments and output destinations are in [executor intent](raw/executor-intent.json), [controller intent](raw/controller-intent.json), [W-first intent](raw/wfirst-intent.json) and [full inventory intent](raw/inventory-intent.json). Use fresh output paths and clean detached checkouts at the locks above. The final merged-source command will be published separately after guarded merges and actual validation.

## Limitations and historical evidence

Functional coverage, constrained randomization and original licence-blocked advanced ALU/APB environments remain **NOT RUN**. This bounded 31-instruction subset and single-master SRAM design does not establish complete RV32I ISA/AXI compliance, peripherals, cache/coherence, synthesis, timing, FPGA or hardware. [Previous accepted and failed attempts](https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification/blob/5a226771de9e489e3aa7585dc505b28074a2ead1/reports/rv32i-reporting-observed-2026-12-05/SUMMARY.md) are immutable. Previously denied old USB root record updates remain unapplied and those records remain stale. No merge is claimed by this premerge evidence.
