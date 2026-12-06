## Current bounded RV32I milestone ? candidate accepted, 5 December 2026

The [new internal-drive evidence](reports/rv32i-internal-drive-2026-12-05/SUMMARY.md) records executor **32/32**, controller **5/5**, isolated W-first **1/1**, and complete SoC inventory **25/25 PASS**, with actual outer exits 0. The inventory includes 16 functional cases, 1 legal/11 negative assertion controls, seven intended fault detections, and the portable 24-run plus 1/8 checker baseline. Production inputs and original deadlines are unchanged; no USB root cause or general repeatability is claimed. Coverage, randomization and original advanced ALU/APB remain NOT RUN. Merged-source closeout is still pending. Earlier status paragraphs below are historical.

---

# AMBA Protocol Verification

## Separate deterministic WIDTH=8 ALU UVM/SVA milestone

Current ALU closeout is **complete** at merged source
`ea923ec7984a1bcf3936c2317245de5191f4392e`: fresh detached execution passed
32 executor controls, 21 ALU integration controls and all original 26 semantic
entries, including 79 predicates, with actual aggregate/outer exits 0.
[Accepted merged-source evidence and measured figures](reports/alu-owned-merged-2026-12-06/SUMMARY.md)
and [tested reproduction](reports/alu-owned-merged-2026-12-06/REPRODUCE.md)
retain exact inputs, native receipts and fault outcomes. Historical blocked
attempts remain valid; no historical USB/native root cause is claimed fixed.
The earlier paragraph below records the original premerge milestone.

The [bounded ALU guide](docs/DETERMINISTIC_ALU_UVM.md) describes the new
intent-aware deterministic UVM environment, sampled assertions and strict
runner. It preserves the ALU RTL and all prior release locks and reports.
Functional coverage, constrained randomization and original advanced ALU/APB
environments remain **NOT RUN**. [Fresh-source evidence](reports/alu-uvm-2026-11-29/SUMMARY.md)
records 26/26 required PASS: 524,288 UVM exhaustive tuples, 482 directed
vectors, 18 smoke vectors, ten SVA controls and eleven qualified fault children.
The preserved portable/exhaustive gate also passed; counts remain separate.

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

## Acceptance follow-up ? Stage 2 blocked, 30 November 2026

The [new separate report](reports/execution-acceptance-2026-11-30/SUMMARY.md)
records 15 focused and 31 complete execution controls passing at SoC
`91c33f81f0f8817886a7618e25b2260efb01e540`, with actual worker/controller/
observed-wrapper exits 0. These are execution controls, not HDL results.

The actual AMBA prerequisite-rejection control at
`8ebc14a6e898ddea77420622899db81d2bc70c1c` failed its precise-diagnostic check:
old incomplete evidence was rejected and no simulator launched, but the error
omitted the missing record's filename and labelled a read error as finalization.
Worker/controller/observed-wrapper and parent validation exited 1. No retry.
FINALIZATION_ONLY, fresh capability and full advanced SoC remain **NOT RUN**.
The historical two-simulation capability attempt remains overall FAIL.
Coverage/randomization/original advanced ALU/APB and physical milestones remain
NOT RUN. Neither review PR is merged.


## RV32I advanced execution follow-up ? 30 November 2026

The corrected loader/prerequisite evidence is now in a separate report at
[`reports/rv32i-advanced-continuation-2026-11-30/SUMMARY.md`](reports/rv32i-advanced-continuation-2026-11-30/SUMMARY.md).
At SoC `4c50d2236e4a38057d9145457f3bb2c1a81ee1d5`, focused and full runner
qualification passed 16/16 and 32/32; the actual prerequisite control passed,
`FINALIZATION_ONLY` recorded zero HDL, and the fresh capability gate at AMBA
`77d4e44a00bd17b00fb047b6ac755dcaa0dc1822` passed 2/2 with enclosing exits 0.
These results do not complete the advanced SoC milestone.

Targeted assertion plus smoke passed at AMBA
`c91b4b5aa12bb06596a5e88ced95813c56d30223`: one legal plus eleven individual
assertion detections; smoke 21 observations / 120 comparisons / 7 retired /
2 accepted and completed CPU requests. The broader `advanced-faults-01` run
then stopped producing evidence during Questa design optimization: it has a
clean compile, one simulator launch, no marker, no result JSON, no VCD and no
captured child/controller/outer exit. The 25-entry advanced inventory has no
accepted outcome for this run; its first observed functional case is incomplete.
Cause is unresolved. Stage 4 is **BLOCKED**; no unchanged retry was made. See
[partial-run status and byte manifest](reports/rv32i-advanced-continuation-2026-11-30/advanced-faults-01/PARTIAL_RUN_STATE.json).

## Current RV32I journal observation ? controller gate BLOCKED (3 December 2026)

Unchanged tested candidate 446d531c0dcfc541bd8172aff830f9a7a79b05bd: one instrumented incomplete fixture passed with actual native exit 75 and all six operations accepted; historical append rejection NOT REPRODUCED. The production journal group passed 4/4, but the complete controller qualifier stopped at the intended-failure controller's enclosing log finalization: **2 PASS / 0 FAIL / 1 INCOMPLETE / 2 NOT RUN**, qualifier and outer exits 1. Worker exit 23, controller exit 1 and neutral marker were observed; enclosing log receipt remained FINALIZATION_UNCONFIRMED. No root cause established. W-first and full inventory NOT RUN. The earlier 3/3 synthetic controls use in-process worker return codes, with zero native child launches; 4/4 targeted and 32/32 executor qualification remain separate provenance-matched evidence. See [raw observations and reproduction](reports/rv32i-journal-append-observation-2026-12-03/SUMMARY.md). No production change or retry.

