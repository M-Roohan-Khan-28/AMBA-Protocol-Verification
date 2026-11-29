## Current ALU OS-trace diagnostic: blocked before capture

The [separate preflight report](reports/alu-os-trace-preflight-2026-11-29/SUMMARY.md)
records an unelevated token without the kernel profiling privilege. No recording or
fixture ran. The stopped campaign remains failed; no production fix or repeatability
is claimed. PR22 stays open; see the report for the prepared capture plan.

## Fixed runner-qualification campaign: BLOCKED at Stage A

At frozen source `99786fd90edca1e623c1d1d873a5dd87efd1c812`, the complete26-case lifecycle
inventory was invoked once: **0 PASS, 1 FAIL, 25 NOT RUN**, qualifier and outer
exits 1. The first `success` fixture exceeded its unchanged 3s invocation bound;
native cleanup and persistence subsequently completed without upgrading the failure.
Stages B (79 predicates), C and D (both selected integrated runs) were NOT RUN.
All 14 production inputs remained unchanged in the clean detached checkout.

The historical native signalling cause remains unresolved. This run showed an
active process before termination, rather than the earlier populated-exit-fields
condition. Next is one separately scoped bounded OS process/thread and file-I/O
trace of this normal fixture under unchanged bounds. No retry or source correction
was made. Optimizer investigation remains ineligible; the ALU milestone is incomplete.

[Separate campaign evidence](reports/alu-runner-campaign-2026-11-29/SUMMARY.md)
retains the exact plan, raw failure, full inventory accounting and source hashes.
No simulator/HDL execution occurred. Coverage, constrained randomization and
original advanced environments remain NOT RUN; physical implementation is separate.
The earlier sections below are historical records.

---

## Native process-exit diagnostic: failure NOT REPRODUCED; recovery gate remains blocked

Three minimal native conditions passed their original bounds, and one original
cleanup-deadline fixture passed its expected-failure qualification. Both enclosing
wrappers exited 0. The original intentional native cleanup failure was preserved;
no late observation upgraded it. Newly observed additional members were verified
as conhost.exe; the historical unidentified member remains unknown.

No concrete production defect or causal host explanation was demonstrated, so
production code and deadlines are unchanged. The single next diagnostic is a
separately scoped OS-level process-exit/scheduling trace under the existing bounds.
Full 26-case lifecycle qualification, both integrated selections, optimizer work
and ALU closeout remain incomplete; repeatability is not established.

Tested diagnostic revisions: `1ef11064098259be522635e6f5f2d27563dbb3d1` (minimal)
and `67696a52c7762f5898343f711333c18f057ac23d` (original fixture). All 14 production
execution-input hashes still match candidate `a0e7b6dcb5b0af9786edf66b10979587f134320f`.
[Separate measured evidence](reports/alu-native-exit-2026-11-29/SUMMARY.md)
preserves every prior failure. No simulator, optimizer, smoke or full HDL run was
performed. Functional coverage, constrained randomization and original advanced
ALU/APB remain NOT RUN; physical-implementation limits are unchanged.

The prior sections below are historical records.

---

## ALU native cleanup observation: failure reporting qualified, gate blocked

Candidate `a0e7b6dcb5b0af9786edf66b10979587f134320f` preserves the READY/IPC handshake, serialized lifecycle,
actual cleanup-deadline controls and corrected persistence acknowledgement.
It adds bounded native API observations and checks native completion before
reading its timestamp. Planned cases are recorded up front; failure suppresses
all remaining cases before final packaging. Full results are written once,
with execution, process-observation and report-writing timings kept separate.
No invocation, cleanup, fallback or persistence deadline increased.

The initial instrumented delayed-persistence fixture passed. A later focused
cleanup-deadline control failed: both verified root handles remained unsignalled
within the existing fallback bound despite populated exit fields; the child
was signalled, and no API/identity error was observed. The underlying native
delay remains unresolved. No speculative semantic cleanup fix is claimed.
The complete selected result was **0 PASS, 1 FAIL, 4 NOT RUN**, outer exit 1;
all five cases were accounted for without an outer timeout.

Two independent reporting controls passed, including an intentional child
failure with actual exit 1, one FAIL and one suppressed NOT RUN, exact markers
and no second launch. All **79/79 predicate checks passed** at the candidate.
The original 24 lifecycle cases remain; two required reporting controls make
the defined inventory 26. The full 26-case run and both integrated selections
are **NOT RUN**, because the native prerequisite failed. Lifecycle repeatability
is not established and optimizer investigation is **not eligible**.

[Separate evidence and actual outcomes](reports/alu-native-cleanup-2026-11-29/SUMMARY.md),
[measured diagnosis and uncertainty](reports/alu-native-cleanup-2026-11-29/DIAGNOSIS.md),
[source/input hashes](reports/alu-native-cleanup-2026-11-29/SOURCE_REVISIONS.json) and
[exact commands](reports/alu-native-cleanup-2026-11-29/REPRODUCE.md) preserve the earlier failed and partial
reports. Focused correction inputs match the candidate commit byte for byte;
the focused tests preceded the commit, and the predicates ran at the commit.

