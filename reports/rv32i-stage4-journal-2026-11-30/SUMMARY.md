# RV32I Stage 4 run-journal qualification and isolated attempt

**Status: BLOCKED.** This report supplements the earlier `advanced-faults-01` record; it does not replace or upgrade that incomplete attempt. PRs remain open and unmerged.

## Locked sources and prior qualification

- AMBA runner/journal source attempted: `483e3505371578fce0214c66716d38e2e9ce7e15`.
- SoC source: `4c50d2236e4a38057d9145457f3bb2c1a81ee1d5`.
- The reused 32-case no-HDL qualification bundle records the same SoC revision and **32 PASS, 0 FAIL, 0 NOT RUN**; it was not rerun.
- Journal fixture qualification v7: **4 PASS, 0 FAIL, 0 NOT RUN**, simulator launches **0**, observed worker/controller/outer exits **0/0/0** and owned completion confirmed. Controls cover normal completion, intended failure (fixture exit 23), controlled interruption (130), and abrupt interruption (75) reconciled as `INCOMPLETE_NO_TERMINAL`; no result/PASS was invented for the abrupt case. Raw v7 records are in `no-hdl-qualification/`.
- The journal helper and fixture hashes in the v7 qualification record are `run_journal.py` `703a3ea5f8949bd9a04ce8f6d22deae14f87ee1194c61f1226ed503c4723ac4b` and `journal_fixture.py` `c0b72e751f2adb7b53ff2dff8eb1d70a4796644b60058ec0c287fe6a84cf0641`. V7 preceded the final runner-only source/input reconciliation patch; that later patch's first execution is the failed isolated attempt below.

## One isolated `isa_varying_stalls` attempt

Run ID `e7d3d547abcb449781c0df4331b4b108`; global inventory has 25 names, requested and selected inventory were exactly `isa_varying_stalls` (scenario 4, program `isa`, depth 1024), seed `682016495`. The other 24 entries were not selected and remain **NOT RUN** in this attempt. Intent was recorded before launch. Worker input reconciliation passed: all 76 SoC, 11 AMBA and 4 qualification-bundle SHA-256 values matched the prelaunch intent and still match the source trees/bundle after execution.

- Simulator: Questa Altera Starter FPGA Edition-64 `vsim 2025.2 Simulator 2025.05 May 31 2025`.
- `vlib` exit 0; compile exit 0, 0 errors/0 warnings.
- Simulation command exit 0 and process completion observed, but the functional case failed its required result marker. The log records `SOC_UVM_COUNTS` with 281 observations, 801 comparisons, 235 retired, 9 accepted/completed, and zero stalls on AW/W/B/AR/R. `SOC_UVM_ACCOUNTING` likewise records all channel stall counts as zero. UVM emitted one fatal: `[SOC_STALL_INVENTORY] channel stall missing`; the required `SOC_UVM_PASS scenario=4` marker is absent. This run does not establish whether the stimulus schedule or a design behavior prevented stalls.
- Selected worker candidate counts: **0 PASS, 1 FAIL, 0 INCOMPLETE, 0 NOT RUN**; case diagnostic `MISSING_REQUIRED_MARKER`; acceptance `CANDIDATE_ONLY`.
- Inner runner `outer.json`: **FAIL**, `outer_exit=1`, `worker_exit=null`, error `name 'RunJournal' is not defined`, progress reconciliation `JOURNAL_SEQUENCE_INVALID`; no accepted final result.
- Progress has 24 records but duplicate sequence `3`. The worker persisted its terminal candidate; the parent then failed while constructing a `RunJournal` for receipt/finalization. The outer exception path appended with a stale sequence counter, so reconciliation rejected the stream.
- The enclosing `observe_execution.py` reported `EXECUTION_FINALIZATION_MARKER_MISSING`, actual controller exit **1**, process complete **true**, unresolved owned processes **none**. The worker's native process exit was **NOT RECORDED** in the outer bundle. No task-owned runner or simulator remained at inspection.
- The failure occurred well inside the 3,600-second observer/advanced bound. Compile and simulation retained their existing 120-second bounds. No timeout cause is claimed.

This attempt is a failure, not a passing run-journal result. The 25-case complete suite, all other SoC cases, fault campaigns, wave analysis and full detached aggregate are **NOT RUN**. Do not retry this case unchanged or splice it with the old targeted result. The earlier `advanced-faults-01` remains `isa_varying_stalls` **INCOMPLETE**, with the other entries NOT RECORDED; its historical cause remains unresolved.

## Exact command used

See `COMMAND.txt`. It is the actual command used with fresh detached clones at the revisions above and a fresh output directory. The consumed output directory is `D:\rk-soc-261130-9d6c42\journal-261130-887b8f06\isolated-isa-v1`; do not reuse it.

## Evidence and byte policy

Raw intent, append-only progress, candidate results, outer/observer records, command logs and the generated VCD are retained under `isolated-isa-attempt/`. The v7 fixture evidence is preserved under `no-hdl-qualification/`. The path-scoped `.gitattributes` `-text` rule keeps these evidence bytes unchanged in Git. `BYTE_MANIFEST.json` records the copied files' sizes, SHA-256 values and Git blob IDs; no newline-only simulation effect is claimed.

## Remaining limits

Coverage, constrained randomization, the original advanced ALU/APB environments, complete RV32I ISA/full AXI compliance, synthesis, timing, FPGA and hardware remain **NOT RUN / unverified**. No SoC RTL, source locks, prior reports, licences or attribution were changed. No merge occurred.