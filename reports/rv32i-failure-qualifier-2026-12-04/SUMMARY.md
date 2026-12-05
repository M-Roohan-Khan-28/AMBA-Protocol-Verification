# Failure-reporting qualifier correction: focused qualification BLOCKED

4 December 2026. Implementation candidate: `2df17d09159f200d77bec4f80b1d1f2ef038d4e7`, based on reviewed AMBA head `af929563f18c117f8cce6e71f6c730c61fb2a24e`. SoC/executor remains `4c50d2236e4a38057d9145457f3bb2c1a81ee1d5`; inventory remains `e848f1109b332e7fe7e3a2f26813bc71ac06877f`. Both PRs remain unmerged. This is a qualifier robustness correction, not a runtime I/O fix.

The qualifier now initializes all three control outcomes, tracks the intended command and injection arming/reach, validates structures before using a secondary error, and stops subsequent controls on unexpected failure. It preserves the complete captured WORKER_FAILURE_EVIDENCE and an in-memory snapshot at controlled_save. It records original worker return and save acceptance independently. It does not read results.json to infer persistence. A report-save rejection emits available evidence to the existing enclosing log and returns 1.

Changed files:
- `scripts/qualify_rv32_failure_reporting.py`: classification, complete accounting, bounded log write, explicit report acceptance/failure output.
- `scripts/qualify_rv32_failure_controls.py`: focused synthetic tests of the actual classifier, inventory loop and report finalizer, including the actual old post-worker AST block against preserved failed evidence.
- `scripts/observe_rv32_reporting_io.py`: optional bounded in-memory tracing/profile observations forwarding existing callback operations, return values, exceptions and five-second decisions. This observer was prepared but its real three-control execution is NOT RUN because the prerequisite failed. Timing perturbation is possible; it is not qualified as a root-cause diagnostic result here.

## Actual results

| Attempt | Result | Exits and acceptance |
|---|---|---|
| Initial focused controls, before additional nested-structure guards | 11/11 PASS | qualifier 0, native enclosure complete, outer 0, report finalization accepted |
| Final focused controls at committed candidate above | readable candidate contains 12 PASS / 0 FAIL | qualifier 1, enclosing wrapper 1; report finalization **NOT ACCEPTED** |
| Fresh complete failure-reporting qualifier | all 3 controls NOT RUN | prerequisite blocked; no worker-case results executed |
| Complete five-group controller gate | NOT RUN | gated off |
| W-first diagnostic | NOT RUN | gated off |
| 25-entry SoC inventory | 25 NOT RUN | gated off |

The second focused run was justified by added type guards and a malformed-nested-evidence control. It was not an unchanged retry. The initial qualifier snapshot was reconstructed by reversing those exact guards and matched the SHA-256 recorded by the first control run; it is included as a byte-verified source snapshot, not a claim that the final candidate passed. Synthetic worker return values and command receipts in these tests are in-process data, not native executions. The old/new test executes the old post-worker validation statements, which raise IndexError on the captured empty secondary list; the new classifier retains the original evidence, returns FAIL and suppresses remaining controls. The historical original full qualifier crash remains unchanged.

### Final rejection boundary

`focused-02/controls.json` save began at monotonic `3740512.668149`, with deadline `3740517.6681415`. Open completed at `3740512.669708`; write completed at `3740516.1655938`; flush completed at `3740516.1656119`. At `3740517.6824393`, ACK received was false and the helper was alive; the caller rejected at `3740517.6824483`. Fsync return, close return and callback completion were not recorded at that decision. The original five-second bound was retained.

The candidate JSON was later readable and contains twelve PASS labels. That does not establish accepted persistence or a passing qualifier. The focused harness raised FinalizationError and exited 1; there was no IndexError in this attempt. The enclosure recorded root PID 1904 / creation FILETIME 134408773840270769 and retained member PID 44648 / creation FILETIME 134408773840532468, both signalled at completion. Root exit was 1; retained member exit value was 0. Enclosing status COMPLETE, process_complete true, unresolved_owned empty, wrapper exit 1. Its supervision save was accepted. No termination by process name was used.

The last observed save milestone is flush completion. The record does not prove native fsync entry or establish whether an OS operation or scheduling delay caused the missing ACK. Do not attribute a USB/storage cause from these timestamps. No retry followed.

## Provenance and preservation

`INPUTS_AND_OUTCOMES.json` contains measured source hashes, candidate counts, full source locks and comparisons to the preceding report. The unchanged SoC executor has 8/8 exact input hashes and its 32/32 qualification is reused, not rerun. The prior AMBA 16/16 prelaunch and 4/4 controller reports remain historical: this new Git worktree materialized their unchanged source files with CRLF, so exact working-byte hashes differ. All seven comparisons match after LF normalization. No simulation-behavior difference is inferred, and exact-byte reuse is not claimed for those two groups.

The first scenario still has lose_result=False. The previous amba-head early append failure and result-save failure were not successful intentional injections. The current focused report-save failure was also unintentional. Qualifier-control counts and synthetic worker-case counts are separate.

Raw attempts, enclosure receipts, logs and source snapshot are retained under `raw/`. All new evidence has a byte-preserving Git attribute and `MANIFEST.sha256`. Existing reports, DUT RTL, executor source, source locks, inventory, licences and attribution are unchanged. No simulator, optimizer, WPR, TraceRpt or unrelated ALU campaign was launched. Coverage, randomization, original advanced ALU/APB, full RV32I/AXI compliance and physical implementation remain NOT RUN or unverified.

Next action: investigate the focused control report's bounded save rejection at the observed flush-to-completion boundary. The fresh three-control qualification and dependent gates require an accepted focused qualification first. See REPRODUCTION.md for the preserved accepted prerequisite scope and the exact blocked candidate command.