No simulator, optimizer, ALU smoke or HDL regression ran. Functional coverage,
constrained randomization and original advanced ALU/APB remain **NOT RUN**.
Full compliance, coverage closure, synthesis, timing, FPGA and hardware remain
separate milestones. The earlier sections below are historical records.

---

## ALU persistence acknowledgement: focused controls pass; lifecycle blocked

Candidate `0d062232ffecdffd2b45c528e4aa88a1d8ade6a3` adds bounded writer-stage
observations and requires the exact final snapshot, completed readback/hash and
actual writer-thread exit within the original absolute acknowledgement budget.
The production 15-second allowance and READY/IPC behavior are unchanged.

Four focused persistence controls passed; the preserved old-decision control
failed specifically because it accepted a late acknowledgement. The new
after-return control confirms that later writer completion leaves the returned
failed record unchanged. All 79 predicate checks passed.

The complete 24-case lifecycle attempt did **not** pass: its partial record has
18 PASS, 1 FAIL and 4 NOT RUN; one case was not recorded before the outer
180-second timeout (exit 1, owned-tree cleanup confirmed). The delayed-writer
case's persistence succeeded, but native process exit was not confirmed within
the existing cleanup bound. Both integrated selections remain **NOT RUN**.
Lifecycle repeatability is not established; optimizer investigation is not eligible.

[Separate raw evidence and concise diagnosis](reports/alu-persistence-ack-2026-11-29/SUMMARY.md),
[source/input hashes](reports/alu-persistence-ack-2026-11-29/SOURCE_REVISIONS.json) and
[actual commands](reports/alu-persistence-ack-2026-11-29/REPRODUCE.md) preserve all earlier failures.
The original 15-second stalled operation remains unidentified; the natural
instrumented diagnostic did not reproduce it. No USB or scheduler cause is assumed.
No simulator, optimizer, smoke or full HDL regression ran. Functional coverage,
constrained randomization and original advanced ALU/APB remain **NOT RUN**;
physical implementation and hardware remain separate milestones.

---

# AMBA Protocol Verification

## ALU readiness handshake: standalone qualified; integrated persistence blocked

The [new separate report](reports/alu-readiness-handshake-2026-11-29/SUMMARY.md)
tests implementation `47919c63e6e2d2de3c08b774e48f74ba413a830e`.
Latest targeted controls passed **6/6**; committed lifecycle qualification
passed **20/20** (all previous 19 retained); existing predicates passed
**79/79**. Each actual outer wrapper exited 0. Earlier failed development
attempts and their exact source snapshots remain separate evidence.

The first selected integrated run from a fresh clean detached checkout
**failed, aggregate/outer exits 1/1**, before either suite executed. Initial
`git rev-parse HEAD` returned the correct candidate and native exit 0; its
owned job was empty at 0.073062 s. The writer did not acknowledge persistence
within its unchanged 15 s limit (observed wait 15.013359 s), so
`PERSISTENCE_UNCONFIRMED` correctly blocked later commands. Both selected
suites were NOT RUN; the second integrated run is **NOT RUN**. A later
receipt file does not retroactively confirm timely persistence. Integrated
repeatability remains unproven and optimizer diagnosis is **not eligible**.

A per-launch loopback IPC handshake replaces repeatedly reopening the USB
log. The child establishes identity, arms its finite timer, flushes exact
START/PARTIAL lines, then notifies. Bounded observations record startup,
flush, notification, parent probe/verdict, kernel identity, private-job
membership, acceptance, ACK consumption, injection arming and terminal events.
Final raw log/marker/hash checks remain mandatory. In the committed former
failing case, marker flush returned at 0.157371 s and READY was accepted at
0.201223 s; the actual cleanup deadline and fallback qualified. A separate
missing-READY control proves ordinary cleanup and nonzero child failure
without arming the injection. Its startup-progress packets are not READY.

No invocation, setup, cleanup, persistence or global budget was increased or
reset. Asynchronous persistence, serialized terminal/resume transitions,
real cleanup-loop controls and honest acknowledgement classification remain.
The historical failure's silent log-poll result cannot identify its underlying
I/O or scheduling cause; none is inferred. New diagnostic telemetry uses IPC
rather than additional fixture stdout writes. Earlier failed attempts remain FAIL.

No simulator, version probe, optimizer diagnostic, ALU smoke or full 27-substep
regression ran. Functional coverage, constrained randomization and original
advanced ALU/APB remain **NOT RUN**. DUT lock
`d87cb160e86f50f74b2836d247d3384e0c03fdba`, prior releases, source locks,
licences, attribution and historical reports are unchanged. No synthesis,
timing, FPGA, hardware or full-compliance claim is made.
[Actual commands and blocked reproduction boundary](reports/alu-readiness-handshake-2026-11-29/REPRODUCE.md).


## Lifecycle readiness correction: repeatability remains BLOCKED

