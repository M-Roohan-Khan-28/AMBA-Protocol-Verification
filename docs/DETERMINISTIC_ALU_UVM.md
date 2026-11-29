# Deterministic WIDTH=8 ALU UVM/SVA

## Lifecycle readiness correction: repeatability remains BLOCKED

The [separate lifecycle report](../reports/alu-lifecycle-readiness-2026-11-29/SUMMARY.md)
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
[Actual commands and unexecuted gated reproduction](../reports/alu-lifecycle-readiness-2026-11-29/REPRODUCE.md).


This separate milestone tests `ALU-RTL-Verification` at
`d87cb160e86f50f74b2836d247d3384e0c03fdba`. Production RTL is unchanged.
Prior portfolio, APB, AXI, DMA, AHB, cache and VGA releases retain their
inventories, runners, source locks and historical evidence.

## Supported contract

Known two-state 8-bit inputs `a`, `b` and 3-bit `op` produce `y`, `carry`
and `zero` combinationally. ADD returns the low byte and ninth sum bit;
SUB wraps modulo 256 with carry zero. AND, OR, XOR, logical left/right
shift and XNOR occupy the remaining opcodes. All non-ADD operations
clear carry. Shifts use only `b[2:0]`. Zero is true exactly for a zero
result. There is no DUT clock, reset, handshake or pipeline latency.

## Independent verification

The separate UVM item, sequence, sequencer, driver, passive public-pin
monitor, scoreboard, environment and test use deterministic assignment.
No `randomize()`, covergroup or solver-dependent sequence macro is needed.
The driver changes inputs with sample low, waits 2 ns, raises sample for 1 ns,
then waits another 1 ns before the next vector.
The verification sample pulse and settle interval are testbench scheduling
infrastructure, not DUT timing requirements. Expected results are computed
from intended requests without reading DUT internals. The scoreboard also
compares intended operands/opcodes with observed public pins and reconciles
generated, applied, observed and checked counts. Observation identity makes
deliberate repeated identical vectors distinguishable from duplicate monitor
deliveries. The sequence supplies intent before the driver sees the item;
the scoreboard copies it into one bounded outstanding slot. Observations must
match their ordinal and intended input pins before three four-state output
comparisons. In exhaustive mode `{op,a,b}` independently equals the 19-bit
request ordinal.

The complete 8 x 256 x 256 input space is enumerated once in the UVM
exhaustive case. Directed vectors and the preserved standalone portable/
exhaustive gate are counted separately. No exhaustive waveform is dumped.

The inventory has 27 required substeps: the original 26 (one synthetic runner
qualification, ten SVA controls, three UVM cases, eleven fault qualifications
and one preserved standalone gate), plus one Windows process-lifecycle
qualification with 19 finite fixtures (14 retained and five focused). Smoke has 18 hand-calculated vectors; directed
has 482 (including those 18 anchors), all shift counts and upper-bit aliases,
logic identities, arithmetic boundaries, opcode transitions and labelled
repeats. Exhaustive has 524,288 tuples, 65,536 per opcode. These are observation
counts, not coverage bins. Labelled repeats distinguish explicit repeat tests
from incidental equal values elsewhere in the schedule.

External concurrent assertions sample settled values and check result,
ADD carry, non-ADD carry, zero consistency and known outputs. Each has an
individually identified negative control and a legal control, with executed
domain/antecedent counters. Standalone assertion controls have no scoreboard
that could abort before assertion evaluation. Test-only oracle faults are
separate from assertion qualification; they do not modify production RTL.

The eleven test-only faults are arithmetic result, logic result, suppressed
ADD carry, wrong zero, upper shift-count bits, driver operand and opcode
corruption, missing and duplicate monitor deliveries, premature completion,
and a missing required marker. Unmodified smoke is a required passing control
for every fault. Oracle-fault sessions explicitly disable SVA through the
test-only `active` flag to expose the independent scoreboard diagnostic;
normal functional sessions keep SVA active. Standalone assertion qualification
does not disable the properties it tests.

The missing-marker control first validates the unchanged passing simulation,
then asks the production predicate for a deliberately absent required label.
It must fail without simulator errors. Other fault children require exactly
the intended UVM fatal, actual child-wrapper exit 1 and simulator exit 0.
Timeouts, compile failures, wrong diagnostics and stale identities are rejected.
Mutation receipts identify the test-only selector, input hashes and compiled
build receipt; they do not claim changed production RTL bytes.