### Historical status (prior continuation)

## Current RV32I reporting correction ? controller gate BLOCKED (2 December 2026)

Candidate 446d531c0dcfc541bd8172aff830f9a7a79b05bd retains command errors and receipts across reporting failures; three synthetic reporting controls and four actual targeted controller controls passed, each parent exit 0. The affected complete controller qualification failed its existing journal group (0 PASS / 1 FAIL / 4 NOT RUN, exit 1): the incomplete fixture failed a run_planned append acknowledgement before the intended abrupt-stop marker. The W-first diagnostic and fresh 25-entry inventory are NOT RUN. The earlier full attempt remains failed, executor/source lock unchanged. See [new evidence and reproduction](reports/rv32i-wfirst-reporting-2026-12-02/SUMMARY.md). No root-cause fix or repeatability is claimed.

### Historical status (prior continuation)

## Latest RV32I verification status — controller gates passed; inventory BLOCKED (2 December 2026)

At candidate `bb30fa4a19d22a2c6d37ef9c93953f2e8490d1e0` with unchanged SoC/executor lock `4c50d2236e4a38057d9145457f3bb2c1a81ee1d5`, the actual four targeted controller controls and complete five-group controller qualification passed with qualifier/outer exits 0. One assertion-only diagnostic passed one legal and eleven expected negative controls at seed `682016495`, within the unchanged 120-second vsim cap. The instrumented enclosing-log close was accepted; its historical failure was not reproduced and no root-cause fix is claimed. The only production change records the journal group as attempted before launch and retains/classifies its actual receipt.

The single conditional 25-entry inventory then stopped at `isa_w_first`: candidate rows **3 PASS / 1 FAIL / 0 INCOMPLETE / 21 NOT RUN**, worker/controller/observer exits 1. The command timed out during optimization, owned cleanup was unconfirmed at its bound, and journal/candidate-result acknowledgement failures followed. It is not an accepted aggregate PASS. See [new raw evidence and status](reports/rv32i-controller-close-observation-2026-12-02/SUMMARY.md) and the [highest successfully qualified reproduction scope](reports/rv32i-controller-close-observation-2026-12-02/REPRODUCTION.md). Both review PRs remain unmerged. Coverage, randomization, original advanced ALU/APB, full ISA/AXI compliance, synthesis, timing, FPGA and hardware remain NOT RUN or unverified. All earlier evidence is retained below and in its original report directories.

### Historical 2 December ACK-scope follow-up

The [new closeout report](reports/rv32i-controller-ack-closeout-2026-12-02/SUMMARY.md) records candidate `37ac62839f9899953137d08b4a34f0c088421855` with SoC lock `4c50d2236e4a38057d9145457f3bb2c1a81ee1d5`. The missing-ACK injection now targets only the `outer.json` save; candidate-result read/hash remains normal. Attempt 02 stopped at the enclosing log-finalization guard: **1 PASS / 0 FAIL / 1 INCOMPLETE / 2 NOT RUN**, qualifier exit 1, zero simulator launches. The worker exit 23 and process completion were confirmed, but the enclosing receipt reported `FINALIZATION_UNCONFIRMED`; the production parent marker validator was not reached. The complete current controller qualifier, new assertion diagnostic, and 25-entry inventory are NOT RUN. The earlier 5/5 controller qualification, 32-case SoC qualification, and isolated ISA PASS remain separate historical results. See the report's corrected external-bundle reproduction procedure. This does not establish lifecycle repeatability. Coverage/randomization, original advanced ALU/APB, full ISA/AXI compliance and physical implementation remain NOT RUN or unverified.

### Historical 30 November controller acceptance result

The [separate controller correction report](reports/rv32i-controller-acceptance-correction-2026-11-30/SUMMARY.md) records the tested AMBA source `915a5d640e636871ef3cbb96edc052945a5e9d93` and locked SoC source `4c50d2236e4a38057d9145457f3bb2c1a81ee1d5`. The no-HDL controller qualification passed 5/5 with zero simulator launches; the selected scenario-4 `isa_varying_stalls` case passed with seed `682016495`, all five channel stalls observed, and worker/controller exits 0. The subsequent 25-entry run stopped at its first `assertion_qualification` command deadline during Questa optimization: 0 PASS / 1 FAIL / 24 NOT RUN, wrapper exit 124 and controller/outer exits 1. It remains blocked; this is not a complete SoC suite result. The report includes raw attempts, source-input hashes, reused qualification inputs and reproduction commands. Historical reports and the locked eleven-project release remain unchanged. Coverage, constrained randomization, original advanced ALU/APB, complete ISA/protocol compliance, synthesis, timing, FPGA and hardware remain NOT RUN or unverified.

## Bounded coherent-memory UVM/SVA

The separate [Coherent environment](docs/COHERENT_UVM.md) uses two requester agents, an independent byte-memory/cache oracle, passive actual-core checks and qualified assertions. Its [accepted merged-source release](reports/coherent-owned-merged-2026-12-06/SUMMARY.md) passed 32/32 executor controls, 35/35 integration controls and 46/46 required substeps, with enclosing exits 0. Its owned runner preserves the seven original baselines and requires explicit full-SHA source locks. Functional coverage and constrained randomization remain NOT RUN. See the linked contract for the bounded scope and reproduction entry point.
