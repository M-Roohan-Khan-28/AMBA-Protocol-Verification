# RV32I controller acceptance correction — BLOCKED at the full inventory

Date: 30 November 2026. This report is a new evidence set; it does not replace any earlier failure or passing report.

## Source identity and scope

- Owner verified before publication: `M-Roohan-Khan-28` / account ID `270144410`.
- Tested AMBA implementation: `915a5d640e636871ef3cbb96edc052945a5e9d93` (descends from the prior public PR #23 head `210392d3c6c60eeb0b3d447657833de3a924e964`).
- Tested/locked SoC: `4c50d2236e4a38057d9145457f3bb2c1a81ee1d5`.
- SoC PR #6 remains unchanged at `d86c1594e973404c0c207dd5f9b7a240c13c5006`; AMBA PR #23 remains draft and unmerged.
- No DUT RTL, SoC executor, source lock, licence, attribution or historical report was changed.

`source-inputs.json` maps 11 AMBA and 76 SoC execution files to the exact Git blob object, blob-byte SHA-256 and tested checkout-byte SHA-256. All 87 matched; no newline normalization was applied (`core.autocrlf=false`). The four reused prior qualification inputs are copied into `qualification-bundle/` and their SHA-256 values and relative paths are recorded in the same map. This makes the tested inputs available alongside the report. Historical snapshots `b9349ac8a96a43c870655eabb85d23fd24138d55` and `c2379ae93c0b94474aec7e8129919ba02cf129ba` remain recorded as identifiers that were not resolvable through GitHub's API. They are not relabelled as public revisions; this report publishes a complete input map for the actual tested revision `915a5d64…` instead.

## Correction and no-HDL qualification

The controller now records structured journal operation/path/phase/exception/cause context in memory, separates controller, worker and finalization errors, records requested and observed launch state, and emits a neutral finalization-complete record only after the existing finalizer returns. The qualifier requires the matching finalization record and accounts for launched cases with missing reports as FAIL/INCOMPLETE rather than NOT RUN. Existing deadlines and the locked SoC executor were retained.

Four focused no-HDL controls were requested. Results are kept by attempt, not combined into a fabricated single run:

| Attempt | Outcome |
| --- | --- |
| `targeted-nohdl-01` | Setup guard rejected an incorrect SoC checkout (`91c33…` instead of locked `4c50…`); 0 simulator launches. This is a preserved setup failure, not a control result. |
| `targeted-nohdl-02` at candidate `bec57049bfb7b8cfffddcd057b6f90449e341339` | Prelaunch journal control PASS, exact `create_progress` / `progress.jsonl` / injected `OSError(5, CONTROLLED_PRELAUNCH_JOURNAL_FAILURE)` and cause retained; worker launch requested/observed `false`. The acknowledgement-loss case wrote `outer.json` but no completion acknowledgement. Corrected qualifier rejected `FINALIZATION_ACK_MISSING`. Its enclosing ownership wrapper returned FAIL/exit 1 with `FINALIZATION_UNCONFIRMED`; therefore this control is recorded as **INCOMPLETE**, not a passing parent control. |
| `targeted-nohdl-03` at `915a5d64…` | Launched-controller/missing-outer-report control PASS; correctly finalized intended worker-failure control PASS. The first two controls were NOT RUN in this `--only` attempt. |

Across the completed targeted attempts: **3 PASS / 0 FAIL / 1 INCOMPLETE / 2 NOT RUN**, no simulator launches. For the acknowledgement-loss case, the `run_owned` ownership-completion guard fired before the parent control reached its marker-validation branch. The enclosing result is therefore INCOMPLETE. A separate read-only evaluation of the saved output/outer record shows the old boolean predicate would accept it; applying the corrected marker validator yields `FINALIZATION_ACK_MISSING`. This predicate result does not upgrade the incomplete control to PASS. The old predicate was evaluated against the synthetic record and would accept `outer.json` + expected worker failure + controller exit 1 without a finalization record; no old-code HDL run is claimed.

The first full controller-qualification candidate `bec57049…` failed 4 PASS / 1 FAIL / 0 NOT RUN because the qualifier did not accept the truthful `PLANNED_NOT_OBSERVED` state. This attempt is preserved. The corrected committed candidate `915a5d64…` then passed the complete existing controller qualification: **5 PASS / 0 FAIL / 0 NOT RUN**, qualifier exit **0**, simulator launches **0**. Its four journal controls and normal, intended-failure, bookkeeping-failure and unconfirmed-completion modes passed. The prior 32-case SoC qualification was reused after provenance verification; it was not rerun.

## SoC execution outcomes

The isolated case ran once from clean detached AMBA `915a5d64…` and SoC `4c50d223…`: `isa_varying_stalls`, scenario 4, seed `682016495`. Questa Altera Starter FPGA Edition-64 `vsim 2025.2 Simulator 2025.05 May 31 2025` was used. Compile and simulator exited 0; worker and outer controller exited 0; selected result **1 PASS / 0 FAIL / 0 INCOMPLETE / 0 NOT RUN**. It recorded 411 observations, 1,191 comparisons, 235 retired instructions, 9 accepted/completed requests, 4 writes, 5 reads, 2 AW-first and 2 W-first transactions, and nonzero stalls on every channel (AW 22, W 20, B 29, AR 33, R 36). No reset/fault/cancellation occurred. The run is selected-case evidence, not completion of the global inventory.

After that pass, the 25-entry inventory was attempted once from the same clean detached source. Compilation exited 0 with 0 errors/0 warnings. The first required entry, `assertion_qualification`, exceeded its existing 120-second command deadline while Questa reported design optimization. Its command wrapper recorded timeout exit **124**; the Questa native process exit was **not observed**. The controller worker and outer exits were **1/1**. Inventory result: **0 PASS / 1 FAIL / 0 INCOMPLETE / 24 NOT RUN** (`COMMAND_DEADLINE`). Cleanup recorded three owned process identities unresolved at the deadline; a later exact-identity check found those identities absent, without establishing why they exited. No later suite ran and no unchanged retry was made.

The separately completed result files remain untouched. `full-inventory-failed/` includes the compile, optimization, simulator, controller, receipt, progress and result records. This timeout is not a successful assertion detection, coverage result, or native Questa exit.

## Reproduction

Use fresh paths and detached public source clones. The public evidence commit contains the exact AMBA tested source and `source-inputs.json`; the SoC source is pinned at the full SHA below. Copy `qualification-bundle/` from this report to a fresh local input directory before running. Configure the same qualified Questa environment and Python 3.14.3, and use distinct fresh output directories.

```powershell
$base = Join-Path 'D:\rk-soc-261130-9d6c42' ("reproduction-" + (Get-Date -Format yyyyMMdd-HHmmss))
$amba = Join-Path $base 'amba'
$soc = Join-Path $base 'soc'
$bundle = Join-Path $amba 'reports\rv32i-controller-acceptance-correction-2026-11-30\qualification-bundle'
$env:TEMP = Join-Path $base 'tmp'
$env:TMP = $env:TEMP
New-Item -ItemType Directory -Force -Path $env:TEMP | Out-Null
git clone --branch verification/rv32i-deterministic-20261130 https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification.git $amba
git -C $amba checkout --detach 915a5d640e636871ef3cbb96edc052945a5e9d93
git clone https://github.com/M-Roohan-Khan-28/RV32I-AXI4-Lite-SoC.git $soc
git -C $soc checkout --detach 4c50d2236e4a38057d9145457f3bb2c1a81ee1d5
py -3.14 -B $amba\scripts\qualify_rv32_controller.py --soc-root $soc --qualification-dir $bundle --output (Join-Path $base 'controller-qualification')
if ($LASTEXITCODE -ne 0) { throw 'Controller qualification failed' }
py -3.14 -B $amba\scripts\run_rv32_soc.py --soc-root $soc --output (Join-Path $base 'isa-varying-stalls') --qualification-json (Join-Path $bundle 'results.json') --select isa_varying_stalls
if ($LASTEXITCODE -ne 0) { throw 'Selected SoC case failed' }
py -3.14 -B $amba\scripts\run_rv32_soc.py --soc-root $soc --output (Join-Path $base 'full-inventory') --qualification-json (Join-Path $bundle 'results.json')
if ($LASTEXITCODE -ne 0) { throw 'Full inventory failed or was blocked; inspect its results.json' }
```

The qualification input/output directory layout must retain the four hashed bundle files; do not reuse any historical output directory. The first two commands correspond to the passing controller qualification and selected case. The last command reproduces the full-inventory attempt, which currently stops at the first assertion-qualification timeout; it is not a release PASS.

## Remaining status

The milestone is **BLOCKED** at the first full-inventory assertion optimization deadline. No coverage, constrained randomization, original advanced ALU/APB environment, complete RV32I ISA or full AXI/protocol compliance, synthesis, timing, FPGA or hardware result is claimed. The completed eleven-project release and all prior reports remain separate and preserved. One next action: inspect the bounded assertion-qualification optimization path under its existing 120-second command limit before any new full-inventory attempt; do not retry unchanged execution.