## Provenance and limits

The original RTL, class-based bench, portable tests, notices and source
history remain in the pinned source repository. Its provenance manifest and
original documentation retain the shared authorship and extraction record.
No blanket licence is assigned to inherited material. Installed proprietary
UVM libraries are consumed in place and are not published.

Functional coverage, constrained randomization, and the original advanced
ALU/APB environments remain **NOT RUN**. Deterministic enumeration and SVA
execution do not establish coverage closure. Other widths, X/Z-input
semantics, signed overflow flags, synthesis, timing, FPGA and hardware are
outside this bounded milestone.

## Runner and evidence

The named inventory is `verification/alu_uvm/inventory.json`; the one-command
entry point is `scripts/run_alu_uvm.py`. Complete execution requires a clean
detached environment at the explicitly supplied full SHA and a fresh output
directory. Subset debugging is labelled separately from a complete milestone.
Qualified defaults are Questa Altera Starter FPGA Edition 2025.2, installed
`uvm-1.2` (runtime `QUESTA_UVM-1.2.3`) and ModelSim Intel FPGA Starter 2020.1
for the preserved gate. Per-command, exhaustive and global bounds default to
180, 900 and 3,600 seconds. Sessions run serially. Unique run IDs, result JSON,
exact markers and counts must agree. Selected subsets always have
`milestone_pass=false`. Output-local INI mappings leave installed configuration
untouched. Optimization-cache changes are recorded separately from immutable
source inputs. No vendor library is copied or published.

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
runners are unchanged; this correction is specific to the ALU runner.

Functional coverage, constrained randomization and original advanced ALU/APB
remain **NOT RUN**. Scope remains WIDTH=8 known-input simulation, with no other
widths, X/Z verification, coverage closure or physical-implementation claims.

## Process ownership and failure containment

`scripts/process_lifecycle.py` starts each Windows command suspended, assigns
it to a fresh private Job Object, and only then resumes it. Cleanup uses owned
handles, not executable names or historical PIDs. The deadline monitor performs
no filesystem persistence. Native process completion and later receipt writing
have separate observed times; this is not a hard real-time Windows guarantee.
Unknown exit, failed cleanup or unresolved process state is explicitly recorded
and blocks subsequent launches. A genuinely qualified fault child exiting 1
remains an expected result when its simulator and process receipts are healthy.

The 14 lifecycle cases cover normal/intentional nonzero exits, owned descendants,
parent exit with inherited output handles, cleanup-error/deadline injection,
delayed evidence writing, missing executable, later-launch suppression,
expected-fault acceptance, both residual-lock names and the old helper's lost
receipt path. The old-helper demonstration uses labelled finite injections and
does not reproduce or explain the original Questa optimizer stall.

Two synthetic cleanup fixtures use a five-second command deadline to permit startup after a
measured 3.6-second pre-resume receipt delay. Their independent expiry remains
12 seconds. The delayed-writer control retains its 1.5-second deadline. Production
180/900/3600-second configured bounds are unchanged. Earlier failed fixture
attempts remain in the recovery report, with their actual hashes and outcomes.

Future full execution at `9b1f1967d7072e571446e8972c47272628654e0b` is **NOT RUN**:

```powershell
python -B scripts/run_alu_uvm.py --expected-env-sha 9b1f1967d7072e571446e8972c47272628654e0b --output D:\fresh-alu-recovery-output
```

Do not execute this until lifecycle qualification reproduces successfully, then
fresh smoke and a second serial diagnostic succeed.
Use an unused USB output/TEMP path and a clean detached checkout. Never reuse or
remove the preserved failed work-library locks. The current source and evidence
are published for review, with no new PR merge claimed.

## Historical review-stage reproduction

The following remains the earlier passing source, not the recovery result:

With clean detached source `7dd69692af6f408e07908e44717c916fc1236717` and the
qualified installations, the aggregate is one command:

```powershell
python -B scripts/run_alu_uvm.py --expected-env-sha 7dd69692af6f408e07908e44717c916fc1236717 --output D:\fresh-alu-output
```

Choose a fresh USB output directory and keep `PYTHONOPTIMIZE=0` and
`PYTHONDONTWRITEBYTECODE=1`. The runner places child TEMP/TMP in that output's
`tmp` directory. The [release report](../reports/alu-uvm-2026-11-29/SUMMARY.md)
records actual outcomes, raw data and the complete reproduction procedure.