The [separate lifecycle report](reports/alu-lifecycle-readiness-2026-11-29/SUMMARY.md)
records candidate `2574f0051688bfc06c265899273c147663dfb840`. The five focused
controls passed (outer exit 0), and all 79 existing predicate checks passed
(outer exit 0). The committed-candidate lifecycle run then finished with
**16 PASS, 1 FAIL and 2 NOT RUN**, wrapper/outer exits **1/1**.
`focus-ready-cleanup-deadline` failed `FOCUSED_CONTROL_SETUP_TIMED_OUT`:
resume occurred at 0.011884 s, READY was not established, the unchanged
3 s invocation deadline was observed at 3.052147 s, the actual job was empty
at 3.254327 s, and persistence was acknowledged at 3.310563 s. Final captured
START/PARTIAL markers do not establish when readiness could have been observed.
No USB, RTL or optimizer cause is inferred. All observed fixture identities
and the enclosing owned tree were independently confirmed complete.

The two fresh-detached integrated selections are **NOT RUN** because the
committed-candidate prerequisite failed; no repeated unchanged attempt was made.
Lifecycle repeatability is unproven and is **not eligible** to gate optimizer
diagnosis. No Questa/ModelSim command, version probe, smoke or full 27-substep
regression ran in this task. The earlier optimizer blocker remains unresolved.

This correction serializes resume and terminal transitions, separates durable
receipt persistence from native monitoring, and requires verified flushed markers
and identities before cleanup injections. The real cleanup loop is exercised
with termination deliberately withheld (never labelled native success); removing
its deadline fails an independent timing check, with a separate native failsafe.
The named lifecycle inventory retains all 14 prior cases and adds five focused
controls. Production invocation/global deadlines remain unchanged. The separate
15 s persistence-acknowledgement limit is finite and does not restart the command
clock. Pending on-disk receipts are linked to the actual acknowledgement and hash
in enclosing results. Missing acknowledgement remains nonpassing.

DUT lock `d87cb160e86f50f74b2836d247d3384e0c03fdba`, source locks, historical
reports, other milestone runners, licences and attribution remain unchanged.
Functional coverage, constrained randomization and original advanced ALU/APB
remain **NOT RUN**. No synthesis, timing, FPGA or hardware result is claimed.
[Actual commands and unexecuted gated reproduction](reports/alu-lifecycle-readiness-2026-11-29/REPRODUCE.md).


## ALU runner recovery: candidate correction; repeatability and HDL blocked

The [new recovery evidence](https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification/blob/4d8fc62b5075079e5576f7dfe1bad31499db3999/reports/alu-uvm-recovery-2026-11-29/SUMMARY.md) records a candidate Windows
process-lifecycle correction at `9b1f1967d7072e571446e8972c47272628654e0b`. One standalone run
passed 14/14 lifecycle fixtures and all 79 existing predicate fixtures passed.
The subsequent fresh detached GitHub selection passed the predicate substep,
but its lifecycle qualification passed only 13/14: `cleanup-terminate-error`
failed `MISSING_FIXTURE_START`. The selected aggregate and actual outer exits
were 1/1; all 16 finite process identities were confirmed complete. This is
an unresolved fixture-repeatability blocker, not a qualification PASS. A separate
watchdog enforces owned-job deadlines without waiting for receipt-file I/O;
every attempted command retains live output, process identity and observed or explicitly unknown exits.
Infrastructure failures stop later simulator/fault launches; residual `_lock`
and `_opt__lock` artifacts cannot qualify a reused library.

**The ALU HDL milestone remains BLOCKED.** A fresh selected smoke probe at
`57c86c379966760fc05d56f8123c05625ef04943` timed out during optimization before
UVM startup. Its selected aggregate and actual outer exits were 1/1; owned-tree
cleanup completed. The optimizer's cause is unresolved. The final watchdog
correction has partial process-fixture validation, not a successful HDL execution.
The second smoke and the complete 27-substep regression are **NOT RUN** because
the prerequisite smoke gate failed. No new completed waveform is claimed.

The [attempt and qualification commands](https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification/blob/4d8fc62b5075079e5576f7dfe1bad31499db3999/reports/alu-uvm-recovery-2026-11-29/REPRODUCE.md) distinguish actual
executions from the future full-run command. Historical review-stage 26/26 PASS,
the failed merged-source attempt in [PR #21](https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification/pull/21),
and its separately passing portable gate remain unchanged. Executable DUT lock:
`d87cb160e86f50f74b2836d247d3384e0c03fdba`. The shared helper and other milestone
runners are unchanged; this correction is specific to the ALU runner. The
[bounded ALU guide](docs/DETERMINISTIC_ALU_UVM.md) retains the implemented contract and historical reproduction.

Functional coverage, constrained randomization and original advanced ALU/APB
remain **NOT RUN**. Scope remains WIDTH=8 known-input simulation, with no other
widths, X/Z verification, coverage closure or physical-implementation claims.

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
