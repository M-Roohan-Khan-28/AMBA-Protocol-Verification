# AMBA Protocol Verification

## Deterministic WIDTH=8 ALU UVM/SVA - merged; closeout blocked

The [bounded ALU guide](docs/DETERMINISTIC_ALU_UVM.md) describes the separate
deterministic UVM environment, sampled assertions and strict runner.
[AMBA implementation PR #20](https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification/pull/20) merged normally at `b91fbc60d3a37d89a071aa0fe9d0199f1a08a51c`;
[ALU adapter documentation PR #4](https://github.com/M-Roohan-Khan-28/ALU-RTL-Verification/pull/4) merged at `20b9734b6e04c3cd979609426cd65358eb3f2c3e`.

**The new merged-source closeout is BLOCKED, not a 26/26 PASS.**
The [separate attempted-run report](https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification/blob/6b79f04da54daa9d7c7c14bbda4da33d8030312d/reports/alu-uvm-merged-2026-11-29/SUMMARY.md) classifies the 26 required
substeps as **11 PASS, 4 FAIL, 1 ABORTED / NOT COMPLETED, and 10 NOT RUN**.
The preserved partial JSON has `aggregate_exit_code=1`, `milestone_pass=false`
and no `finished_utc`; it is not a finalized successful aggregate. The actual
outer-wrapper exit was **4294967295** after the controlled stop.
The smoke process exceeded its bound and timeout
cleanup also timed out; a later launch waited on a stale optimizer lock.
These observations do not establish an RTL defect or a licence failure.
All 12 execution-input hashes still match the reviewed implementation.
No production RTL or shared runner was changed to obtain a different result.
No completed current UVM vector/comparison totals or qualified fault results
are claimed.

The [separate selected portable gate](https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification/blob/6b79f04da54daa9d7c7c14bbda4da33d8030312d/reports/alu-uvm-merged-2026-11-29/standalone-independent/selected-runner-results.json) executed once and passed:
**1,380 portable checks**; **524,288 exhaustive tuples**, **254 directed vectors**,
**1,792 identity vectors**, and **1,579,002 comparisons**. Its one selected
substep passed with selected aggregate and actual outer-wrapper exits **0/0**,
both simulator exits **0**, and `milestone_pass=false`. This standalone result
does not supply completion credit to the interrupted 26-substep aggregate.

The [preserved review-stage report](https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification/blob/89c8fc3ccfd788e10c97acc1ea85727ee426c5ed/reports/alu-uvm-2026-11-29/SUMMARY.md) remains **26/26 PASS**
at `7dd69692af6f408e07908e44717c916fc1236717`. That earlier executed result is historical evidence;
it is not relabelled as a successful merged-source regression.
The executable DUT remains locked to `d87cb160e86f50f74b2836d247d3384e0c03fdba`.

Functional coverage, constrained randomization and the original advanced
ALU/APB environments remain **NOT RUN**. This is bounded WIDTH=8 known-input
simulation; other widths, X/Z-input verification, coverage closure, synthesis,
timing, FPGA and hardware results are not claimed.


## Separate deterministic AXI4 DMA UVM/SVA milestone

The [DMA contract and requirements guide](docs/DETERMINISTIC_DMA_UVM.md) describes
the UVM control initiator, early-W-buffering responder and independent public-pin
oracle. The [merged-source closeout](reports/dma-uvm-merged-2026-11-10/SUMMARY.md)
records **47/47 required PASS** at merge `54833a559d7afbc741c08f41f7df6b3dd24a2b52`:
30 SVA controls, seven groups / 68 scenarios, and ten qualified faults whose
children each exit 1. Aggregate and outer wrapper exit 0; all 18 execution inputs
match the reviewed corrective implementation. Both milestone PRs are merged.
[Reproduce](reports/dma-uvm-merged-2026-11-10/REPRODUCE.md) with a normal clone
and explicit detached merge SHA. New captures retain exact byte provenance.
The [old/new corrective controls](reports/dma-uvm-corrective-2026-11-10/SUMMARY.md),
original 43-substep report, portable evidence and completed releases are unchanged.
Functional coverage, constrained randomization and original advanced ALU/APB
remain **NOT RUN**; the bounded contract and physical-implementation limits remain.

## Separate deterministic AXI4-Lite UVM/SVA milestone

The [AXI4-Lite UVM guide](docs/DETERMINISTIC_AXIL_UVM.md) documents three
locked-RTL targets: UVM initiator against slave, UVM responder against master,
and the existing integration. Independent public-pin scoreboards, pre-edge
response eligibility assertions, individually qualified negative controls and
bounded fault detection run serially. Coverage and randomization are NOT RUN.
The completed portable and APB UVM milestones below remain unchanged.
The [corrected fresh-clone results and raw evidence](reports/axil-uvm-corrective-2026-11-09/SUMMARY.md)
record 23 required substeps PASS, legal-AXI duplicate controls that expose the old
request oracle, and five rerun data/address/progress fault detections. The
[earlier 17-substep evidence](reports/axil-uvm-2026-11-08/SUMMARY.md) remains unchanged.


The [merged-source closeout](reports/axil-uvm-merged-2026-11-09/SUMMARY.md)
records a new 23/23 serial pass from AMBA merge `cdbb7b1d2e1ae73e621f9de884119c44b19efd99`,
actual wrapper exit 0, unchanged DUT lock and reconciled CPU/bus/reset accounting.
Both reviewed milestone PRs are merged; prior controls and reports are preserved.

## Separate APB UVM milestone

The [APB advanced-verification guide](docs/ADVANCED_APB.md) describes a reusable
UVM 1.2 environment, two pinned real-DUT adapters, a synthetic wait-state target,
independent checking, concurrent assertions, deterministic tests and a separate
coverage-enabled mode. This work does not change the completed portable release
below. Functional coverage and constrained randomization require separately
qualified simulator features; a deterministic UVM pass is not coverage closure.
The [new raw evidence and summary](reports/advanced-apb-2026-11-08/SUMMARY.md)
record three UVM adapter passes, five expected assertion detections and one
legal assertion control from a clean detached clone. Covergroups and the two
original advanced ALU/APB environments remain **NOT RUN** for the licence blocker.

## Latest merged-main technical release — 8 November 2026

The [locked merged-main technical release](reports/technical-release-2026-11-08/RELEASE_SUMMARY.md) records eleven required project suites PASS from fresh detached GitHub source clones at runner `9820035daf9a63f5bbf4fa14c2621a65a746cd85`, aggregate exit 0. AXI4-Lite and RV32I SoC each require a separate checker qualification with one legal case and eight expected-negative detections. The preserved original advanced ALU/APB environments remain **NOT RUN** for the unavailable `svverification` licence.

Reusable transaction types, portable drivers, passive protocol monitors, and
separate DUT adapters for four bounded
interfaces: the 64-word APB RAM, 16-word AHB-Lite RAM, 32-bit AXI4-Lite SRAM
path, and single-channel 64-bit AXI4 DMA. The adapters run against pinned
public source revisions; this repository does not replace or alter those DUTs.
The APB, AHB-Lite, and AXI4-Lite adapters use typed transactions and driver
modules. A configurable APB RAM responder exercises wait states and an error
address; the AXI4 adapter reuses the DMA bench's deterministic stall/error
responder and independent byte-memory oracle.

The monitors count accepted transfers and detect selected illegal sequencing,
unstable payloads under backpressure, unmatched responses even while READY
is low, legal write-data-before-address ordering, invalid bounded bursts,
4 KiB crossings, and last-beat errors. Six negative tests inject
specific violations and require the same monitors to detect them. The
positive adapters use independent memory/reference models (or, for AXI4,
the DMA project's independent byte-memory oracle) and compare observed
architectural results. See [the verification matrix](docs/VERIFICATION_MATRIX.md)
and [scope](docs/SPECIFICATION.md).

## Reproduce

Windows PowerShell, Git, network access to the public DUT repositories, and
ModelSim Intel FPGA Starter Edition 2020.1 are needed. From this repository:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/run_amba.ps1 -OutputDir <fresh-output-directory>
```

The runner clones four pinned DUT revisions, compiles each adapter with its
separate monitor, executes eleven simulations with 120-second timeouts, rejects
fatal/error logs even when a simulator exit happens to be zero, and writes
`results.json`. Any failed, blocked, or unexecuted required suite returns
nonzero. `scripts/run_portfolio_regression.ps1` and
`scripts/portfolio_suites.json` provide the locked eleven-project-suite
portfolio regression entry point. Its [locked revisions, raw results and
reproduction command](docs/PORTFOLIO_REGRESSION.md) are documented separately.
The [technical completion run](docs/TECHNICAL_COMPLETION.md) locks the new
eleven-project branch revisions and records a fresh GitHub-source 11/11 pass.
Its [separate follow-up evidence](reports/technical-completion-2026-11-08/portfolio-locked-followup/SUMMARY.md)
locks the AHB master-wait checks and VGA measured boundary captures; the
aggregate still reports each project's checks separately.
The [measured protocol trace guide](docs/PROTOCOL_WAVEFORMS.md) links raw
APB wait/error, AHB write/ERROR and reset-isolated AXI response-order VCDs.

## Status and limits

This is portable, deterministic simulation rather than a UVM environment.
The checkers target implemented subsets, not complete protocol compliance.
The APB DUT has no wait states or error response; the AHB DUT uses a bounded
two-cycle ERROR response for invalid transfers. AXI4-Lite tests one outstanding
request through the existing master; AXI4 tests the DMA's one-burst-at-a-time
contract. No
functional coverage percentage, synthesis, timing, FPGA, or hardware result
is claimed. See [recorded results](docs/RESULTS.md),
[dependencies and attribution](docs/PROVENANCE.md), and
[licence status](LICENSE_STATUS.md).

The reset-isolated AXI4 response-order test, its separate B/R fault controls,
measured VCD figure, and the fresh 11/11 internal simulation result are in
[response-order qualification](docs/RESPONSE_ORDER_QUALIFICATION.md). These
are bounded monitor tests; the original advanced ALU/APB environments remain
NOT RUN without their verification-feature licence.

## Separate deterministic AHB-Lite RAM UVM/SVA milestone

The [bounded AHB guide](docs/DETERMINISTIC_AHB_UVM.md) describes the independent
public-pin oracle, pre-edge accounting, assertions and unchanged 16-word DUT.
The [merged-source closeout](reports/ahb-uvm-merged-2026-11-10/SUMMARY.md) records
**44/44 required PASS**, aggregate and outer wrapper exit 0, at AMBA merge
`e58c30428d2a6348d3983c8ee3fbf9e1905629d2`. Both milestone PRs are merged.
Results: 48 runner-fixture checks; 23 SVA and six scoreboard controls;
45 HDL scenarios / 10,497 comparisons; 11 qualified fault parents; and the
portable 924-comparison / three-negative / one-legal gate. Every fault child
exits 1 while its three underlying tool commands exit 0 without timeout.
The abnormal-process-exit qualifier defect is resolved. All 23 execution inputs
match the reviewed implementation. [Reproduce](reports/ahb-uvm-merged-2026-11-10/REPRODUCE.md)
with a normal clone and explicit detached merge SHA.
Historical [old/new controls](reports/ahb-runner-correction-2026-11-10/SUMMARY.md)
and [original measured figures](reports/ahb-uvm-2026-11-10/SUMMARY.md) are unchanged.
Functional coverage, constrained randomization and original advanced ALU/APB
remain **NOT RUN**. Full AHB and physical-implementation milestones remain separate.

## Deterministic Two-Way Cache UVM/SVA milestone

The [bounded public-pin environment](docs/DETERMINISTIC_CACHE_UVM.md) retains
the unchanged DUT lock `b6246eff1380aa0fb7812de9fccaf12b849fa1ca`. Both reviewed milestone PRs merged normally.
The [merged-source closeout](reports/cache-uvm-merged-2026-11-10/SUMMARY.md) at AMBA merge
`b9c35a85113c99715ede572ab1f5dd94574b23e6` passed **20/20 required**, aggregate and outer wrapper exit 0:
27 runner fixtures; six negative and one legal SVA control; 79 scenarios,
5,111 observations / 10,222 comparisons; 402 writes and two reset-blocked clocks;
all nine fault parents; and the separate **7 legacy / 1,639 portable** gate.
[Reproduce](reports/cache-uvm-merged-2026-11-10/REPRODUCE.md) with a normal clone and explicit detached SHA.
New measured VCD figures and exact-byte receipts accompany the merged run.
The [original review evidence](reports/cache-uvm-2026-11-10/SUMMARY.md) remains unchanged.
Functional coverage, randomization and original advanced ALU/APB remain **NOT RUN**.
No replacement, refill, writeback, coherence or physical implementation is claimed.

## Deterministic VGA timing/framebuffer UVM/SVA — merged-source closeout

The [bounded public-pin environment](docs/DETERMINISTIC_VGA_UVM.md) retains VGA
executable lock `8e257d11b1964fe82d4d4f3c3192b6a315d3b93d`. Both reviewed implementation/adapter-documentation PRs
merged normally. The [new merged-source result](reports/vga-uvm-merged-2026-11-28/SUMMARY.md) at AMBA merge
`cfa22d34d5a14caf25c6ffc0e613c6d6264f1fbd` records **37/37 required PASS**, aggregate and actual
outer wrapper exits **0/0**:
**30 principal scenarios**, **8,622,612 observations /
51,735,672 independent comparisons**, **9,882 valid
write edges**, **14 ignored attempts**, **49 synthetic
runner/write-accounting fixtures**, **6 negative + 4 legal SVA controls**,
and **14 qualified real fault parents** (child wrappers exit 1; underlying
tools exit 0). **8 unmodified control scenarios** and the separate
**7 legacy / 8 reset-edge / 29,588,940 raster** portable result remain distinct.
All 14 reviewed execution inputs match the tested source. [Reviewed input proof](reports/vga-uvm-merged-2026-11-28/REVIEWED_INPUT_MATCH.json) also records six DUT and four installed qualified input matches.
The execution workingtree was sparse while retaining full Git objects/history.
[Reproduce](reports/vga-uvm-merged-2026-11-28/REPRODUCE.md) with a fresh sparse detached checkout.
Measured actual-pin figures/frame and the [separate byte-audit status](reports/vga-uvm-merged-2026-11-28/AUDIT_SUMMARY.md) are separate evidence.
Byte verification passed against immutable content `215f7e3958b46eb36dfd7fde09f0d607d35ee400`: 470 Git/checkout files, 450 original captures and 66 public raw downloads, including all 25 VCDs. The receipt states its exact subset; later audit metadata is outside that immutable snapshot.
The [historical review report](reports/vga-uvm-2026-11-11/SUMMARY.md) and all earlier releases remain unchanged.
Coverage, randomization and original advanced ALU/APB remain **NOT RUN**; no external
SRAM, physical display/board clock, synthesis, timing, FPGA or hardware result is claimed.
