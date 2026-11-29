# Deterministic WIDTH=8 ALU UVM/SVA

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

The inventory has 26 required substeps: one synthetic runner qualification,
ten SVA controls, three UVM cases, eleven fault qualifications and one
preserved standalone gate. Smoke has 18 hand-calculated vectors; directed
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

## Merged-source closeout status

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

The recorded aggregate command uses the actual merged environment:

```powershell
python -B scripts/run_alu_uvm.py --expected-env-sha b91fbc60d3a37d89a071aa0fe9d0199f1a08a51c --output D:\fresh-alu-closeout-output
```

This reproduces the attempted configuration; it is not a demonstrated passing
merged-source command. [The attempt/reproduction record](https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification/blob/6b79f04da54daa9d7c7c14bbda4da33d8030312d/reports/alu-uvm-merged-2026-11-29/REPRODUCE.md) preserves
the actual invocation and remaining blocker. Resolve the simulator launch and
timeout-cleanup issue before a separately authorized retry, using fresh USB
paths and retaining every failed output. The full regression was not repeated.
The separately executed passing portable gate cannot complete the failed
aggregate. The new evidence/documentation change remains
for review; no newly created closeout PR merge is claimed.


## Preserved review-stage reproduction

The [original review-stage reproduction instructions](https://github.com/M-Roohan-Khan-28/AMBA-Protocol-Verification/blob/89c8fc3ccfd788e10c97acc1ea85727ee426c5ed/reports/alu-uvm-2026-11-29/REPRODUCE.md)
retain the earlier passing environment `7dd69692af6f408e07908e44717c916fc1236717`. Its runner,
inventory, raw logs, failed development attempts, measured waveforms and byte
audit are unchanged. The new attempted-run report does not replace them.
